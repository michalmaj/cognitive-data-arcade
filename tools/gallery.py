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
        ("reader-03-tasks", lambda pm, s: _reader_at(3, s, None, section="tasks"), (None,)),
        ("reader-31-long", lambda pm, s: _reader_at(31, s, 1), (None,)),
        ("reader-04-toc", lambda pm, s: _reader_at(4, s, 0), (None, pygame.K_t)),
        ("profile", lambda pm, s: ProfileScene(pm, s, LessonMenuScene(pm, s)), (None,)),
        ("fh-phase-b", lambda pm, s: PhaseBScene(fh_config.EASY, session_seed=1), _GENERIC_STEPS),
        *_shared_entries(),
        *_batch1_entries(),
        *_batch2_entries(),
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
    from cognitive_data_arcade.games.human_vs_model.phase_intro import PhaseIntroScene
    from cognitive_data_arcade.games.human_vs_model.phase_result import PhaseResultScene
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
        ("hvm-intro", lambda pm, s: PhaseIntroScene(), (None, pygame.K_SPACE, pygame.K_SPACE)),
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
        ("hvm-result", lambda pm, s: PhaseResultScene(120, 3, pm, s), one),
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
