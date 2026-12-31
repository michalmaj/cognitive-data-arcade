"""Dev-only screenshot gallery: render reachable screens headless and flag text issues.

Every screen that can be reached cheaply (menu, reader, how-to-play, profile and the
first screens of each lesson's game) is drawn onto a tracing canvas. Each text blit is
recorded, and the detector flags text that is clipped by the canvas edge, overlaps
other text, has too little contrast against what it was drawn on, or uses a glyph the
bundled font lacks. Text drawn on an off-screen surface is merged into the canvas when
that surface is blitted, and is also flagged when it runs past the surface's edge.

Usage::

    uv run --frozen python -m tools.gallery render OUT [--lang pl|en] [--only slug,slug]
    uv run --frozen python -m tools.gallery compare BEFORE AFTER OUT

Output folders belong under the gitignored ``.superpowers/`` directory and must never
be committed.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import sys
import tempfile
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Literal

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from cognitive_data_arcade.engine.colors import contrast_ratio  # noqa: E402

__all__ = ["contrast_ratio", "compare", "find_issues", "render"]

CANVAS_SIZE = (1024, 768)
_FILL = (26, 26, 46)  # same as GameLoop's internal fill
_UPDATES_PER_STEP = 30
_DT_MS = 16
_SCRATCH_INTER = Path(
    "/private/tmp/claude-501/s/950818481323/scratchpad/fonts_static/Inter-Regular.ttf"
)

IssueKind = Literal["clipped", "overlap", "contrast", "glyph", "error"]
Color = tuple[int, int, int]


@dataclass(frozen=True)
class TextBlit:
    text: str
    rect: tuple[int, int, int, int]  # x, y, w, h on the canvas
    color: Color
    bg: Color  # colour under rect just before the blit
    px: int  # font pixel size the text was rendered with
    # Area the text may draw in (an off-screen surface it was drawn on), canvas coords.
    bounds: tuple[int, int, int, int] | None = None


@dataclass(frozen=True)
class Issue:
    kind: IssueKind
    text: str
    detail: str


# ── Detector ────────────────────────────────────────────────────────────────


def _is_shadow(a: TextBlit, b: TextBlit) -> bool:
    return a.text == b.text and abs(a.rect[0] - b.rect[0]) <= 3 and abs(a.rect[1] - b.rect[1]) <= 3


def _overlaps(a: TextBlit, b: TextBlit) -> bool:
    if _is_shadow(a, b):
        return False
    ax, ay, aw, ah = a.rect
    bx, by, bw, bh = b.rect
    iw = min(ax + aw, bx + bw) - max(ax, bx)
    ih = min(ay + ah, by + bh) - max(ay, by)
    if iw <= 0 or ih <= 0:
        return False
    return ih > 0.3 * min(ah, bh) and iw > 0.3 * min(aw, bw)


def _inside(rect: tuple[int, int, int, int], area: tuple[int, int, int, int]) -> bool:
    x, y, w, h = rect
    ax, ay, aw, ah = area
    return x >= ax and y >= ay and x + w <= ax + aw and y + h <= ay + ah


def find_issues(
    blits: list[TextBlit],
    canvas_size: tuple[int, int],
    has_glyph: Callable[[str], bool],
) -> list[Issue]:
    """Return clipped, overlap, contrast and glyph issues for one frame's text blits."""
    width, height = canvas_size
    live = [b for b in blits if b.text.strip()]
    issues: list[Issue] = []
    for b in live:
        if not _inside(b.rect, (0, 0, width, height)):
            issues.append(Issue("clipped", b.text, f"rect={b.rect}"))
        elif b.bounds is not None and not _inside(b.rect, b.bounds):
            issues.append(Issue("clipped", b.text, f"rect={b.rect} bounds={b.bounds}"))
        need = 3.0 if b.px >= 24 else 4.5
        ratio = contrast_ratio(b.color, b.bg)
        if ratio < need:
            issues.append(
                Issue("contrast", b.text, f"{ratio:.2f} < {need} color={b.color} bg={b.bg}")
            )
        missing = sorted({ch for ch in b.text if not ch.isspace() and not has_glyph(ch)})
        if missing:
            issues.append(Issue("glyph", b.text, "missing " + "".join(missing)))
    for i, a in enumerate(live):
        for b in live[i + 1 :]:
            if _overlaps(a, b):
                issues.append(Issue("overlap", f"{a.text} | {b.text}", f"{a.rect} vs {b.rect}"))
    return issues


# ── Tracing ─────────────────────────────────────────────────────────────────

_BaseFont = pygame.font.Font
# id(surface) -> (text, color, background or None, px, surface kept alive for the frame)
_TRACE: dict[int, tuple[str, Color, Color | None, int, pygame.Surface]] = {}


class TracingFont(_BaseFont):  # type: ignore[misc, valid-type]
    """pygame Font that remembers what each rendered surface says."""

    def __init__(self, path: object, size: int) -> None:
        super().__init__(path, size)
        self._px = int(size)

    def render(self, *args: object, **kwargs: object) -> pygame.Surface:
        surf = super().render(*args, **kwargs)
        text = str(args[0] if args else kwargs.get("text", ""))
        color = args[2] if len(args) > 2 else kwargs.get("color", (255, 255, 255))
        bg = args[3] if len(args) > 3 else kwargs.get("bgcolor")
        _TRACE[id(surf)] = (
            text,
            tuple(pygame.Color(color))[:3],  # type: ignore[arg-type]
            tuple(pygame.Color(bg))[:3] if bg is not None else None,  # type: ignore[arg-type]
            self._px,
            surf,
        )
        return surf


_BaseSurface = pygame.Surface


class TracingCanvas(_BaseSurface):  # type: ignore[misc, valid-type]
    """Surface that records a TextBlit for every traced text surface blitted onto it.

    While :func:`_patched` is active every ``pygame.Surface(...)`` is one of these, so
    text drawn on an off-screen buffer is carried over when the buffer is blitted.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.blits = []

    # ``copy()``, ``convert()`` and ``subsurface()`` build instances without calling
    # ``__init__``, so the list lives in ``__dict__`` and is created on first use. It
    # shadows ``Surface.blits()``, which no screen calls.
    @property
    def blits(self) -> list[TextBlit]:  # type: ignore[override]
        found = self.__dict__.get("_trace_blits")
        if found is None:
            found = self.__dict__["_trace_blits"] = []
        return found  # type: ignore[no-any-return]

    @blits.setter
    def blits(self, value: list[TextBlit]) -> None:
        self.__dict__["_trace_blits"] = value

    def copy(self) -> TracingCanvas:  # type: ignore[override]
        new = super().copy()
        new.blits = list(self.blits)
        return new  # type: ignore[no-any-return]

    def convert(self, *args: Any) -> TracingCanvas:  # type: ignore[override]
        new = super().convert(*args)
        new.blits = list(self.blits)
        return new  # type: ignore[no-any-return]

    def convert_alpha(self, *args: Any) -> TracingCanvas:  # type: ignore[override]
        new = super().convert_alpha(*args)
        new.blits = list(self.blits)
        return new  # type: ignore[no-any-return]

    def fill(self, color, rect=None, special_flags=0):  # type: ignore[no-untyped-def, override]
        filled = super().fill(color, rect, special_flags)
        if special_flags == 0:
            if filled.contains(self.get_rect()):
                self.blits = []
            else:
                self.occlude(filled)
        return filled

    def blit(self, source, dest, area=None, special_flags=0):  # type: ignore[no-untyped-def, override]
        info = _TRACE.get(id(source))
        x, y = (dest[0], dest[1]) if not isinstance(dest, pygame.Rect) else dest.topleft
        if info is not None:
            text, color, bg_param, px, _surf = info
            if area is not None:
                w, h = pygame.Rect(area).size
            else:
                w, h = source.get_size()
            visible = pygame.Rect(int(x), int(y), int(w), int(h))
            # Under an explicit clip (a scrolled list) only what it lets through is on
            # screen. Without one, keep the full rect so text past the canvas edge is
            # still reported as clipped.
            if self.get_clip() != self.get_rect():
                visible = visible.clip(self.get_clip())
            if visible.w and visible.h:
                rect = (visible.x, visible.y, visible.w, visible.h)
                bg = bg_param if bg_param is not None else self._sample(rect)
                self.blits.append(TextBlit(text, rect, color, bg, px))
        elif isinstance(source, TracingCanvas):
            self._merge(source, int(x), int(y), area)
        return super().blit(source, dest, area, special_flags)

    def _merge(self, source: TracingCanvas, x: int, y: int, area: object) -> None:
        """Carry *source*'s text over to this surface, as if it were drawn here."""
        src_area = pygame.Rect(area) if area is not None else source.get_rect()
        dx, dy = x - src_area.x, y - src_area.y
        placed = pygame.Rect(x, y, src_area.w, src_area.h)
        clip = self.get_clip()
        clipped = clip != self.get_rect()
        opaque = (
            not source.get_flags() & pygame.SRCALPHA
            and source.get_colorkey() is None
            and source.get_alpha() in (None, 255)
        )
        if opaque:
            self.occlude(placed.clip(clip) if clipped else placed)
        for b in source.blits:
            r = pygame.Rect(b.rect).move(dx, dy)
            bounds = placed
            if b.bounds is not None:
                bounds = bounds.clip(pygame.Rect(b.bounds).move(dx, dy))
            if clipped:
                r = r.clip(clip)
                bounds = bounds.clip(clip)
                if not (r.w and r.h):
                    continue
            rect = (r.x, r.y, r.w, r.h)
            bg = b.bg if opaque else self._sample(rect)
            self.blits.append(
                replace(b, rect=rect, bg=bg, bounds=(bounds.x, bounds.y, bounds.w, bounds.h))
            )

    def occlude(self, cover: pygame.Rect) -> None:
        """Forget text that an opaque fill drawn later hides, or trim it to what shows.

        A dropdown panel covers the right part of a line below it, so a fill that spans
        the text's full height trims it from one side (and one spanning its full width
        trims it from the top or bottom). Anything else is kept as it was.
        """
        kept: list[TextBlit] = []
        for b in self.blits:
            r = pygame.Rect(b.rect)
            if cover.contains(r):
                continue
            if r.colliderect(cover):
                if cover.top <= r.top and cover.bottom >= r.bottom:
                    if cover.left <= r.left:
                        r.update(cover.right, r.top, r.right - cover.right, r.h)
                    elif cover.right >= r.right:
                        r.update(r.left, r.top, cover.left - r.left, r.h)
                elif cover.left <= r.left and cover.right >= r.right:
                    if cover.top <= r.top:
                        r.update(r.left, cover.bottom, r.w, r.bottom - cover.bottom)
                    elif cover.bottom >= r.bottom:
                        r.update(r.left, r.top, r.w, cover.top - r.top)
                b = replace(b, rect=(r.x, r.y, r.w, r.h))
            kept.append(b)
        self.blits = kept

    def _sample(self, rect: tuple[int, int, int, int]) -> Color:
        r = pygame.Rect(rect).clip(self.get_rect())
        if r.w == 0 or r.h == 0:
            return (0, 0, 0)
        return tuple(pygame.transform.average_color(self, r))[:3]  # type: ignore[return-value]


@contextlib.contextmanager
def _patched() -> Iterator[None]:
    """Install the tracing font and surface and silent audio; restore them afterwards."""
    from cognitive_data_arcade.engine import audio, fonts

    saved_audio = {n: getattr(audio, n) for n in ("play_sfx", "play_music", "stop_music")}
    saved_font = pygame.font.Font
    saved_rect = pygame.draw.rect
    saved_surface = pygame.Surface

    def occluding_rect(surface, color, rect, width=0, *args, **kwargs):  # type: ignore[no-untyped-def]
        drawn = saved_rect(surface, color, rect, width, *args, **kwargs)
        if width == 0 and isinstance(surface, TracingCanvas):
            surface.occlude(drawn)
        return drawn

    try:
        for name in saved_audio:
            setattr(audio, name, lambda *_a, **_k: None)
        pygame.font.Font = TracingFont  # type: ignore[misc]
        pygame.draw.rect = occluding_rect
        pygame.Surface = TracingCanvas  # type: ignore[misc]
        fonts.reset()
        yield
    finally:
        pygame.Surface = saved_surface  # type: ignore[misc]
        pygame.draw.rect = saved_rect
        pygame.font.Font = saved_font  # type: ignore[misc]
        for name, fn in saved_audio.items():
            setattr(audio, name, fn)
        fonts.reset()


def _glyph_checker() -> Callable[[str], bool]:
    from fontTools.ttLib import TTFont

    from cognitive_data_arcade.engine.assets import assets_dir

    for path in (assets_dir() / "fonts" / "Inter-Regular.ttf", _SCRATCH_INTER):
        if path.exists():
            cmap = TTFont(path).getBestCmap()
            return lambda ch: ord(ch) in cmap
    print("warning: no Inter file found, glyph checks skipped", file=sys.stderr)
    return lambda ch: True


# ── Entries ─────────────────────────────────────────────────────────────────

SceneFactory = Callable[[object, object], object]
_GENERIC_STEPS: tuple[int | None, ...] = (
    None,
    pygame.K_SPACE,
    pygame.K_SPACE,
    pygame.K_RETURN,
    pygame.K_SPACE,
    pygame.K_RETURN,
)


def _reader_at(num: int, s: object, idx: int | None, *, section: str | None = None) -> object:
    """A lesson reader opened at slide *idx*, or at the first slide of *section*."""
    from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene

    scene = LessonReaderScene(num, s, None, play_factory=lambda: None)  # type: ignore[arg-type,return-value]
    if section is not None:
        scene._jump_to_section(section)
    elif idx is not None:
        scene._idx = idx
    return scene


def _entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    from cognitive_data_arcade.data.lesson_catalogue import LESSONS
    from cognitive_data_arcade.games.bias_blind_spot.info import get_game_info as bias_info
    from cognitive_data_arcade.games.data_cleaning.info import get_game_info as data_cleaning_info
    from cognitive_data_arcade.games.feature_hunter import config as fh_config
    from cognitive_data_arcade.games.feature_hunter.phase_b import PhaseBScene
    from cognitive_data_arcade.games.stroop.info import get_game_info as stroop_info
    from cognitive_data_arcade.ui.game_launcher import game_factory_for_with_back
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene
    from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene
    from cognitive_data_arcade.ui.menu import LessonMenuScene
    from cognitive_data_arcade.ui.profile_screen import ProfileScene

    entries: list[tuple[str, SceneFactory, tuple[int | None, ...]]] = [
        ("menu", lambda pm, s: LessonMenuScene(pm, s), (None,)),
        (
            "reader-03",
            lambda pm, s: LessonReaderScene(3, s, None),
            (None, pygame.K_RIGHT, pygame.K_RIGHT),
        ),
        ("howto-stroop", lambda pm, s: HowToPlayScene(stroop_info(s), s, None), (None,)),
        (
            "howto-stroop-lesson",
            lambda pm, s: HowToPlayScene(
                stroop_info(s), s, None, esc_scene=LessonMenuScene(pm, s), lesson=7
            ),
            (None,),
        ),
        (
            "howto-data-cleaning-lesson",
            lambda pm, s: HowToPlayScene(
                data_cleaning_info(s), s, None, esc_scene=LessonMenuScene(pm, s), lesson=4
            ),
            (None,),
        ),
        (
            "howto-bias-lesson",
            lambda pm, s: HowToPlayScene(
                bias_info(s), s, None, esc_scene=LessonMenuScene(pm, s), lesson=30
            ),
            (None,),
        ),
        ("reader-03-tasks", lambda pm, s: _reader_at(3, s, None, section="tasks"), (None,)),
        ("reader-31-long", lambda pm, s: _reader_at(31, s, 1), (None,)),
        ("reader-04-toc", lambda pm, s: _reader_at(4, s, 0), (None, pygame.K_t)),
        ("profile", lambda pm, s: ProfileScene(pm, s, LessonMenuScene(pm, s)), (None,)),
        ("fh-phase-b", lambda pm, s: PhaseBScene(fh_config.EASY, session_seed=1), _GENERIC_STEPS),
        *_shared_entries(),
        *_batch1_entries(),
        *_batch2_entries(),
        *_batch3_entries(),
        *_batch4_entries(),
        *_batch5_entries(),
        *_batch6_entries(),
        *_batch7_entries(),
    ]
    for lesson in LESSONS:

        def _make(pm: object, s: object, num: int = lesson.num) -> object:
            return game_factory_for_with_back(num, pm, s, back_scene=LessonMenuScene(pm, s))  # type: ignore[arg-type]

        entries.append((f"lesson-{lesson.display_num:02d}", _make, _GENERIC_STEPS))
    return entries


# A custom text a student might type: ordinary words plus one 31-letter word.
_LONG_TEXT = (
    "Uczniowie czytają krótkie zdania i liczą słowa, a mały model sprawdza, które są "
    "najprawdopodobniejszymiwyrazami w tekście o pogodzie, szkole i kotach."
)


def _batch1_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Every phase or step of the batch-1 games (Polish only: they have no English UI)."""
    from cognitive_data_arcade.games.feature_hunter import config as fh
    from cognitive_data_arcade.games.feature_hunter.phase_a import PhaseAScene
    from cognitive_data_arcade.games.feature_hunter.phase_b import PhaseBScene
    from cognitive_data_arcade.games.feature_hunter.phase_c import PhaseCScene
    from cognitive_data_arcade.games.human_vs_model.challenge_data import (
        CLASSIFY_CHALLENGES,
        COMPLETE_CHALLENGES,
        DETECT_CHALLENGES,
    )
    from cognitive_data_arcade.games.human_vs_model.phase_classify import PhaseClassifyScene
    from cognitive_data_arcade.games.human_vs_model.phase_complete import PhaseCompleteScene
    from cognitive_data_arcade.games.human_vs_model.phase_detect import PhaseDetectScene
    from cognitive_data_arcade.games.human_vs_model.phase_result import PhaseResultScene
    from cognitive_data_arcade.games.human_vs_model.session import RoundRecord
    from cognitive_data_arcade.games.text_tokenizer.scene import TextTokenizerLabScene
    from cognitive_data_arcade.games.text_tokenizer.widgets import _PRESETS as TT_PRESETS
    from cognitive_data_arcade.games.word_weight_factory.corpus import _PRESETS as WWF_PRESETS
    from cognitive_data_arcade.games.word_weight_factory.scene import WordWeightFactoryScene

    def phase_b(diff: Any, setup: Callable[[Any], None]) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            scene = PhaseBScene(diff, session_seed=1)
            setup(scene)
            return scene

        return make

    def hint(index: int) -> Callable[[Any], None]:
        def setup(scene: Any) -> None:
            scene._hint_card = scene._cards[index]

        return setup

    def late(scene: Any) -> None:
        scene._timer_remaining = 8.0

    def revealed_round(scene: Any) -> None:
        for i, card in enumerate(scene._cards):
            card.assigned = "useful" if i % 2 else "noise"
        scene._confirm()

    def wwf(setup: Callable[[Any], None] | None = None) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            scene = WordWeightFactoryScene(None, s)
            if setup is not None:
                setup(scene)
            return scene

        return make

    def wwf_cell(step: int, cell: tuple[int, int]) -> Callable[[Any], None]:
        def setup(scene: Any) -> None:
            scene._step = step
            scene._steps[step]._selected_cell = cell

        return setup

    def wwf_tooltip_edge(scene: Any) -> None:
        scene._step = 2
        scene.draw(pygame.Surface(CANVAS_SIZE))  # the TF step keeps the matrix it drew
        scene._steps[2]._open_tooltip((790, 560))

    def wwf_custom_text(scene: Any) -> None:
        scene._corpus_panel._custom_active = True
        scene._state.selected_idx = len(WWF_PRESETS)
        scene._state.custom_text = _LONG_TEXT
        scene._matrix = scene._recompute()

    def wwf_custom(scene: Any) -> None:
        wwf_custom_text(scene)
        panel = scene._corpus_panel
        panel._open_tooltip(panel._chk_rects[0].center)

    def wwf_custom_bow(scene: Any) -> None:
        wwf_custom_text(scene)
        scene._step = 1  # arrow keys do not change steps while the custom field is active

    def tt(setup: Callable[[Any], None] | None = None) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            scene = TextTokenizerLabScene(None, s)
            if setup is not None:
                setup(scene)
            return scene

        return make

    def tt_token(scene: Any) -> None:
        scene._phases[0]._selected_idx = 1

    def tt_bigrams(scene: Any) -> None:
        scene._tab = 1
        scene._state.ngram_n = 2
        scene._result = scene._recompute()

    def tt_custom(scene: Any) -> None:
        scene._input_bar._custom_active = True
        scene._input_bar._active_preset = len(TT_PRESETS) - 1
        scene._state.text = _LONG_TEXT
        scene._result = scene._recompute()

    hvm_records = [
        RoundRecord("Klasyfikacja", True, False, 15),
        RoundRecord("Klasyfikacja", True, True, 10),
        RoundRecord("Klasyfikacja", False, True, 0),
        RoundRecord("Detekcja", True, False, 30),
        RoundRecord("Detekcja", False, False, 0),
        RoundRecord("Detekcja", True, False, 30),
        RoundRecord("Uzupełnianie", True, False, 45),
        RoundRecord("Uzupełnianie", False, True, 0),
        RoundRecord("Uzupełnianie", True, True, 30),
    ]

    def revealed(
        scene_cls: Any, challenges: list[Any], answer_of: Callable[[Any], str]
    ) -> SceneFactory:
        """A round right after the AI answered; the round the model gets wrong if any."""

        def make(pm: object, s: object) -> object:
            idx = next(
                (
                    i
                    for i, ch in enumerate(challenges)
                    if getattr(ch, "model_answer", answer_of(ch)) != answer_of(ch)
                ),
                0,
            )
            scene = scene_cls(challenges, idx, 0, 0)
            scene._submit(answer_of(challenges[idx]))
            scene._ai_timer = 1.0
            return scene

        return make

    one = (None,)
    rounds = [(4, 4, 60), (3, 4, 30), (4, 4, 60), (2, 4, 20), (4, 4, 40)]
    return [
        ("fh-phase-a", lambda pm, s: PhaseAScene(), one),
        ("fh-phase-b-medium-hint", phase_b(fh.MEDIUM, hint(0)), one),
        ("fh-phase-b-hint-edge", phase_b(fh.EASY, hint(-1)), one),
        ("fh-phase-b-hard-late", phase_b(fh.HARD, late), one),
        ("fh-phase-b-revealed", phase_b(fh.EASY, revealed_round), one),
        ("fh-phase-c", lambda pm, s: PhaseCScene(210, rounds), one),
        ("wwf-steps", wwf(), (None, *([pygame.K_RIGHT] * 4))),
        ("wwf-bow-cell", wwf(wwf_cell(1, (0, 0))), one),
        ("wwf-tfidf-cell", wwf(wwf_cell(4, (1, 2))), one),
        ("wwf-tooltip-edge", wwf(wwf_tooltip_edge), one),
        ("wwf-custom", wwf(wwf_custom), one),
        ("wwf-custom-bow", wwf(wwf_custom_bow), one),
        ("wwf-summary", wwf(), (None, pygame.K_q)),
        ("tt-phases", tt(), (None, pygame.K_RIGHT, pygame.K_RIGHT)),
        ("tt-token", tt(tt_token), one),
        ("tt-bigrams", tt(tt_bigrams), one),
        ("tt-custom", tt(tt_custom), (None, pygame.K_RIGHT, pygame.K_RIGHT)),
        ("tt-summary", tt(), (None, pygame.K_q)),
        ("hvm-classify", lambda pm, s: PhaseClassifyScene(CLASSIFY_CHALLENGES, 0, 0, 0), one),
        (
            "hvm-classify-reveal",
            revealed(PhaseClassifyScene, CLASSIFY_CHALLENGES, lambda ch: ch.answer),
            one,
        ),
        ("hvm-detect", lambda pm, s: PhaseDetectScene(DETECT_CHALLENGES, 0, 0, 0), one),
        (
            "hvm-detect-reveal",
            revealed(PhaseDetectScene, DETECT_CHALLENGES, lambda ch: "Lewy"),
            one,
        ),
        ("hvm-complete", lambda pm, s: PhaseCompleteScene(COMPLETE_CHALLENGES, 0, 0, 0), one),
        (
            "hvm-complete-reveal",
            revealed(PhaseCompleteScene, COMPLETE_CHALLENGES, lambda ch: ch.answer),
            one,
        ),
        ("hvm-result", lambda pm, s: PhaseResultScene(160, 4, pm, s, records=hvm_records), one),
    ]


# EDA Sandbox has no English UI, so its frames are checked in Polish only.
_BATCH2_EN_SLUGS = (
    "bdm-map",
    "bdm-map-zoom",
    "bdm-map-side",
    "bdm-detail",
    "bdm-detail-long",
    "bdm-summary",
    "rt-instructions",
    "rt-countdown",
    "rt-iti",
    "rt-early",
    "rt-stimulus",
    "rt-feedback",
    "rt-too-slow",
    "rt-break",
    "eld-level",
    "eld-intro",
    "eld-map",
    "eld-decision",
    "eld-popup",
    "eld-popup-good",
    "eld-report",
    "dql-intro",
    "dql-table",
    "dql-table-medium",
    "dql-legend",
    "dql-fix",
    "dql-report",
)


def _longest_reason_lesson(lang: str) -> int:
    """The concept whose connection list holds the longest reason text."""
    from cognitive_data_arcade.games.big_data_map.concept_data import CONCEPT_NODES, get_connected

    def longest(num: int) -> int:
        reasons = [pl if lang == "pl" else en for _, pl, en in get_connected(num)]
        return max((len(r) for r in reasons), default=0)

    return max((n.lesson_num for n in CONCEPT_NODES), key=longest)


def eld_longest_report(game: Any, lang: str) -> None:
    """Choose, for every decision, the option whose report explanation is longest."""
    scenario = game._scenario
    for i, dec in enumerate(scenario.decisions):
        report = dec.report_pl if lang == "pl" else dec.report_en

        def explanation(opt: Any, report: str = report) -> str:
            if opt.is_correct:
                return report
            return (opt.consequence_easy_pl if lang == "pl" else opt.consequence_easy_en) or report

        options = game._shuffled_options[i]
        game._choices[i] = max(range(len(options)), key=lambda j: len(explanation(options[j])))


def _batch2_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Every screen of the batch-2 games (module 1, "Dane i podstawy")."""
    from cognitive_data_arcade.games.big_data_map.detail import ConceptDetailScene
    from cognitive_data_arcade.games.big_data_map.game import BigDataMapGame
    from cognitive_data_arcade.games.data_cleaning.difficulty import MEDIUM
    from cognitive_data_arcade.games.data_cleaning.scene import DataCleaningScene
    from cognitive_data_arcade.games.eda.scene import EDAScene
    from cognitive_data_arcade.games.event_log_detective.game import (
        EventLogDetectiveGame,
        _State,
    )
    from cognitive_data_arcade.games.event_log_detective.scenarios import SCENARIOS
    from cognitive_data_arcade.games.reaction_time.config import ReactionTimeConfig
    from cognitive_data_arcade.games.reaction_time.game import ReactionTimeGame, _Phase
    from cognitive_data_arcade.ui.event_log_level_scene import EventLogLevelScene

    one = (None,)

    def bdm(**attrs: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            game = BigDataMapGame(s, pm)
            for name, value in attrs.items():
                setattr(game, name, value)
            if "_selected" in attrs:
                game._compute_connected()
            return game

        return make

    def rt(phase: Any = None, **attrs: Any) -> SceneFactory:
        # Long ITI and feedback so a timed phase does not advance during the
        # gallery's 480 ms of updates before each frame.
        config = ReactionTimeConfig(
            iti_min_ms=60_000, iti_max_ms=60_000, feedback_duration_ms=60_000
        )

        def make(pm: Any, s: Any) -> object:
            csv = Path(tempfile.gettempdir()) / "gallery-rt.csv"
            game = ReactionTimeGame(config, pm, s, "p1", "s1", csv)
            if phase is not None:
                game._phase = phase
            game._iti_duration = 60_000.0
            for name, value in attrs.items():
                setattr(game, name, value)
            return game

        return make

    def eld(scenario: Any, difficulty: str, setup: Callable[[Any, str], None]) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            game = EventLogDetectiveGame(scenario, difficulty, s, pm)
            setup(game, s.language)
            return game

        return make

    def eld_map(game: Any, lang: str) -> None:
        game._choices[0] = 0
        game._choices[1] = 1
        game._node_idx = 2
        game._state = _State.CONFIG_MAP

    def eld_decision(game: Any, lang: str) -> None:
        game._state = _State.DECISION
        game._hint_visible = True

    def eld_popup(correct: bool) -> Callable[[Any, str], None]:
        def setup(game: Any, lang: str) -> None:
            game._state = _State.DECISION
            options = game._shuffled_options[0]
            game._option_idx = next(
                j
                for j, opt in enumerate(options)
                if opt.is_correct == correct and (correct or opt.consequence_easy_pl)
            )
            game._popup_is_correct = correct
            game._popup_visible = True

        return setup

    def eld_report(game: Any, lang: str) -> None:
        eld_longest_report(game, lang)
        game._state = _State.REPORT

    most = max(SCENARIOS, key=lambda sc: len(sc.decisions))

    def eda(**attrs: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            scene = EDAScene(pm, s)
            for name, value in attrs.items():
                setattr(scene._controls, name, value)
            return scene

        return make

    def dql(**kw: Any) -> SceneFactory:
        return lambda pm, s: DataCleaningScene(s, pm, seed=1, **kw)

    k = pygame
    return [
        ("bdm-map", bdm(), one),
        ("bdm-map-zoom", bdm(_zoom=1.4), one),
        ("bdm-map-side", bdm(_selected=8), one),
        ("bdm-detail", lambda pm, s: ConceptDetailScene(1, s, None), one),
        (
            "bdm-detail-long",
            lambda pm, s: ConceptDetailScene(_longest_reason_lesson("pl"), s, None),
            one,
        ),
        ("bdm-summary", bdm(_show_summary=True), one),
        ("rt-instructions", rt(), one),
        ("rt-countdown", rt(_Phase.COUNTDOWN), one),
        ("rt-iti", rt(_Phase.ITI, _trial_index=5), one),
        ("rt-early", rt(_Phase.ITI, _early_press=True), one),
        ("rt-stimulus", rt(_Phase.STIMULUS), one),
        ("rt-feedback", rt(_Phase.FEEDBACK, _last_rt=287.0), one),
        ("rt-too-slow", rt(_Phase.FEEDBACK, _last_rt=None), one),
        ("rt-break", rt(_Phase.BETWEEN_BLOCKS), one),
        ("eld-level", lambda pm, s: EventLogLevelScene(pm, s), (None, k.K_DOWN, k.K_RIGHT)),
        ("eld-intro", eld(SCENARIOS[0], "easy", lambda g, lang: None), one),
        ("eld-map", eld(SCENARIOS[0], "easy", eld_map), one),
        ("eld-decision", eld(SCENARIOS[0], "medium", eld_decision), one),
        ("eld-popup", eld(SCENARIOS[0], "easy", eld_popup(False)), one),
        ("eld-popup-good", eld(SCENARIOS[0], "easy", eld_popup(True)), one),
        ("eld-report", eld(most, "medium", eld_report), one),
        ("dql-intro", dql(), one),
        ("dql-table", dql(), (None, k.K_RETURN, k.K_SPACE)),
        (
            "dql-table-medium",
            dql(difficulty=MEDIUM),
            (None, k.K_RETURN, k.K_DOWN, k.K_SPACE, k.K_h),
        ),
        ("dql-legend", dql(), (None, k.K_RETURN, k.K_l)),
        ("dql-fix", dql(), (None, k.K_RETURN, k.K_SPACE, k.K_f)),
        ("dql-report", dql(), (None, k.K_RETURN, k.K_SPACE, k.K_f, k.K_RETURN)),
        ("eda-empty", eda(), one),
        ("eda-results", eda(), (None, k.K_RETURN)),
        ("eda-hypothesis", eda(_hyp_text="30"), (None, k.K_RETURN)),
        ("eda-legend", eda(), (None, k.K_l)),
        ("eda-help", eda(), (None, k.K_h)),
        ("eda-summary", eda(), (None, k.K_q)),
    ]


# ── Batch 3: module 2 ("Eksperymenty kognitywne") and the RT analysis screens ──

_BATCH3_EN_SLUGS = (
    "stroop-level",
    "stroop-instructions",
    "stroop-countdown",
    "stroop-iti",
    "stroop-stimulus",
    "stroop-stimulus-hard",
    "stroop-feedback",
    "stroop-wrong",
    "stroop-too-slow",
    "stroop-break",
    "stroop-picker",
    "stroop-picker-many",
    "stroop-picker-empty",
    "stroop-analysis",
    "flanker-level",
    "flanker-fixation",
    "flanker-stimulus",
    "flanker-feedback",
    "flanker-wrong",
    "flanker-break",
    "flanker-analysis",
    "flanker-analysis-one-condition",
    "gono-level",
    "gono-fixation",
    "gono-go",
    "gono-nogo",
    "gono-feedback",
    "gono-wrong",
    "gono-break",
    "gono-analysis",
    "gono-analysis-no-nogo",
    "nback-level",
    "nback-stimulus",
    "nback-feedback",
    "nback-wrong",
    "nback-break",
    "nback-analysis",
    "nback-analysis-adaptive",
    "nback-analysis-no-matches",
    "rt-analysis",
    "rt-picker",
    "rt-picker-many",
    "rt-picker-empty",
)
# Visual Search Lab and Cognitive Dashboard are Polish-only.
_BATCH3_PL_ONLY_SLUGS = (
    "vs-level",
    "vs-fixation",
    "vs-search-letters",
    "vs-search-shapes",
    "vs-feedback",
    "vs-block-break",
    "vs-summary",
    "vs-analysis",
    "vs-analysis-one-condition",
    "dash-mode",
    "dash-mode-data",
    "dash-grid",
    "dash-grid-done",
    "dash-detail",
    "dash-detail-gono",
    "dash-what-if",
    "dash-mini-rt",
    "dash-mini-stroop",
    "dash-mini-flanker",
    "dash-mini-gono",
)

_HOLD = -1e9  # a phase timer this far below zero never reaches its threshold
_STD_HEADER = (
    "participant_id,session_id,trial_id,task_name,condition,stimulus,expected_response,"
    "actual_response,correct,reaction_time_ms,timestamp"
)


def _write_rows(path: Path, header: str, rows: list[str], day: int = 1) -> Path:
    """Write a CSV and give it a fixed modification date (2026-12-*day*), for stable lists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    stamp = 1795000000 + day * 86400  # late November 2026 onwards
    os.utime(path, (stamp, stamp))
    return path


def _rt_rows(rng: random.Random, n: int = 40) -> list[str]:
    rows = []
    for i in range(n):
        rt = round(rng.gauss(310, 45), 1)
        ok = rng.random() > 0.05
        rows.append(f"p1,s1,{i},reaction_time,simple,target,space,space,{ok},{rt},2026-12-01")
    return rows


def _stroop_rows(rng: random.Random, n: int = 36) -> list[str]:
    base = {"congruent": 540, "neutral": 575, "incongruent": 650}
    rows = []
    for i in range(n):
        cond = ("congruent", "neutral", "incongruent")[i % 3]
        ok = rng.random() > 0.08
        rt = round(rng.gauss(base[cond], 60), 1)
        rows.append(
            f"p1,s1,{i},stroop,{cond},CZERWONY,red,red,r,r,{ok},{rt},2026-12-01T10:00:00+00:00"
        )
    return rows


_STROOP_HEADER = (
    "participant_id,session_id,trial_id,task_name,condition,stimulus,ink_color,word_color,"
    "expected_response,actual_response,correct,reaction_time_ms,timestamp"
)


def _flanker_csv(path: Path, rng: random.Random, conditions: tuple[str, ...]) -> Path:
    header = (
        "participant_id,session_id,trial_id,task_name,condition,target_direction,correct,"
        "reaction_time_ms,timestamp"
    )
    rows = []
    for i in range(40):
        cond = conditions[i % len(conditions)]
        ok = rng.random() > (0.05 if cond == "congruent" else 0.15)
        rt = round(rng.gauss(430 if cond == "congruent" else 495, 55), 1)
        rows.append(f"p1,s1,{i},flanker,{cond},left,{ok},{rt},2026-12-01T10:00:00+00:00")
    return _write_rows(path, header, rows)


def _gono_csv(path: Path, rng: random.Random, nogo: bool = True) -> Path:
    header = (
        "participant_id,session_id,trial_id,task_name,trial_type,response,correct,"
        "reaction_time_ms,timestamp"
    )
    rows = []
    for i in range(40):
        go = not nogo or i % 4 != 0
        if go:
            hit = rng.random() > 0.08
            resp, ok, rt = (
                ("hit", True, round(rng.gauss(330, 40), 1)) if hit else ("miss", False, 0.0)
            )
        else:
            fa = rng.random() < 0.3
            resp, ok, rt = (
                ("false_alarm", False, round(rng.gauss(290, 40), 1))
                if fa
                else ("correct_rejection", True, 0.0)
            )
        kind = "go" if go else "nogo"
        rows.append(f"p1,s1,{i},gono,{kind},{resp},{ok},{rt},2026-12-01T10:00:00+00:00")
    return _write_rows(path, header, rows)


def _nback_csv(
    path: Path, rng: random.Random, *, adaptive: bool = False, matches: bool = True
) -> Path:
    header = (
        "task_name,participant_id,session_id,trial_id,block_id,n_level,position,letter,"
        "pos_match,let_match,key_a_pressed,key_l_pressed,pos_correct,let_correct,rt_a_ms,rt_l_ms"
    )
    rows = []
    for i in range(40):
        pm, lm = rng.random() < 0.33, rng.random() < 0.33
        if not matches:
            pm = lm = False
        ka = pm if rng.random() > 0.2 else not pm
        kl = lm if rng.random() > 0.25 else not lm
        block = 1 + i // 10 if adaptive else 1 + i // 20
        n = min(3, block) if adaptive else 2
        rows.append(
            f"nback,p1,s1,{i},{block},{n},{i % 9},B,{pm},{lm},{ka},{kl},"
            f"{pm == ka},{lm == kl},{350.0 if ka else 0.0},{410.0 if kl else 0.0}"
        )
    return _write_rows(path, header, rows)


def _vs_csv(path: Path, rng: random.Random, conjunction: bool = True) -> Path:
    header = (
        "participant_id,session_id,trial_id,mode,condition,set_size,target_present,response,"
        "correct,rt_ms,timestamp"
    )
    rows = []
    for i in range(48 if conjunction else 24):
        cond = "feature" if i < 24 else "conjunction"
        present = rng.random() > 0.5
        rt = round(rng.gauss(520 if cond == "feature" else 980, 90), 1)
        ok = rng.random() > 0.06
        answer = "present" if present == ok else "absent"
        rows.append(f"p1,s1,{i},letters,{cond},16,{present},{answer},{ok},{rt},2026-12-01")
    return _write_rows(path, header, rows)


def _batch3_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Every screen of module 2 (batch 3) and the Reaction Time analysis screens."""

    from cognitive_data_arcade.engine.scene import Scene
    from cognitive_data_arcade.games.cognitive_dashboard import mini_tasks
    from cognitive_data_arcade.games.cognitive_dashboard.config import generate_synthetic
    from cognitive_data_arcade.games.cognitive_dashboard.dashboard_scene import (
        CognitiveDashboardScene,
    )
    from cognitive_data_arcade.games.cognitive_dashboard.mode_scene import (
        CognitiveDashboardModeScene,
    )
    from cognitive_data_arcade.games.cognitive_dashboard.session import DashboardSession
    from cognitive_data_arcade.games.flanker import game as flanker_game
    from cognitive_data_arcade.games.flanker.config import STANDARD as FLANKER_STANDARD
    from cognitive_data_arcade.games.gono import game as gono_game
    from cognitive_data_arcade.games.gono.config import STANDARD as GONO_STANDARD
    from cognitive_data_arcade.games.nback import game as nback_game
    from cognitive_data_arcade.games.nback.config import NBACK_2
    from cognitive_data_arcade.games.stroop import game as stroop_game
    from cognitive_data_arcade.games.stroop.config import HARD as STROOP_HARD
    from cognitive_data_arcade.games.stroop.config import MEDIUM as STROOP_MEDIUM
    from cognitive_data_arcade.games.visual_search import game as vs_game
    from cognitive_data_arcade.games.visual_search.config import VSConfig
    from cognitive_data_arcade.ui.flanker_analysis_scene import FlankerAnalysisScene
    from cognitive_data_arcade.ui.flanker_level_scene import FlankerLevelScene
    from cognitive_data_arcade.ui.gono_analysis_scene import GoNoGoAnalysisScene
    from cognitive_data_arcade.ui.gono_level_scene import GoNoGoLevelScene
    from cognitive_data_arcade.ui.nback_analysis_scene import NBackAnalysisScene
    from cognitive_data_arcade.ui.nback_level_scene import NBackLevelScene
    from cognitive_data_arcade.ui.session_picker import SessionPickerScene
    from cognitive_data_arcade.ui.stroop_level_scene import StroopLevelScene
    from cognitive_data_arcade.ui.stroop_session_picker import StroopSessionPickerScene
    from cognitive_data_arcade.ui.visual_search_analysis_scene import VisualSearchAnalysisScene
    from cognitive_data_arcade.ui.visual_search_level_scene import VisualSearchLevelScene

    one = (None,)
    k = pygame

    class _Back(Scene):
        """Where an analysis screen returns to; never shown in the gallery."""

        def handle_event(self, event: pygame.event.Event) -> None:
            pass

        def update(self, dt_ms: float) -> None:
            pass

        def draw(self, surface: pygame.Surface) -> None:
            pass

        def is_done(self) -> bool:
            return False

        def next_scene(self) -> Scene | None:
            return None

    def tmp_dir(name: str) -> Path:
        return Path(tempfile.mkdtemp(prefix=f"gallery-{name}-"))

    def held(game: Any, phase: Any, hold: bool = True, **attrs: Any) -> Any:
        game._phase = phase
        game._phase_timer = _HOLD if hold else 0.0
        for name, value in attrs.items():
            setattr(game, name, value)
        return game

    # ── Stroop ──
    def stroop(config: Any, phase: Any, hold: bool = True, **attrs: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            game = stroop_game.StroopGame(config, pm, s, "p1", "s1", tmp_dir("stroop") / "s.csv")
            if phase == stroop_game._Phase.STIMULUS:
                game._current_stimulus = next(
                    st for st in game._build_block() if st.condition == "incongruent"
                )
            return held(game, phase, hold, **attrs)

        return make

    def stroop_picker(n: int) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            folder = tmp_dir("stroop-sessions")
            for day in range(n):
                rng = random.Random(day)
                _write_rows(
                    folder / f"2026120{day % 10}_{day:02d}.csv",
                    _STROOP_HEADER,
                    _stroop_rows(rng),
                    day + 1,
                )
            return StroopSessionPickerScene(folder, s, pm)

        return make

    def stroop_analysis(pm: Any, s: Any) -> object:
        picker = stroop_picker(3)(pm, s)
        picker.handle_event(_key_event(k.K_RETURN))  # type: ignore[attr-defined]
        return picker.next_scene()  # type: ignore[attr-defined]

    # ── Flanker, Go/No-Go, N-Back ──
    def flanker(phase: Any, **attrs: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            game = flanker_game.FlankerGame(
                FLANKER_STANDARD, pm, s, "p1", "s1", tmp_dir("flanker") / "f.csv"
            )
            return held(game, phase, **attrs)

        return make

    def gono(phase: Any, trial_type: str = "go", **attrs: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            game = gono_game.GoNoGoGame(GONO_STANDARD, pm, s, "p1", "s1", tmp_dir("gono") / "g.csv")
            game._trial_idx = next(
                i for i, t in enumerate(game._trials) if t["trial_type"] == trial_type
            )
            return held(game, phase, **attrs)

        return make

    def gono_feedback(correct: bool) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            game = gono_game.GoNoGoGame(GONO_STANDARD, pm, s, "p1", "s1", tmp_dir("gono") / "g.csv")
            game._phase = gono_game._Phase.STIMULUS
            game._complete_trial("hit" if correct else "false_alarm", correct, 312.0)
            game._phase_timer = _HOLD
            return game

        return make

    def nback(phase: Any, **attrs: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            game = nback_game.NBackGame(NBACK_2, pm, s, "p1", "s1", tmp_dir("nback") / "n.csv")
            return held(game, phase, **attrs)

        return make

    def analysis(scene_cls: Any, write: Callable[[Path], Path]) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            return scene_cls(write(tmp_dir("analysis") / "session.csv"), s, _Back())

        return make

    # ── Visual Search ──
    def vs(
        phase: Any, mode: str = "letters", setup: Callable[[Any], None] | None = None
    ) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            config = VSConfig(mode=mode, difficulty="medium")  # type: ignore[arg-type]
            game = vs_game.VisualSearchGame(config, pm, s, "p1", "s1", tmp_dir("vs") / "v.csv")
            game._rng.seed(3)
            game._load_trial()
            if setup is not None:
                setup(game)
            return held(game, phase)

        return make

    def vs_wrong(game: Any) -> None:
        game._last_correct = False
        game._last_rt = 1342.0

    def vs_block_break(game: Any) -> None:
        game._trial_idx = game._config.trials_per_block

    def vs_all_answered(game: Any) -> None:
        rng = random.Random(5)
        while game._trial_idx < len(game._trials):
            game._respond("present" if rng.random() > 0.2 else "absent")

    # ── Cognitive Dashboard ──
    def dash_mode_with_data(pm: Any, s: Any) -> object:
        rows = _rt_rows(random.Random(2))
        _write_rows(pm.paths.generated_data_dir / "reaction_time" / "s1.csv", _STD_HEADER, rows)
        return CognitiveDashboardModeScene(pm, s)

    def dash(session: Callable[[], Any], **attrs: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            scene = CognitiveDashboardScene(session(), s, pm)
            for name, value in attrs.items():
                setattr(scene, name, value)
            return scene

        return make

    def mini(cls: Any) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            scene = cls(DashboardSession(), lambda: _Back())
            scene._phase = mini_tasks._Phase.STIMULUS
            scene._timer = _HOLD
            return scene

        return make

    # ── Reaction Time ──
    def rt_picker(n: int) -> SceneFactory:
        def make(pm: Any, s: Any) -> object:
            folder = tmp_dir("rt-sessions")
            for day in range(n):
                rows = _rt_rows(random.Random(day))
                _write_rows(folder / f"rt_{day:02d}.csv", _STD_HEADER, rows, day + 1)
            return SessionPickerScene(folder, s, pm)

        return make

    def rt_analysis(pm: Any, s: Any) -> object:
        picker = rt_picker(3)(pm, s)
        picker.handle_event(_key_event(k.K_RETURN))  # type: ignore[attr-defined]
        return picker.next_scene()  # type: ignore[attr-defined]

    sp, fp, gp, np_, vp = (
        stroop_game._Phase,
        flanker_game._Phase,
        gono_game._Phase,
        nback_game._Phase,
        vs_game._Phase,
    )
    down12 = (None,) + (k.K_DOWN,) * 12
    seeded = lambda seed: random.Random(seed)  # noqa: E731
    return [
        ("stroop-level", lambda pm, s: StroopLevelScene(pm, s), one),
        ("stroop-instructions", stroop(STROOP_MEDIUM, sp.INSTRUCTIONS), one),
        ("stroop-countdown", stroop(STROOP_MEDIUM, sp.COUNTDOWN, hold=False), one),
        ("stroop-iti", stroop(STROOP_MEDIUM, sp.ITI, _trial_index=5), one),
        ("stroop-stimulus", stroop(STROOP_MEDIUM, sp.STIMULUS, _trial_index=5), one),
        ("stroop-stimulus-hard", stroop(STROOP_HARD, sp.STIMULUS, _trial_index=5), one),
        (
            "stroop-feedback",
            stroop(STROOP_MEDIUM, sp.FEEDBACK, _last_rt=612.0, _last_correct=True),
            one,
        ),
        (
            "stroop-wrong",
            stroop(STROOP_MEDIUM, sp.FEEDBACK, _last_rt=701.0, _last_correct=False),
            one,
        ),
        (
            "stroop-too-slow",
            stroop(STROOP_MEDIUM, sp.FEEDBACK, _last_rt=None, _last_correct=False),
            one,
        ),
        ("stroop-break", stroop(STROOP_MEDIUM, sp.BETWEEN_BLOCKS, _trial_index=18), one),
        ("stroop-picker", stroop_picker(3), one),
        ("stroop-picker-many", stroop_picker(13), down12),
        ("stroop-picker-empty", stroop_picker(0), one),
        ("stroop-analysis", stroop_analysis, one),
        ("flanker-level", lambda pm, s: FlankerLevelScene(pm, s), one),
        ("flanker-fixation", flanker(fp.FIXATION, _trial_idx=5), one),
        ("flanker-stimulus", flanker(fp.STIMULUS, _trial_idx=5), one),
        ("flanker-feedback", flanker(fp.FEEDBACK, _last_correct=True, _last_rt=432.0), one),
        ("flanker-wrong", flanker(fp.FEEDBACK, _last_correct=False, _last_rt=2000.0), one),
        ("flanker-break", flanker(fp.BETWEEN_BLOCKS, _trial_idx=24), one),
        (
            "flanker-analysis",
            analysis(
                FlankerAnalysisScene,
                lambda p: _flanker_csv(p, seeded(1), ("congruent", "incongruent")),
            ),
            one,
        ),
        (
            "flanker-analysis-one-condition",
            analysis(FlankerAnalysisScene, lambda p: _flanker_csv(p, seeded(1), ("congruent",))),
            one,
        ),
        ("gono-level", lambda pm, s: GoNoGoLevelScene(pm, s), one),
        ("gono-fixation", gono(gp.FIXATION), one),
        ("gono-go", gono(gp.STIMULUS, "go"), one),
        ("gono-nogo", gono(gp.STIMULUS, "nogo"), one),
        ("gono-feedback", gono_feedback(True), one),
        ("gono-wrong", gono_feedback(False), one),
        ("gono-break", gono(gp.BETWEEN_BLOCKS, _trial_idx=40), one),
        ("gono-analysis", analysis(GoNoGoAnalysisScene, lambda p: _gono_csv(p, seeded(2))), one),
        (
            "gono-analysis-no-nogo",
            analysis(GoNoGoAnalysisScene, lambda p: _gono_csv(p, seeded(2), nogo=False)),
            one,
        ),
        ("nback-level", lambda pm, s: NBackLevelScene(pm, s), one),
        ("nback-stimulus", nback(np_.STIMULUS, _trial_in_block=3), one),
        (
            "nback-feedback",
            nback(np_.FEEDBACK, _last_pos_correct=True, _last_let_correct=True),
            one,
        ),
        ("nback-wrong", nback(np_.FEEDBACK, _last_pos_correct=False), one),
        ("nback-break", nback(np_.BETWEEN_BLOCKS, _block_idx=1), one),
        ("nback-analysis", analysis(NBackAnalysisScene, lambda p: _nback_csv(p, seeded(3))), one),
        (
            "nback-analysis-adaptive",
            analysis(NBackAnalysisScene, lambda p: _nback_csv(p, seeded(3), adaptive=True)),
            one,
        ),
        (
            "nback-analysis-no-matches",
            analysis(NBackAnalysisScene, lambda p: _nback_csv(p, seeded(3), matches=False)),
            one,
        ),
        ("rt-analysis", rt_analysis, one),
        ("rt-picker", rt_picker(3), one),
        ("rt-picker-many", rt_picker(13), down12),
        ("rt-picker-empty", rt_picker(0), one),
        ("vs-level", lambda pm, s: VisualSearchLevelScene(pm, s), one),
        ("vs-fixation", vs(vp.FIXATION), one),
        ("vs-search-letters", vs(vp.SEARCH), one),
        ("vs-search-shapes", vs(vp.SEARCH, "shapes"), one),
        ("vs-feedback", vs(vp.FEEDBACK, setup=vs_wrong), one),
        ("vs-block-break", vs(vp.BLOCK_BREAK, setup=vs_block_break), one),
        ("vs-summary", vs(vp.SUMMARY, setup=vs_all_answered), one),
        ("vs-analysis", analysis(VisualSearchAnalysisScene, lambda p: _vs_csv(p, seeded(4))), one),
        (
            "vs-analysis-one-condition",
            analysis(VisualSearchAnalysisScene, lambda p: _vs_csv(p, seeded(4), conjunction=False)),
            one,
        ),
        ("dash-mode", lambda pm, s: CognitiveDashboardModeScene(pm, s), one),
        ("dash-mode-data", dash_mode_with_data, one),
        ("dash-grid", dash(DashboardSession), one),
        ("dash-grid-done", dash(generate_synthetic), one),
        ("dash-detail", dash(generate_synthetic, _detail_idx=1), one),
        ("dash-detail-gono", dash(generate_synthetic, _detail_idx=3), one),
        ("dash-what-if", dash(generate_synthetic, _show_what_if=True), one),
        ("dash-mini-rt", mini(mini_tasks.MiniRTScene), one),
        ("dash-mini-stroop", mini(mini_tasks.MiniStroopScene), one),
        ("dash-mini-flanker", mini(mini_tasks.MiniFlankerScene), one),
        ("dash-mini-gono", mini(mini_tasks.MiniGoNoGoScene), one),
    ]


# ── Batch 4: module 3 ("Statystyka"), the four lab games ──

# The lab games are Polish-only in-game.
_BATCH4_SLUGS = (
    "dp-a",
    "dp-b",
    "dp-b-given-up",
    "dp-c",
    "dp-summary",
    "ct-a",
    "ct-a-popup",
    "ct-b",
    "ct-b-answered",
    "ct-c",
    "ct-summary",
    "ha-a",
    "ha-a-scrolled",
    "ha-b",
    "ha-b-run",
    "ha-c",
    "ha-c-popup",
    "ha-summary",
    "ps-a",
    "ps-b",
    "ps-b-confirmed",
    "ps-c",
    "ps-summary",
)


def _lab_phase(scene: Any, idx: int) -> Any:
    """The phase object at 0-based ``idx``, whichever phase attribute the scene keeps."""
    return scene._phases[idx]


def _open_popup(phase: Any) -> None:
    """Right-click the centre of the phase's first registered explanation rect."""
    rect = phase._popup._entries[0][0]
    phase._popup.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=rect.center))


def _batch4_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Every phase of module 3's lab games, a few deeper states and each summary."""
    from cognitive_data_arcade.games.correlation_trap.scene import CorrelationTrapScene
    from cognitive_data_arcade.games.distribution_playground.scene import (
        DistributionPlaygroundScene,
    )
    from cognitive_data_arcade.games.hypothesis_arena.scene import HypothesisArenaScene
    from cognitive_data_arcade.games.prediction_slider.scene import PredictionSliderScene

    k = pygame
    one: tuple[int | None, ...] = (None,)

    def lab(cls: Any, phase: int = 0, setup: Callable[[Any], None] | None = None) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            scene = cls(pm, s)
            for _ in range(phase):
                scene.handle_event(_key_event(k.K_RIGHT))
            if setup is not None:
                setup(_lab_phase(scene, phase))
            return scene

        return make

    def scroll_to_end(ph: Any) -> None:
        ph._scroll_y = ph._max_scroll()

    dp, ct = DistributionPlaygroundScene, CorrelationTrapScene
    ha, ps = HypothesisArenaScene, PredictionSliderScene
    return [
        ("dp-a", lab(dp), one),
        ("dp-b", lab(dp, 1), one),
        ("dp-b-given-up", lab(dp, 1, lambda ph: ph.give_up()), one),
        ("dp-c", lab(dp, 2), one),
        ("dp-summary", lab(dp), (None, k.K_q)),
        ("ct-a", lab(ct), one),
        ("ct-a-popup", lab(ct, 0, _open_popup), one),
        ("ct-b", lab(ct, 1), one),
        ("ct-b-answered", lab(ct, 1, lambda ph: ph._answer(True)), one),
        ("ct-c", lab(ct, 2), one),
        ("ct-summary", lab(ct), (None, k.K_q)),
        ("ha-a", lab(ha), one),
        ("ha-a-scrolled", lab(ha, 0, scroll_to_end), one),
        ("ha-b", lab(ha, 1), one),
        ("ha-b-run", lab(ha, 1, lambda ph: ph._run_experiment()), one),
        ("ha-c", lab(ha, 2), one),
        ("ha-c-popup", lab(ha, 2, _open_popup), one),
        ("ha-summary", lab(ha), (None, k.K_q)),
        ("ps-a", lab(ps), one),
        ("ps-b", lab(ps, 1), one),
        ("ps-b-confirmed", lab(ps, 1, lambda ph: ph._confirm()), one),
        ("ps-c", lab(ps, 2), one),
        ("ps-summary", lab(ps), (None, k.K_q)),
    ]


# ── Batch 5: module 4 ("Machine learning"), the three round games ──

# The round games are Polish-only in-game.
_BATCH5_SLUGS = (
    "cb-draw",
    "cb-draw-line",
    "cb-draw-short",
    "cb-draw-hint",
    "cb-result",
    "cb-result-last",
    "cb-session",
    "om-draw",
    "om-draw-k1",
    "om-draw-hint",
    "om-result",
    "om-session",
    "aa-round-timeseries",
    "aa-round-barchart",
    "aa-round-scatter",
    "aa-round-histogram",
    "aa-round-boxplot",
    "aa-round-heatmap",
    "aa-round-selected",
    "aa-round-late",
    "aa-round-hint",
    "aa-result",
    "aa-session",
)
_B5_SEED = 7
_HINT_AT = (300, 300)  # inside the plot or chart of every round screen, before and after


def _zigzag(rect: pygame.Rect, frac: float) -> list[tuple[int, int]]:
    """A near-vertical line down the middle of *rect*, over *frac* of its height."""
    n = 40
    top = rect.y + int(rect.h * (1 - frac) / 2)
    step = rect.h * frac / n
    return [(rect.centerx + (i % 3) * 4, int(top + i * step)) for i in range(n + 1)]


def _right_click(scene: Any, pos: tuple[int, int]) -> None:
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=pos))


def _cb_round(idx: int = 0, score: int = 0, results: list[dict] | None = None) -> Any:
    from cognitive_data_arcade.games.classifier_battle.phase_draw import PhaseDrawScene
    from cognitive_data_arcade.games.classifier_battle.scenarios import SCENARIOS

    return PhaseDrawScene(SCENARIOS[idx], idx, _B5_SEED, score, results or [])


def _cb_play(rounds: int) -> Any:
    """Confirm *rounds* rounds with a full-height line; returns the last round result."""
    scene = _cb_round()
    result: Any = None
    for i in range(rounds):
        scene._canvas._polyline = _zigzag(scene._canvas.rect, 1.0)
        scene._confirm()
        result = scene.next_scene()
        if i < rounds - 1:
            result._advance()
            scene = result.next_scene()
    return result


def _om_round() -> Any:
    from cognitive_data_arcade.games.overfitting_monster.phase_draw import PhaseDrawScene
    from cognitive_data_arcade.games.overfitting_monster.scenarios import SCENARIOS

    order = list(range(len(SCENARIOS)))
    return PhaseDrawScene(SCENARIOS[order[0]], 0, _B5_SEED, 0, [], order)


def _om_play(rounds: int) -> Any:
    scene = _om_round()
    result: Any = None
    for i in range(rounds):
        scene._confirm()
        result = scene.next_scene()
        if i < rounds - 1:
            result._advance()
            scene = result.next_scene()
    return result


def _aa_round(chart_type: str = "timeseries") -> Any:
    from cognitive_data_arcade.games.anomaly_alert.phase_round import PhaseRoundScene
    from cognitive_data_arcade.games.anomaly_alert.scenarios import SCENARIOS

    idx = next(i for i, sc in enumerate(SCENARIOS) if sc.chart_type == chart_type)
    return PhaseRoundScene(SCENARIOS[idx], idx, [], _B5_SEED)


def _aa_select_hit_and_false_alarm(scene: Any) -> None:
    hit = next(i for i, el in enumerate(scene._elements) if el.is_anomaly)
    miss = next(i for i, el in enumerate(scene._elements) if not el.is_anomaly)
    scene._selected = {hit, miss}


def _aa_play(rounds: int) -> Any:
    scene = _aa_round()
    result: Any = None
    for i in range(rounds):
        scene._confirm()
        result = scene.next_scene()
        if i < rounds - 1:
            result._advance()
            scene = result.next_scene()
    return result


def _batch5_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Every screen of module 4's round games, with the states a student meets."""
    one: tuple[int | None, ...] = (None,)

    def cb_line(frac: float) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            scene = _cb_round()
            scene._canvas._polyline = _zigzag(scene._canvas.rect, frac)
            return scene

        return make

    def cb_hint(pm: object, s: object) -> object:
        scene = _cb_round()
        _right_click(scene, _HINT_AT)
        return scene

    def cb_session(pm: object, s: object) -> object:
        last = _cb_play(5)
        last._advance()
        session = last.next_scene()
        session._pm, session._strings = pm, s
        return session

    def om_k1(pm: object, s: object) -> object:
        scene = _om_round()
        scene._k_slider._value = 1
        scene._recompute()
        return scene

    def om_hint(pm: object, s: object) -> object:
        scene = _om_round()
        _right_click(scene, _HINT_AT)
        return scene

    def om_session(pm: object, s: object) -> object:
        last = _om_play(5)
        last._advance()
        return last.next_scene()

    def aa_round(chart_type: str) -> SceneFactory:
        return lambda pm, s: _aa_round(chart_type)

    def aa_selected(pm: object, s: object) -> object:
        scene = _aa_round()
        _aa_select_hit_and_false_alarm(scene)
        return scene

    def aa_late(pm: object, s: object) -> object:
        scene = _aa_round()
        scene.update(46_000)
        return scene

    def aa_hint(pm: object, s: object) -> object:
        scene = _aa_round()
        _right_click(scene, _HINT_AT)
        return scene

    def aa_result(pm: object, s: object) -> object:
        scene = _aa_round()
        _aa_select_hit_and_false_alarm(scene)
        scene._confirm()
        return scene.next_scene()

    def aa_session(pm: object, s: object) -> object:
        last = _aa_play(6)
        last._advance()
        session = last.next_scene()
        session._pm, session._strings = pm, s
        return session

    return [
        ("cb-draw", lambda pm, s: _cb_round(), one),
        ("cb-draw-line", cb_line(1.0), one),
        ("cb-draw-short", cb_line(0.3), one),
        ("cb-draw-hint", cb_hint, one),
        ("cb-result", lambda pm, s: _cb_play(1), one),
        ("cb-result-last", lambda pm, s: _cb_play(5), one),
        ("cb-session", cb_session, one),
        ("om-draw", lambda pm, s: _om_round(), one),
        ("om-draw-k1", om_k1, one),
        ("om-draw-hint", om_hint, one),
        ("om-result", lambda pm, s: _om_play(1), one),
        ("om-session", om_session, one),
        *[
            (f"aa-round-{t}", aa_round(t), one)
            for t in ("timeseries", "barchart", "scatter", "histogram", "boxplot", "heatmap")
        ],
        ("aa-round-selected", aa_selected, one),
        ("aa-round-late", aa_late, one),
        ("aa-round-hint", aa_hint, one),
        ("aa-result", aa_result, one),
        ("aa-session", aa_session, one),
    ]


# ── Batch 6: module 5 ("Język i NLP"), the four round games ──

# The round games are Polish-only in-game.
_BATCH6_SLUGS = (
    "ec-round",
    "ec-round-tagged",
    "ec-round-hint",
    "ec-round-long",
    "ec-result",
    "ec-result-beat",
    "ec-session",
    "ss-neighbors",
    "ss-neighbors-selected",
    "ss-odd",
    "ss-bridge",
    "ss-analogy",
    "ss-hint",
    "ss-feedback-partial",
    "ss-feedback-wrong",
    "ss-session",
    "td-name",
    "td-assign",
    "td-intruder",
    "td-hint",
    "td-feedback-wrong",
    "td-feedback-assign",
    "td-feedback-intruder",
    "td-session",
)
_EC_HINT_AT = (300, 600)  # inside the sentence area and off every chip, before and after
_EC_TAGGED_TEXT = "Badani nie wyrazili zadowolenia z przebiegu sesji."


def _ec_sentences() -> list[Any]:
    """Eight fixed sentences: the first of each trap, then the second negation and irony."""
    from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

    traps = ("clear_pos", "clear_neg", "negation", "intensity", "irony", "mixed")
    picked = [next(s for s in SENTENCE_BANK if s.trap == t) for t in traps]
    for trap in ("negation", "irony"):
        picked.append([s for s in SENTENCE_BANK if s.trap == trap][1])
    return picked


def _ec_round(idx: int = 0, sentences: list[Any] | None = None) -> Any:
    from cognitive_data_arcade.games.emotion_classifier.phase_round import PhaseRoundScene

    return PhaseRoundScene(sentences or _ec_sentences(), idx, 0, [])


def _ec_tagged_round() -> Any:
    sentences = _ec_sentences()
    idx = next(i for i, s in enumerate(sentences) if s.text == _EC_TAGGED_TEXT)
    scene = _ec_round(idx, sentences)
    scene._tagged = {"zadowolenia": "negative"}
    scene._verdict = "negative"
    return scene


def _shown(scene: Any) -> Any:
    """The screen a confirmed answer leads to: the scene itself, or the one it hands over."""
    if scene.is_done() and scene.next_scene() is not None:
        return scene.next_scene()
    return scene


def _ss_mission(idx: int) -> Any:
    from cognitive_data_arcade.games.semantic_space.missions import build_session
    from cognitive_data_arcade.games.semantic_space.phase_mission import PhaseMissionScene

    random.seed(_B5_SEED)  # the analogy options are shuffled
    return PhaseMissionScene(build_session(), idx, 0, [])


def _td_mission(idx: int) -> Any:
    from cognitive_data_arcade.games.topic_detective.missions import build_session
    from cognitive_data_arcade.games.topic_detective.phase_mission import PhaseMissionScene

    random.seed(_B5_SEED)  # the intruder chips are shuffled
    return PhaseMissionScene(build_session(), idx, 0, [])


def _batch6_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Every screen of module 5's round games, with the states a student meets."""
    one: tuple[int | None, ...] = (None,)

    def ec_hint(pm: object, s: object) -> object:
        scene = _ec_round()
        _right_click(scene, _EC_HINT_AT)
        return scene

    def ec_long(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.emotion_classifier.sentences import SENTENCE_BANK

        sentences = _ec_sentences()
        sentences[0] = max(SENTENCE_BANK, key=lambda x: len(x.text))
        return _ec_round(0, sentences)

    def ec_result(pm: object, s: object) -> object:
        scene = _ec_round()
        scene._verdict = scene._sentence.truth
        scene._submit()
        return scene.next_scene()

    def ec_result_beat(pm: object, s: object) -> object:
        scene = _ec_tagged_round()
        scene._submit()
        return scene.next_scene()

    def ec_session(pm: object, s: object) -> object:
        sentences = _ec_sentences()
        scene = _ec_round(0, sentences)
        for sentence in sentences:
            scene._verdict = sentence.truth
            scene._submit()
            result = scene.next_scene()
            result._advance()
            scene = result.next_scene()
        scene._pm, scene._strings = pm, s
        return scene

    def ss_selected(pm: object, s: object) -> object:
        scene = _ss_mission(0)
        scene._selected = set(scene._mission.answers[:2])
        return scene

    def ss_hint(pm: object, s: object) -> object:
        scene = _ss_mission(0)
        _right_click(scene, _HINT_AT)
        return scene

    def ss_partial(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.semantic_space.word_data import WORDS

        scene = _ss_mission(0)
        m = scene._mission
        wrong = next(w for w in WORDS if w not in m.answers and w != m.target)
        scene._selected = set(m.answers[:2]) | {wrong}
        scene._submit()
        return _shown(scene)

    def ss_wrong(pm: object, s: object) -> object:
        scene = _ss_mission(1)
        scene._selected = {"radosc"}
        scene._submit()
        return _shown(scene)

    def ss_session(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.semantic_space.missions import build_session
        from cognitive_data_arcade.games.semantic_space.phase_result import PhaseResultScene

        outcome = [(True, 30), (False, 0), (False, 15), (True, 20), (True, 25), (False, 0),
                   (True, 30), (False, 0)]  # fmt: skip
        results = [
            {"type": m.type, "correct": ok, "score": pts}
            for m, (ok, pts) in zip(build_session(), outcome, strict=True)
        ]
        random.seed(_B5_SEED)  # the insight is drawn at random
        return PhaseResultScene(session_score=135, round_results=results, pm=pm, strings=s)

    def td_hint(pm: object, s: object) -> object:
        scene = _td_mission(0)
        _right_click(scene, _HINT_AT)
        return scene

    def td_answer(idx: int, answer: str | None = None) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            scene = _td_mission(idx)
            scene._selected = {answer or scene._mission.answer}
            scene._submit()
            return _shown(scene)

        return make

    def td_session(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.topic_detective.missions import build_session
        from cognitive_data_arcade.games.topic_detective.phase_result import PhaseResultScene

        outcome = [(True, 15), (True, 15), (False, 0), (True, 20), (False, 0), (True, 20),
                   (True, 25), (False, 0)]  # fmt: skip
        results = [
            {"type": m.type, "correct": ok, "score": pts}
            for m, (ok, pts) in zip(build_session(), outcome, strict=True)
        ]
        random.seed(_B5_SEED)
        return PhaseResultScene(session_score=110, round_results=results, pm=pm, strings=s)

    return [
        ("ec-round", lambda pm, s: _ec_round(), one),
        ("ec-round-tagged", lambda pm, s: _ec_tagged_round(), one),
        ("ec-round-hint", ec_hint, one),
        ("ec-round-long", ec_long, one),
        ("ec-result", ec_result, one),
        ("ec-result-beat", ec_result_beat, one),
        ("ec-session", ec_session, one),
        ("ss-neighbors", lambda pm, s: _ss_mission(0), one),
        ("ss-neighbors-selected", ss_selected, one),
        ("ss-odd", lambda pm, s: _ss_mission(1), one),
        ("ss-bridge", lambda pm, s: _ss_mission(4), one),
        ("ss-analogy", lambda pm, s: _ss_mission(6), one),
        ("ss-hint", ss_hint, one),
        ("ss-feedback-partial", ss_partial, one),
        ("ss-feedback-wrong", ss_wrong, one),
        ("ss-session", ss_session, one),
        ("td-name", lambda pm, s: _td_mission(0), one),
        ("td-assign", lambda pm, s: _td_mission(3), one),
        ("td-intruder", lambda pm, s: _td_mission(6), one),
        ("td-hint", td_hint, one),
        ("td-feedback-wrong", td_answer(0, "nauka"), one),
        ("td-feedback-assign", td_answer(3), one),
        ("td-feedback-intruder", td_answer(6), one),
        ("td-session", td_session, one),
    ]


_BATCH7_SLUGS = (
    "sn-empty",
    "sn-built",
    "sn-epidemic",
    "sn-summary",
    "mi-spreader",
    "mi-factchecker",
    "mi-result-spreader",
    "mi-result-factchecker",
    "mi-session",
    "rb-user",
    "rb-curator",
    "rb-algo",
    "rb-act-result",
    "rb-session",
    "bbs-applicant",
    "bbs-applicant-result",
    "bbs-engineer",
    "bbs-engineer-result",
    "bbs-regulator",
    "bbs-regulator-chosen",
    "bbs-session",
    "ywtd-prereq-missing",
    "ywtd-prereq-ready",
    "ywtd-reveal",
    "ywtd-profile",
    "ywtd-connection",
    "ywtd-result",
    "at-domain",
    "at-act",
    "at-consequences",
    "at-judge",
    "at-verdict",
    "at-session",
)
# A 3 x 4 grid inside the left network area, before and after the restyle.
_SN_NODES = [(130 + 90 * c, 170 + 90 * r) for r in range(3) for c in range(4)]
_SN_EDGES = [(0, 1), (1, 2), (2, 3), (0, 4), (1, 5), (2, 6), (3, 7), (4, 5), (5, 6),
             (6, 7), (4, 8), (5, 9), (6, 10), (7, 11), (5, 10)]  # fmt: skip


def _sn_built() -> Any:
    from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

    random.seed(_B5_SEED)
    scene = SocialNetworkScene()
    for x, y in _SN_NODES:
        scene._add_node(float(x), float(y))
    for a, b in _SN_EDGES:
        scene._left.edges.append((a, b))
        scene._left.nodes[a].degree += 1
        scene._left.nodes[b].degree += 1
    scene._on_click(scene._btn_random.center)
    return scene


def _mi_act(act: str) -> Any:
    from cognitive_data_arcade.games.misinformation.networks import ROUNDS
    from cognitive_data_arcade.games.misinformation.phase_act import PhaseActScene

    random.seed(_B5_SEED)
    scene = PhaseActScene(ROUNDS[0], 0, act, [])
    scene._timer_ms = 18_000.0  # the clock reads 0:42
    return scene


def _rb_state() -> Any:
    from cognitive_data_arcade.games.recommendation_bubble.game_state import (
        GameState,
        diversity,
        profile_from_clicks,
    )

    state = GameState()
    clicks = {"SPORT": 6, "POLITYKA": 2, "NAUKA": 1, "MUZYKA": 1, "MODA": 0}
    state.bubble = profile_from_clicks(clicks)
    state.diversity_act1 = diversity(state.bubble)
    return state


def _bbs_state() -> Any:
    from cognitive_data_arcade.games.bias_blind_spot.game_state import (
        STARTING_BIAS,
        GameState,
        compute_score_engineer,
    )

    state = GameState(act1_choice="zipcode", act1_correct=True)
    state.bias_rounds = [21.0, 14.0, 9.0]
    state.accuracy_rounds = [0.76, 0.71, 0.58]
    state.regulator_choice = "calibration"
    state.score_engineer = compute_score_engineer(STARTING_BIAS - 9.0, 0.58)
    return state


def _ywtd_state() -> Any:
    from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
    from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import (
        SYNTHETIC_PROFILE,
    )

    return GameState(profile=SYNTHETIC_PROFILE)


def _at_state(domain: str = "hiring") -> Any:
    """A state after the first card of each act, with the deltas applied as the game does."""
    from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA
    from cognitive_data_arcade.games.architects_trial.game_state import GameState

    state = GameState(domain=domain)
    for act in (1, 2, 3):
        card = DOMAIN_DATA[domain][f"act{act}_cards"][0]
        state.decisions.append(card.key)
        state.fairness_score = min(100, max(0, state.fairness_score + card.fairness_delta))
        state.compliance_score = min(100, max(0, state.compliance_score + card.compliance_delta))
        state.effectiveness_score = min(
            100, max(0, state.effectiveness_score + card.effectiveness_delta)
        )
    return state


def _batch7_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Every screen of module 6's games, with the states a student meets."""
    one: tuple[int | None, ...] = (None,)

    def sn_empty(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.social_network.game import SocialNetworkScene

        return SocialNetworkScene()

    def sn_epidemic(pm: object, s: object) -> object:
        scene = _sn_built()
        scene._start_spread(True)
        for _ in range(3):
            scene._do_sir_step()
        scene._auto_play = True
        return scene

    def sn_summary(pm: object, s: object) -> object:
        scene = _sn_built()
        scene._on_key(pygame.K_q)
        return scene

    def mi_result(act: str) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            scene = _mi_act(act)
            scene._end_act()
            return scene.next_scene()

        return make

    def mi_session(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.misinformation.phase_result import PhaseResultScene
        from cognitive_data_arcade.games.misinformation.session import ActRecord

        rows = [(80, 10, 4), (62, 10, 9), (70, 10, 3), (48, 0, 12), (60, 10, 2), (31, 0, 14)]
        records = [
            ActRecord(i // 2, ("spreader", "factchecker")[i % 2], pct, bonus, clicks)
            for i, (pct, bonus, clicks) in enumerate(rows)
        ]
        return PhaseResultScene(records)

    def rb_user(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.recommendation_bubble.phase_user import PhaseUserScene

        scene = PhaseUserScene(_rb_state())
        scene._clicks = {"SPORT": 6, "POLITYKA": 2, "NAUKA": 1, "MUZYKA": 1, "MODA": 0}
        return scene

    def rb_curator(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.recommendation_bubble.phase_curator import (
            PhaseCuratorScene,
        )

        scene = PhaseCuratorScene(_rb_state())
        scene._selected_slot = 3  # the category picker is open
        scene._swaps_left = 3
        return scene

    def rb_algo(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.recommendation_bubble.phase_algo import PhaseAlgoScene

        return PhaseAlgoScene(_rb_state())

    def rb_act_result(pm: object, s: object) -> object:
        scene = rb_user(pm, s)
        scene._finalise()
        return scene.next_scene()

    def rb_session(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.recommendation_bubble.phase_result import (
            PhaseResultScene,
        )

        state = _rb_state()
        state.curator_slots = ["SPORT", "POLITYKA", "NAUKA", "MUZYKA", "MODA", "SPORT"]
        state.diversity_act2 = 0.67
        state.score_curator = 66
        state.algo_clicked_cats = ["SPORT"] * 7 + ["POLITYKA", "NAUKA"]
        state.score_algo = 7 * 120 + 40 + 25
        state.diversity_act3 = 1 - 7 / 9
        return PhaseResultScene(state)

    def bbs_applicant(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
        from cognitive_data_arcade.games.bias_blind_spot.phase_applicant import (
            PhaseApplicantScene,
        )

        return PhaseApplicantScene(GameState())

    def bbs_applicant_result(pm: object, s: object) -> object:
        scene = bbs_applicant(pm, s)
        scene._choice = "income"
        scene._submit()
        return scene

    def bbs_engineer(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.bias_blind_spot.game_state import GameState
        from cognitive_data_arcade.games.bias_blind_spot.phase_engineer import (
            PhaseEngineerScene,
        )

        scene = PhaseEngineerScene(GameState(act1_choice="zipcode", act1_correct=True))
        scene._do_train()
        return scene

    def bbs_engineer_result(pm: object, s: object) -> object:
        scene = bbs_engineer(pm, s)
        scene._next_round_or_finish()
        scene._selected = {"zip_code", "debt_ratio"}
        scene._do_train()
        scene._next_round_or_finish()
        scene._selected = {"income"}
        scene._do_train()
        scene._next_round_or_finish()
        return scene

    def bbs_regulator(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.bias_blind_spot.phase_regulator import (
            PhaseRegulatorScene,
        )

        return PhaseRegulatorScene(_bbs_state())

    def bbs_regulator_chosen(pm: object, s: object) -> object:
        scene = bbs_regulator(pm, s)
        scene._choice = "calibration"
        scene._submit()
        return scene

    def bbs_session(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.bias_blind_spot.phase_result import PhaseResultScene

        return PhaseResultScene(_bbs_state())

    def ywtd_prereq(ready: bool) -> SceneFactory:
        def make(pm: object, s: object) -> object:
            from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
            from cognitive_data_arcade.games.you_were_the_dataset.phase_prerequisite import (
                PhasePrerequisiteScene,
            )

            data_dir = Path(tempfile.mkdtemp(prefix="ywtd-gallery-"))
            scene = PhasePrerequisiteScene(GameState(), {}, _data_dir=data_dir)
            if ready:
                scene._statuses = dict.fromkeys(scene._statuses, True)
                scene._all_done = True
            return scene

        return make

    def ywtd_reveal(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import PhaseRevealScene

        scene = PhaseRevealScene(_ywtd_state())
        scene.update(20_000)
        return scene

    def ywtd_profile(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.you_were_the_dataset.phase_profile import (
            PhaseProfileScene,
        )

        return PhaseProfileScene(_ywtd_state())

    def ywtd_connection(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.you_were_the_dataset.phase_connection import (
            PhaseConnectionScene,
        )

        scene = PhaseConnectionScene(_ywtd_state())
        scene.update(20_000)
        return scene

    def ywtd_result(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.you_were_the_dataset.phase_result import PhaseResultScene

        return PhaseResultScene(_ywtd_state())

    def at_domain(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.architects_trial.game_state import GameState
        from cognitive_data_arcade.games.architects_trial.phase_domain_picker import (
            PhaseDomainPickerScene,
        )

        scene = PhaseDomainPickerScene(GameState())
        scene._selected = 1
        return scene

    def at_act(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.architects_trial.game_state import GameState
        from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

        scene = PhaseActScene(GameState(domain="hiring"), 1)
        scene._selected = 0
        return scene

    def at_consequences(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.architects_trial.phase_consequences import (
            PhaseConsequencesScene,
        )

        scene = PhaseConsequencesScene(_at_state())
        scene.update(5_000)
        return scene

    def at_judge(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.architects_trial.phase_tribunal import (
            PhaseTribunalScene,
        )

        return PhaseTribunalScene(_at_state())

    def at_verdict(pm: object, s: object) -> object:
        scene = at_judge(pm, s)
        for _ in range(3):
            scene._respond(1)
        scene.update(2_000)
        return scene

    def at_session(pm: object, s: object) -> object:
        from cognitive_data_arcade.games.architects_trial.phase_result import PhaseResultScene

        return PhaseResultScene(_at_state())

    return [
        ("sn-empty", sn_empty, one),
        ("sn-built", lambda pm, s: _sn_built(), one),
        ("sn-epidemic", sn_epidemic, one),
        ("sn-summary", sn_summary, one),
        ("mi-spreader", lambda pm, s: _mi_act("spreader"), one),
        ("mi-factchecker", lambda pm, s: _mi_act("factchecker"), one),
        ("mi-result-spreader", mi_result("spreader"), one),
        ("mi-result-factchecker", mi_result("factchecker"), one),
        ("mi-session", mi_session, one),
        ("rb-user", rb_user, one),
        ("rb-curator", rb_curator, one),
        ("rb-algo", rb_algo, one),
        ("rb-act-result", rb_act_result, one),
        ("rb-session", rb_session, one),
        ("bbs-applicant", bbs_applicant, one),
        ("bbs-applicant-result", bbs_applicant_result, one),
        ("bbs-engineer", bbs_engineer, one),
        ("bbs-engineer-result", bbs_engineer_result, one),
        ("bbs-regulator", bbs_regulator, one),
        ("bbs-regulator-chosen", bbs_regulator_chosen, one),
        ("bbs-session", bbs_session, one),
        ("ywtd-prereq-missing", ywtd_prereq(False), one),
        ("ywtd-prereq-ready", ywtd_prereq(True), one),
        ("ywtd-reveal", ywtd_reveal, one),
        ("ywtd-profile", ywtd_profile, one),
        ("ywtd-connection", ywtd_connection, one),
        ("ywtd-result", ywtd_result, one),
        ("at-domain", at_domain, one),
        ("at-act", at_act, one),
        ("at-consequences", at_consequences, one),
        ("at-judge", at_judge, one),
        ("at-verdict", at_verdict, one),
        ("at-session", at_session, one),
    ]


def _shared_entries() -> list[tuple[str, SceneFactory, tuple[int | None, ...]]]:
    """Screens shared by every module: syllabus, act intros, quizzes, summaries."""
    from dataclasses import replace
    from datetime import date

    from cognitive_data_arcade.engine.badges import SessionResult
    from cognitive_data_arcade.lessons.lesson_03 import REFLECTION
    from cognitive_data_arcade.ui.act_intro_scene import ActIntroScene
    from cognitive_data_arcade.ui.daily_challenge_scene import DailyChallengeScene
    from cognitive_data_arcade.ui.menu import LessonMenuScene
    from cognitive_data_arcade.ui.module_complete_scene import ModuleCompleteScene
    from cognitive_data_arcade.ui.module_runner_scene import ModuleRunnerScene
    from cognitive_data_arcade.ui.onboarding_scene import OnboardingScene
    from cognitive_data_arcade.ui.options_scene import OptionsScene
    from cognitive_data_arcade.ui.quiz_scene import QuizScene
    from cognitive_data_arcade.ui.reflection_scene import ReflectionScene
    from cognitive_data_arcade.ui.reset_confirm_scene import ResetConfirmScene
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene
    from cognitive_data_arcade.ui.syllabus_scene import SyllabusScene

    def summary(pm: Any, s: Any) -> object:
        session = SessionResult(
            task_name="reaction_time",
            participant_id="p1",
            session_id="s1",
            total_trials=20,
            correct_trials=18,
            avg_reaction_time_ms=280.0,
            min_reaction_time_ms=200.0,
            max_reaction_time_ms=400.0,
            arcade_points_earned=70,
            science_points_earned=0,
        )
        before = replace(pm.load(), arcade_points=400)
        after = replace(before, arcade_points=600)
        return SessionSummaryScene(session, ["quick_reflex"], before, after, s, pm)

    def summary_plain(pm: Any, s: Any) -> object:
        """A game that measures no reaction time and earns no badge."""
        session = SessionResult(
            task_name="event_log_detective",
            participant_id="p1",
            session_id="s1",
            total_trials=7,
            correct_trials=5,
            avg_reaction_time_ms=0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
            arcade_points_earned=40,
            science_points_earned=0,
        )
        profile = pm.load()
        return SessionSummaryScene(session, [], profile, profile, s, pm)

    def summary_analysis(pm: Any, s: Any) -> object:
        """The busiest footer and badge row: analysis key plus the two longest badges."""
        session = SessionResult(
            task_name="reaction_time",
            participant_id="p1",
            session_id="s1",
            total_trials=20,
            correct_trials=18,
            avg_reaction_time_ms=280.0,
            min_reaction_time_ms=200.0,
            max_reaction_time_ms=400.0,
            arcade_points_earned=70,
            science_points_earned=0,
        )
        before = replace(pm.load(), arcade_points=400)
        after = replace(before, arcade_points=600)
        longest = max(s.badge_names, key=lambda b: len(s.badge_names[b]))
        csv = Path(tempfile.gettempdir()) / "gallery-rt.csv"
        return SessionSummaryScene(
            session, ["quick_reflex", longest], before, after, s, pm, csv_path=csv
        )

    def summary_goals_worst(pm: Any, s: Any) -> object:
        """Worst case for the goals self-check: two rows of badges and a level-up banner."""
        session = SessionResult(
            task_name="you_were_the_dataset",
            participant_id="p1",
            session_id="s1",
            total_trials=20,
            correct_trials=18,
            avg_reaction_time_ms=280.0,
            min_reaction_time_ms=200.0,
            max_reaction_time_ms=400.0,
            arcade_points_earned=70,
            science_points_earned=0,
        )
        before = replace(pm.load(), arcade_points=400)
        after = replace(before, arcade_points=600)
        return SessionSummaryScene(session, list(s.badge_names) * 2, before, after, s, pm)

    def module_complete_home(pm: Any, s: Any) -> object:
        scene = ModuleCompleteScene(0, pm, s)
        scene._show_home_prompt = True
        return scene

    def menu(pm: Any, s: Any) -> object:
        return LessonMenuScene(pm, s)

    def menu_busy(pm: Any, s: Any) -> object:
        """Worst case for the top bar and panel: all done, long streak, module running."""
        from cognitive_data_arcade.data.lesson_catalogue import LESSONS

        profile = pm.load()
        profile.completed_lessons = [lesson.num for lesson in LESSONS]
        profile.streak_days = 999
        profile.current_module_idx = 5
        pm.save(profile)
        return LessonMenuScene(pm, s)

    def menu_all_expanded(pm: Any, s: Any) -> object:
        """Every module open: the tree scrolls and the last lesson stays in view."""
        pm.set_menu_expanded(range(6))
        return LessonMenuScene(pm, s, 30)

    return [
        ("menu-busy", menu_busy, (None,)),
        ("menu-module-3", lambda pm, s: LessonMenuScene(pm, s, 12), (None,)),
        ("menu-all-expanded", menu_all_expanded, (None,)),
        ("menu-module-card", lambda pm, s: LessonMenuScene(pm, s, 5), (None, pygame.K_LEFT)),
        ("syllabus", lambda pm, s: SyllabusScene(pm, s, menu(pm, s)), (None,)),
        ("act-intro", lambda pm, s: ActIntroScene(0, pm, s, menu(pm, s)), (None,)),
        ("quiz", lambda pm, s: QuizScene(1, pm, s, menu(pm, s)), (None, pygame.K_1)),
        ("reflection", lambda pm, s: ReflectionScene(REFLECTION, s, menu(pm, s)), (None,)),
        ("module-complete", lambda pm, s: ModuleCompleteScene(0, pm, s), (None,)),
        ("module-runner", lambda pm, s: ModuleRunnerScene(0, pm, s), (None,)),
        (
            "daily-challenge",
            lambda pm, s: DailyChallengeScene(pm, s, menu(pm, s), today=date(2026, 12, 22)),
            (None, pygame.K_RETURN, pygame.K_1),
        ),
        ("reset-confirm", lambda pm, s: ResetConfirmScene(pm, s, menu(pm, s)), (None,)),
        ("onboarding", lambda pm, s: OnboardingScene(pm), (None,)),
        ("options", lambda pm, s: OptionsScene(pm, s, None), (None,)),
        ("session-summary", summary, (None,)),
        ("session-summary-plain", summary_plain, (None,)),
        ("session-summary-analysis", summary_analysis, (None,)),
        ("session-summary-goals-worst", summary_goals_worst, (None,)),
        ("module-runner-last", lambda pm, s: ModuleRunnerScene(5, pm, s), (None,)),
        ("module-complete-home", module_complete_home, (None,)),
        ("module-complete-last", lambda pm, s: ModuleCompleteScene(5, pm, s), (None,)),
        ("quiz-start", lambda pm, s: QuizScene(1, pm, s, menu(pm, s)), (None,)),
    ]


def _make_pm(tmp: Path, lang: str) -> object:
    from cognitive_data_arcade.profile.manager import ProfileManager

    pm = ProfileManager(tmp / "profile.json")
    profile = pm.load()
    profile.language = lang
    profile.completed_lessons = [1, 2, 3]
    profile.streak_days = 3
    pm.save(profile)
    return pm


def _follow(scene: object) -> object:
    for _ in range(10):
        if scene is None or not scene.is_done():  # type: ignore[attr-defined]
            return scene
        scene = scene.next_scene()  # type: ignore[attr-defined]
    return scene


def _key_event(key: int) -> pygame.event.Event:
    uni = {pygame.K_SPACE: " ", pygame.K_RETURN: "\r"}.get(key, "")
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=uni, scancode=0)


def _capture(
    slug: str,
    scene: object,
    steps: tuple[int | None, ...],
    slug_dir: Path,
    has_glyph: Callable[[str], bool],
) -> dict[str, list[Issue]]:
    frames: dict[str, list[Issue]] = {}
    prev: bytes | None = None
    idx = 0
    for step in steps:
        key = f"{slug}/{idx:02d}"
        try:
            if step is not None and scene is not None:
                scene.handle_event(_key_event(step))  # type: ignore[attr-defined]
                scene = _follow(scene)
            for _ in range(_UPDATES_PER_STEP):
                if scene is None:
                    break
                scene.update(_DT_MS)  # type: ignore[attr-defined]
                scene = _follow(scene)
            if scene is None:
                break
            _TRACE.clear()
            canvas = TracingCanvas(CANVAS_SIZE)
            canvas.fill(_FILL)
            scene.draw(canvas)  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001 — a gallery gap must not stop the run
            frames[key] = [Issue("error", slug, repr(exc))]
            break
        data = pygame.image.tobytes(canvas, "RGB")
        if data == prev:
            continue
        prev = data
        slug_dir.mkdir(parents=True, exist_ok=True)
        pygame.image.save(canvas, str(slug_dir / f"{idx:02d}.png"))
        frames[key] = find_issues(canvas.blits, CANVAS_SIZE, has_glyph)
        idx += 1
    _TRACE.clear()
    return frames


def _dump(path: Path, issues: dict[str, list[Issue]]) -> None:
    payload = {k: [asdict(i) for i in v] for k, v in sorted(issues.items())}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


def render(
    out_dir: Path, lang: str = "pl", only: list[str] | None = None
) -> dict[str, list[Issue]]:
    """Render every gallery entry (or only the given slugs) into *out_dir*."""
    import numpy as np

    from cognitive_data_arcade.engine.i18n import get_strings

    out_dir.mkdir(parents=True, exist_ok=True)
    pygame.init()
    pygame.display.set_mode(CANVAS_SIZE)
    all_issues: dict[str, list[Issue]] = {}
    with _patched():
        has_glyph = _glyph_checker()
        strings = get_strings(lang)
        for slug, factory, steps in _entries():
            if only and slug not in only:
                continue
            with tempfile.TemporaryDirectory() as tmp:
                random.seed(1234)
                np.random.seed(1234)
                try:
                    pm = _make_pm(Path(tmp), lang)
                    scene = factory(pm, strings)
                except Exception as exc:  # noqa: BLE001
                    all_issues[f"{slug}/00"] = [Issue("error", slug, repr(exc))]
                    continue
                if scene is None:
                    all_issues[f"{slug}/00"] = [Issue("error", slug, "factory returned None")]
                    continue
                all_issues.update(_capture(slug, scene, steps, out_dir / slug, has_glyph))
    _dump(out_dir / "issues.json", all_issues)
    return all_issues


# ── Compare ─────────────────────────────────────────────────────────────────


def _load(path: Path) -> dict[str, list[Issue]]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {k: [Issue(**i) for i in v] for k, v in raw.items()}


def compare(before: Path, after: Path, out_dir: Path) -> dict[str, list[Issue]]:
    """Write side-by-side PNGs and return the issues present after but not before."""
    out_dir.mkdir(parents=True, exist_ok=True)
    old, new = _load(before / "issues.json"), _load(after / "issues.json")
    fresh: dict[str, list[Issue]] = {}
    for key, issues in sorted(new.items()):
        seen = {(i.kind, i.text) for i in old.get(key, [])}
        added = [i for i in issues if (i.kind, i.text) not in seen]
        if added:
            fresh[key] = added
    rows: list[str] = []
    for key in sorted(set(old) | set(new)):
        slug, frame = key.split("/")
        pair = pygame.Surface((1024, 384))
        pair.fill((0, 0, 0))
        for i, root in enumerate((before, after)):
            png = root / slug / f"{frame}.png"
            if png.exists():
                img = pygame.transform.smoothscale(pygame.image.load(str(png)), (512, 384))
                pair.blit(img, (512 * i, 0))
        (out_dir / slug).mkdir(parents=True, exist_ok=True)
        pygame.image.save(pair, str(out_dir / slug / f"{frame}.png"))
        notes = "".join(
            f"<li><b>{i.kind}</b> {_esc(i.text)} <small>{_esc(i.detail)}</small></li>"
            for i in fresh.get(key, [])
        )
        rows.append(f"<h3>{key}</h3><img src='{slug}/{frame}.png' width=1024><ul>{notes}</ul>")
    (out_dir / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Gallery compare</title>"
        "<body style='background:#111;color:#ddd;font-family:sans-serif'>" + "".join(rows),
        encoding="utf-8",
    )
    _dump(out_dir / "new_issues.json", fresh)
    return fresh


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _summary(issues: dict[str, list[Issue]]) -> str:
    counts: dict[str, int] = {}
    for items in issues.values():
        for i in items:
            counts[i.kind] = counts.get(i.kind, 0) + 1
    return ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "no issues"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.gallery")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_render = sub.add_parser("render")
    p_render.add_argument("out", type=Path)
    p_render.add_argument("--lang", default="pl", choices=("pl", "en"))
    p_render.add_argument("--only", default="")
    p_compare = sub.add_parser("compare")
    p_compare.add_argument("before", type=Path)
    p_compare.add_argument("after", type=Path)
    p_compare.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    if args.cmd == "render":
        only = [s for s in args.only.split(",") if s] or None
        result = render(args.out, lang=args.lang, only=only)
        slugs = {k.split("/")[0] for k in result}
        print(f"rendered {len(slugs)} entries, {len(result)} frames: {_summary(result)}")
    else:
        result = compare(args.before, args.after, args.out)
        print(f"new issues in {len(result)} frames: {_summary(result)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
