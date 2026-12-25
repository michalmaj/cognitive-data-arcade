from __future__ import annotations

import datetime
import enum
from dataclasses import dataclass
from pathlib import Path

import pygame

from cognitive_data_arcade.engine import audio, colors
from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.engine.storage import write_trial
from cognitive_data_arcade.games.reaction_time.config import ReactionTimeConfig
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import draw_key_hints

# ── stimulus ──────────────────────────────────────────────────────────────────
# The experiment stimulus keeps its exact colours (exempt from the token rule).
_STIM_TARGET_OFF = (30, 30, 60)
_STIM_TARGET_ON = (243, 156, 18)
_STIM_BORDER_DIM = (42, 42, 80)
_STIM_BORDER_ON = (243, 156, 18)
_STIM_GLOW_OUTER = (80, 40, 0)
_STIM_GLOW_INNER = (160, 80, 0)

# ── layout ────────────────────────────────────────────────────────────────────
_W, _H = 1024, 768
_TARGET_CX, _TARGET_CY = _W // 2, _H // 2
_TARGET_R = 35
_DISTRACTOR_POSITIONS = [(280, 220), (744, 240), (480, 580)]
_PROGRESS_H = 4
_FOOTER_Y = _H - 28
_FIX_HALF = 10  # fixation cross arm, px from the centre
_FIX_W = 2


class _Phase(enum.Enum):
    INSTRUCTIONS = "instructions"
    COUNTDOWN = "countdown"
    ITI = "iti"
    STIMULUS = "stimulus"
    FEEDBACK = "feedback"
    BETWEEN_BLOCKS = "between_blocks"
    DONE = "done"


@dataclass(frozen=True)
class _TrialRecord:
    participant_id: str
    session_id: str
    trial_id: int
    task_name: str
    condition: str
    stimulus: str
    expected_response: str
    actual_response: str
    correct: bool
    reaction_time_ms: float
    timestamp: str
    distractor_count: int


def _compute_ap(config: ReactionTimeConfig, correct_trials: int, avg_rt: float) -> int:
    """Return Arcade Points earned from a session. Pure function — no side effects."""
    ap = correct_trials * config.ap_per_correct
    if 0 < avg_rt < config.fast_rt_threshold_ms:
        ap += config.ap_bonus_fast
    if (
        config.num_trials > 0
        and correct_trials / config.num_trials >= config.accuracy_bonus_threshold
    ):
        ap += config.ap_bonus_accurate
    return ap


class ReactionTimeGame(Scene):
    def __init__(
        self,
        config: ReactionTimeConfig,
        profile_manager: ProfileManager,
        strings: Strings,
        participant_id: str,
        session_id: str,
        csv_path: Path,
    ) -> None:
        self._config = config
        self._pm = profile_manager
        self._strings = strings
        self._participant_id = participant_id
        self._session_id = session_id
        self._csv_path = csv_path

        self._phase = _Phase.INSTRUCTIONS
        self._phase_timer = 0.0
        self._iti_duration = float(config.iti_min_ms)
        self._countdown_val = 3
        self._trial_index = 0
        self._last_rt: float | None = None
        self._early_press = False
        self._records: list[_TrialRecord] = []
        self._next_cache: Scene | None = None

        pygame.font.init()
        self._font_counter = get_font_px(14, "medium")
        self._font_body = get_font_px(20)
        self._font_warn = get_font_px(24, "semibold")
        self._font_rt = get_font_px(48, "semibold")
        self._font_count = get_font_px(64, "semibold")

    # ── Scene interface ───────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN or event.key != pygame.K_SPACE:
            return
        if self._phase == _Phase.INSTRUCTIONS:
            self._phase = _Phase.COUNTDOWN
            self._phase_timer = 0.0
            self._countdown_val = 3
        elif self._phase == _Phase.ITI:
            self._early_press = True
            self._phase_timer = 0.0
            self._iti_duration = self._rand_iti()
        elif self._phase == _Phase.STIMULUS:
            audio.play_sfx("select")
            self._complete_trial(rt=self._phase_timer, actual="space", correct=True)
        elif self._phase == _Phase.BETWEEN_BLOCKS:
            self._enter_iti()

    def update(self, dt_ms: float) -> None:
        if self._phase in (_Phase.INSTRUCTIONS, _Phase.DONE, _Phase.BETWEEN_BLOCKS):
            return
        self._phase_timer += dt_ms

        if self._phase == _Phase.COUNTDOWN:
            self._countdown_val = max(1, 3 - int(self._phase_timer / 1000.0))
            if self._phase_timer >= 3000.0:
                self._enter_iti()

        elif self._phase == _Phase.ITI:
            if self._phase_timer >= self._iti_duration:
                excess = self._phase_timer - self._iti_duration
                self._early_press = False
                self._phase = _Phase.STIMULUS
                self._phase_timer = excess

        elif self._phase == _Phase.STIMULUS:
            if self._phase_timer >= 10_000.0:
                self._complete_trial(rt=-1.0, actual="none", correct=False)

        elif self._phase == _Phase.FEEDBACK:
            if self._phase_timer >= self._config.feedback_duration_ms:
                self._after_feedback()

    def is_done(self) -> bool:
        return self._phase == _Phase.DONE

    def next_scene(self) -> Scene | None:
        if not self.is_done():
            return None
        if self._next_cache is None:
            self._next_cache = self._build_next_scene()
        return self._next_cache

    # ── internal helpers ──────────────────────────────────────────────────────

    def _rand_iti(self) -> float:
        import random

        return float(random.randint(self._config.iti_min_ms, self._config.iti_max_ms))

    def _enter_iti(self) -> None:
        self._phase = _Phase.ITI
        self._phase_timer = 0.0
        self._early_press = False
        self._iti_duration = self._rand_iti()

    def _complete_trial(self, rt: float, actual: str, correct: bool) -> None:
        record = _TrialRecord(
            participant_id=self._participant_id,
            session_id=self._session_id,
            trial_id=self._trial_index + 1,
            task_name="reaction_time",
            condition="simple",
            stimulus="circle",
            expected_response="space",
            actual_response=actual,
            correct=correct,
            reaction_time_ms=rt,
            timestamp=datetime.datetime.now(datetime.UTC).isoformat(),
            distractor_count=self._config.distractor_count,
        )
        self._records.append(record)
        write_trial(self._csv_path, record)
        self._last_rt = rt if correct else None
        self._trial_index += 1
        self._phase = _Phase.FEEDBACK
        self._phase_timer = 0.0

    def _after_feedback(self) -> None:
        if self._trial_index >= self._config.num_trials:
            self._phase = _Phase.DONE
        elif (
            self._trial_index % self._config.trials_per_block == 0
            and self._trial_index < self._config.num_trials
        ):
            self._phase = _Phase.BETWEEN_BLOCKS
            self._phase_timer = 0.0
        else:
            self._enter_iti()

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        valid_rts = [r.reaction_time_ms for r in self._records if r.reaction_time_ms > 0]
        correct_count = sum(1 for r in self._records if r.correct)
        avg_rt = sum(valid_rts) / len(valid_rts) if valid_rts else 0.0
        min_rt = min(valid_rts) if valid_rts else 0.0
        max_rt = max(valid_rts) if valid_rts else 0.0

        session = SessionResult(
            task_name="reaction_time",
            participant_id=self._participant_id,
            session_id=self._session_id,
            total_trials=self._config.num_trials,
            correct_trials=correct_count,
            avg_reaction_time_ms=avg_rt,
            min_reaction_time_ms=min_rt,
            max_reaction_time_ms=max_rt,
            arcade_points_earned=_compute_ap(self._config, correct_count, avg_rt),
            science_points_earned=0,
        )

        profile_before = self._pm.load()
        badge_engine = BadgeEngine()
        new_badge_ids = badge_engine.evaluate(session, profile_before)

        self._pm.add_ap(session.arcade_points_earned)
        for bid in new_badge_ids:
            self._pm.award_badge(bid)
        profile_after = self._pm.load()

        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badge_ids,
            profile_before=profile_before,
            profile_after=profile_after,
            strings=self._strings,
            profile_manager=self._pm,
            csv_path=self._csv_path,
        )

    # ── draw ─────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, h = surface.get_size()
        if self._phase == _Phase.INSTRUCTIONS:
            self._draw_instructions(surface, w, h)
        elif self._phase == _Phase.COUNTDOWN:
            self._draw_game_frame(surface, w, h)
            self._draw_countdown(surface, w, h)
        elif self._phase == _Phase.ITI:
            self._draw_game_frame(surface, w, h)
        elif self._phase == _Phase.STIMULUS:
            self._draw_game_frame(surface, w, h, stimulus_on=True)
        elif self._phase == _Phase.FEEDBACK:
            self._draw_game_frame(surface, w, h)
            self._draw_feedback(surface, w, h)
        elif self._phase == _Phase.BETWEEN_BLOCKS:
            self._draw_between_blocks(surface, w, h)

    def _blit_centred(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        text: str,
        color: tuple[int, int, int],
        cy: int,
    ) -> None:
        rendered = font.render(text, True, color)
        surface.blit(rendered, rendered.get_rect(center=(surface.get_width() // 2, cy)))

    def _draw_instructions(self, surface: pygame.Surface, w: int, h: int) -> None:
        lines = self._strings.rt_instructions.split("\n")
        step = self._font_body.get_linesize() + 12
        y = h // 2 - (len(lines) * step) // 2
        for i, line in enumerate(lines):
            if line:
                color = colors.TEXT if i == 0 else colors.TEXT_2
                self._blit_centred(surface, self._font_body, line, color, y + step // 2)
            y += step
        key = "Spacja" if self._strings.language == "pl" else "Space"
        caption = "zacznij" if self._strings.language == "pl" else "start"
        draw_key_hints(surface, (w // 2, _FOOTER_Y), [(key, caption)])

    def _draw_countdown(self, surface: pygame.Surface, w: int, h: int) -> None:
        self._blit_centred(surface, self._font_count, str(self._countdown_val), colors.TEXT, h // 2)

    def _draw_game_frame(
        self, surface: pygame.Surface, w: int, h: int, stimulus_on: bool = False
    ) -> None:
        # Progress bar
        done = self._trial_index
        total = self._config.num_trials
        pygame.draw.rect(surface, colors.SURFACE_2, (0, 0, w, _PROGRESS_H))
        if total > 0:
            fill = int(w * done / total)
            pygame.draw.rect(surface, colors.ACCENT, (0, 0, fill, _PROGRESS_H))

        # Trial counter
        counter = self._strings.rt_trial_fmt.format(n=self._trial_index + 1, total=total)
        label = self._font_counter.render(counter, True, colors.TEXT_2)
        surface.blit(label, (16, _PROGRESS_H + 10))

        # Distractor circles
        for dx, dy in _DISTRACTOR_POSITIONS:
            pygame.draw.circle(surface, _STIM_TARGET_OFF, (dx, dy), _TARGET_R)
            pygame.draw.circle(surface, _STIM_BORDER_DIM, (dx, dy), _TARGET_R, 1)

        # Target circle
        centre = (_TARGET_CX, _TARGET_CY)
        if stimulus_on:
            pygame.draw.circle(surface, _STIM_GLOW_OUTER, centre, _TARGET_R + 14)
            pygame.draw.circle(surface, _STIM_GLOW_INNER, centre, _TARGET_R + 7)
            pygame.draw.circle(surface, _STIM_TARGET_ON, centre, _TARGET_R)
            pygame.draw.circle(surface, _STIM_BORDER_ON, centre, _TARGET_R, 2)
        else:
            pygame.draw.circle(surface, _STIM_TARGET_OFF, centre, _TARGET_R)
            pygame.draw.circle(surface, _STIM_BORDER_DIM, centre, _TARGET_R, 1)
            # Fixation cross on top of the unlit target (hidden during the stimulus)
            cx, cy = centre
            pygame.draw.line(
                surface, colors.TEXT_3, (cx - _FIX_HALF, cy), (cx + _FIX_HALF, cy), _FIX_W
            )
            pygame.draw.line(
                surface, colors.TEXT_3, (cx, cy - _FIX_HALF), (cx, cy + _FIX_HALF), _FIX_W
            )

        # Early press warning
        if self._early_press:
            self._blit_centred(
                surface, self._font_warn, self._strings.rt_too_early, colors.ERROR, _TARGET_CY + 90
            )

        # Footer hint
        draw_key_hints(surface, (w // 2, _FOOTER_Y), [self._strings.rt_key_react])

    def _draw_feedback(self, surface: pygame.Surface, w: int, h: int) -> None:
        if self._last_rt is not None:
            text, font, color = f"{self._last_rt:.0f} ms", self._font_rt, colors.TEXT
        else:
            text, font, color = self._strings.rt_too_slow, self._font_warn, colors.ERROR
        self._blit_centred(surface, font, text, color, _TARGET_CY + 110)

    def _draw_between_blocks(self, surface: pygame.Surface, w: int, h: int) -> None:
        self._blit_centred(
            surface, self._font_body, self._strings.rt_between_blocks, colors.TEXT_2, h // 2
        )
