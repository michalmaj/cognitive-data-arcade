"""Cognitive Data Arcade package."""

import os
import sys
from pathlib import Path

from cognitive_data_arcade.engine import audio, crash_report
from cognitive_data_arcade.engine.app_paths import default_app_paths
from cognitive_data_arcade.engine.game_loop import GameLoop
from cognitive_data_arcade.engine.i18n import get_strings
from cognitive_data_arcade.profile.manager import ProfileManager


def _current_nickname(pm: ProfileManager | None) -> str | None:
    """The nickname saved right now (it may have changed during the session)."""
    if pm is None:
        return None
    try:
        return pm.load().alias
    except Exception:
        return None


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    if "--self-check" in args:
        # Before any profile dir, audio or window: the check must leave no trace.
        from cognitive_data_arcade.engine.self_check import run_self_check

        raise SystemExit(run_self_check())

    report_dir: Path | None = None
    pm: ProfileManager | None = None
    try:
        paths = default_app_paths()
        report_dir = paths.profile_dir
        paths.profile_dir.mkdir(parents=True, exist_ok=True)
        paths.generated_data_dir.mkdir(parents=True, exist_ok=True)
        paths.export_dir.mkdir(parents=True, exist_ok=True)
        # Matplotlib's font cache goes into the app folder, so removing that one
        # folder removes everything the app wrote. A value the user set wins.
        os.environ.setdefault("MPLCONFIGDIR", str(paths.profile_dir / "matplotlib"))
        pm = ProfileManager(paths.profile_dir / "profile.json", app_paths=paths)
        profile = pm.load()
        audio.init(profile)

        if not profile.onboarding_done:
            from cognitive_data_arcade.ui.onboarding_scene import OnboardingScene

            first_scene = OnboardingScene(pm)
        else:
            strings = get_strings(profile.language)
            from cognitive_data_arcade.ui.intro_scene import TitleScene

            first_scene = TitleScene(pm, strings)

        GameLoop(first_scene, pm=pm).run(profile.fullscreen)
    except Exception as exc:
        # No console on the macOS app or the Windows exe: leave a local report,
        # then let the error end the app as before.
        crash_report.write_report(exc, report_dir, nickname=_current_nickname(pm))
        raise
