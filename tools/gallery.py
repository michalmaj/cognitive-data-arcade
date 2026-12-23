"""Dev-only screenshot gallery: render reachable screens headless and flag text issues.

Every screen that can be reached cheaply (menu, reader, how-to-play, profile and the
first screens of each lesson's game) is drawn onto a tracing canvas. Each text blit is
recorded, and the detector flags text that is clipped by the canvas edge, overlaps
other text, has too little contrast against what it was drawn on, or uses a glyph the
bundled font lacks.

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
        x, y, w, h = b.rect
        if x < 0 or y < 0 or x + w > width or y + h > height:
            issues.append(Issue("clipped", b.text, f"rect={b.rect}"))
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


class TracingCanvas(pygame.Surface):
    """Canvas that records a TextBlit for every traced text surface blitted onto it."""

    def __init__(self, size: tuple[int, int]) -> None:
        super().__init__(size)
        self.blits: list[TextBlit] = []

    def blit(self, source, dest, area=None, special_flags=0):  # type: ignore[no-untyped-def, override]
        info = _TRACE.get(id(source))
        if info is not None:
            text, color, bg_param, px, _surf = info
            x, y = (dest[0], dest[1]) if not isinstance(dest, pygame.Rect) else dest.topleft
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
        return super().blit(source, dest, area, special_flags)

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
    """Install tracing font and silent audio; restore both afterwards."""
    from cognitive_data_arcade.engine import audio, fonts

    saved_audio = {n: getattr(audio, n) for n in ("play_sfx", "play_music", "stop_music")}
    saved_font = pygame.font.Font
    saved_rect = pygame.draw.rect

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
        fonts.reset()
        yield
    finally:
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
    ]
    for lesson in LESSONS:

        def _make(pm: object, s: object, num: int = lesson.num) -> object:
            return game_factory_for_with_back(num, pm, s, back_scene=LessonMenuScene(pm, s))  # type: ignore[arg-type]

        entries.append((f"lesson-{lesson.display_num:02d}", _make, _GENERIC_STEPS))
    return entries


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
