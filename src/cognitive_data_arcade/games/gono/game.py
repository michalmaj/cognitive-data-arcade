from __future__ import annotations

import enum
import math
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

from cognitive_data_arcade.engine import audio, colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.engine.storage import write_trial
from cognitive_data_arcade.games.gono.config import GoNoGoConfig
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import draw_key_hints, draw_mark, draw_trial_progress

_W, _H = 1024, 768
_FOOTER_Y = _H - 28
_MARK = 32

# The circles and the fixation cross are the experiment's stimulus: their colour stays.
_STIM_GO = (39, 174, 96)
_STIM_NOGO = (231, 76, 60)
_STIM_FIXATION = (240, 240, 240)


class _Phase(enum.Enum):
    ITI = "iti"
    FIXATION = "fixation"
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
    trial_type: str  # "go" / "nogo"
    response: str  # "hit" / "miss" / "false_alarm" / "correct_rejection"
    correct: bool
    reaction_time_ms: float  # 0.0 if no response
    timestamp: str  # ISO 8601


def _generate_trials(config: GoNoGoConfig) -> list[dict[str, str]]:
    num_blocks = config.num_trials // config.trials_per_block
    go_per_block = round(config.go_ratio * config.trials_per_block)
    nogo_per_block = config.trials_per_block - go_per_block
    trials: list[dict[str, str]] = []
    for _ in range(num_blocks):
        block: list[dict[str, str]] = [{"trial_type": "go"}] * go_per_block + [
            {"trial_type": "nogo"}
        ] * nogo_per_block
        random.shuffle(block)
        trials.extend(block)
    return trials


def _probit(p: float) -> float:
    """Rational approximation of the inverse normal CDF (Abramowitz & Stegun)."""
    c = (2.515517, 0.802853, 0.010328)
    d = (1.432788, 0.189269, 0.001308)
    t = math.sqrt(-2.0 * math.log(p if p <= 0.5 else 1.0 - p))
    num = c[0] + c[1] * t + c[2] * t * t
    den = 1.0 + d[0] * t + d[1] * t * t + d[2] * t * t * t
    z = t - num / den
    return -z if p <= 0.5 else z


class GoNoGoGame(Scene):
    _CIRCLE_RADIUS = 120

    def __init__(
        self,
        config: GoNoGoConfig,
        profile_manager: ProfileManager,
        strings: Strings,
        participant_id: str,
        session_id: str,
        csv_path: Path,
    ) -> None:
        self._config = config
        self._pm = profile_manager
        self._strings = strings
        self._pid = participant_id
        self._sid = session_id
        self._csv_path = csv_path
        self._trials = _generate_trials(config)
        self._trial_idx = 0
        self._phase = _Phase.ITI
        self._phase_timer = 0.0
        self._records: list[_TrialRecord] = []
        self._next: Scene | None = None
        self._iti_duration = float(random.randint(config.iti_min_ms, config.iti_max_ms))
        self._profile_before = profile_manager.load()
        self._mark_rect = pygame.Rect(0, 0, 0, 0)
        pygame.font.init()
        self._font_fix = get_font_px(60, "semibold")  # the stimulus cross, size unchanged
        self._font_rt = get_font_px(48, "semibold")
        self._font_warn = get_font_px(24, "semibold")
        self._font_title = get_font_px(24, "semibold")
        self._font_body = get_font_px(16)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self._phase == _Phase.BETWEEN_BLOCKS and event.key == pygame.K_SPACE:
            self._phase = _Phase.ITI
            self._phase_timer = 0.0
            self._iti_duration = float(
                random.randint(self._config.iti_min_ms, self._config.iti_max_ms)
            )
            return
        if self._phase == _Phase.STIMULUS and event.key == pygame.K_SPACE:
            trial = self._trials[self._trial_idx]
            rt_ms = self._phase_timer
            if trial["trial_type"] == "go":
                self._complete_trial("hit", True, rt_ms)
            else:
                self._complete_trial("false_alarm", False, rt_ms)

    def update(self, dt_ms: float) -> None:
        if self._phase in (_Phase.BETWEEN_BLOCKS, _Phase.DONE):
            return
        self._phase_timer += dt_ms
        if self._phase == _Phase.ITI:
            if self._phase_timer >= self._iti_duration:
                self._phase = _Phase.FIXATION
                self._phase_timer = 0.0
        elif self._phase == _Phase.FIXATION:
            if self._phase_timer >= self._config.fixation_duration_ms:
                self._phase = _Phase.STIMULUS
                self._phase_timer = 0.0
        elif self._phase == _Phase.STIMULUS:
            if self._phase_timer >= self._config.stimulus_duration_ms:
                trial = self._trials[self._trial_idx]
                if trial["trial_type"] == "go":
                    self._complete_trial("miss", False, 0.0)
                else:
                    self._complete_trial("correct_rejection", True, 0.0)
        elif self._phase == _Phase.FEEDBACK:
            if self._phase_timer >= self._config.feedback_duration_ms:
                self._trial_idx += 1
                if self._trial_idx >= len(self._trials):
                    self._phase = _Phase.DONE
                    self._next = self._build_next_scene()
                elif self._trial_idx % self._config.trials_per_block == 0:
                    self._phase = _Phase.BETWEEN_BLOCKS
                    self._phase_timer = 0.0
                else:
                    self._phase = _Phase.ITI
                    self._phase_timer = 0.0
                    self._iti_duration = float(
                        random.randint(self._config.iti_min_ms, self._config.iti_max_ms)
                    )

    def _complete_trial(self, response: str, correct: bool, rt_ms: float) -> None:
        import datetime

        t = self._trials[self._trial_idx]
        record = _TrialRecord(
            participant_id=self._pid,
            session_id=self._sid,
            trial_id=self._trial_idx + 1,
            task_name="gono",
            trial_type=t["trial_type"],
            response=response,
            correct=correct,
            reaction_time_ms=rt_ms,
            timestamp=datetime.datetime.now(datetime.UTC).isoformat(),
        )
        self._records.append(record)
        write_trial(self._csv_path, record)
        audio.play_sfx("correct" if correct else "wrong")
        self._phase = _Phase.FEEDBACK
        self._phase_timer = 0.0

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        hits = [r for r in self._records if r.response == "hit"]
        ap_earned = len(hits) * self._config.ap_per_hit

        go_trials = [r for r in self._records if r.trial_type == "go"]
        nogo_trials = [r for r in self._records if r.trial_type == "nogo"]
        hit_rate = len(hits) / len(go_trials) if go_trials else 0.0
        fa_count = sum(1 for r in self._records if r.response == "false_alarm")
        fa_rate = fa_count / len(nogo_trials) if nogo_trials else 0.0
        hit_rate_c = max(0.01, min(0.99, hit_rate))
        fa_rate_c = max(0.01, min(0.99, fa_rate))
        d_prime = _probit(hit_rate_c) - _probit(fa_rate_c)
        sp_earned = self._config.sp_dprime_bonus if d_prime >= self._config.dprime_threshold else 0

        correct_count = sum(1 for r in self._records if r.correct)
        hit_rts = [r.reaction_time_ms for r in hits if r.reaction_time_ms > 0.0]
        avg_rt = sum(hit_rts) / len(hit_rts) if hit_rts else 0.0
        min_rt = min(hit_rts) if hit_rts else 0.0
        max_rt = max(hit_rts) if hit_rts else 0.0

        badge_engine = BadgeEngine()
        session = SessionResult(
            task_name="gono",
            participant_id=self._pid,
            session_id=self._sid,
            total_trials=len(self._records),
            correct_trials=correct_count,
            avg_reaction_time_ms=avg_rt,
            min_reaction_time_ms=min_rt,
            max_reaction_time_ms=max_rt,
            arcade_points_earned=ap_earned,
            science_points_earned=sp_earned,
        )
        new_badges = badge_engine.evaluate(session, self._profile_before)
        self._pm.add_ap(ap_earned)
        if sp_earned:
            self._pm.add_sp(sp_earned)
        for bid in new_badges:
            self._pm.award_badge(bid)
        profile_after = self._pm.load()

        def _analysis_factory(csv_path: Path, strings: Strings, back_scene: Scene) -> Scene:
            from cognitive_data_arcade.ui.gono_analysis_scene import GoNoGoAnalysisScene

            return GoNoGoAnalysisScene(csv_path, strings, back_scene)

        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badges,
            profile_before=self._profile_before,
            profile_after=profile_after,
            strings=self._strings,
            profile_manager=self._pm,
            csv_path=self._csv_path,
            analysis_factory=_analysis_factory,
        )

    def _blit_centred(
        self, surface: pygame.Surface, font: pygame.font.Font, text: str, color: colors.RGB, cy: int
    ) -> None:
        rendered = font.render(text, True, color)
        surface.blit(rendered, rendered.get_rect(center=(surface.get_width() // 2, cy)))

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, h = surface.get_width(), surface.get_height()
        cx, cy = w // 2, h // 2

        if self._phase == _Phase.BETWEEN_BLOCKS:
            self._draw_break(surface)
            return
        if self._phase == _Phase.DONE:
            return

        total = len(self._trials)
        label = self._strings.rt_trial_fmt.format(n=min(self._trial_idx + 1, total), total=total)
        draw_trial_progress(surface, self._trial_idx, total, label)

        if self._phase == _Phase.FIXATION:
            fix = self._font_fix.render("+", True, _STIM_FIXATION)
            surface.blit(fix, (cx - fix.get_width() // 2, cy - fix.get_height() // 2))
        elif self._phase == _Phase.STIMULUS:
            trial = self._trials[self._trial_idx]
            color = _STIM_GO if trial["trial_type"] == "go" else _STIM_NOGO
            pygame.draw.circle(surface, color, (cx, cy), self._CIRCLE_RADIUS)
        elif self._phase == _Phase.FEEDBACK and self._records:
            self._draw_feedback(surface)

        draw_key_hints(surface, (cx, _FOOTER_Y), self._strings.gono_hint_keys)

    def _draw_feedback(self, surface: pygame.Surface) -> None:
        """A drawn check or cross, with the RT after a key press and "Za wolno" after a miss."""
        last = self._records[-1]
        text: pygame.Surface | None = None
        if last.response == "miss":
            text = self._font_warn.render(self._strings.rt_too_slow, True, colors.ERROR)
        elif last.reaction_time_ms > 0.0:
            text = self._font_rt.render(f"{last.reaction_time_ms:.0f} ms", True, colors.TEXT)
        group_w = _MARK + (16 + text.get_width() if text is not None else 0)
        left = surface.get_width() // 2 - group_w // 2
        cy = surface.get_height() // 2
        self._mark_rect = pygame.Rect(left, cy - _MARK // 2, _MARK, _MARK)
        draw_mark(surface, self._mark_rect, last.correct)
        if text is not None:
            surface.blit(text, (left + _MARK + 16, cy - text.get_height() // 2))

    def _draw_break(self, surface: pygame.Surface) -> None:
        s = self._strings
        cy = surface.get_height() // 2
        self._blit_centred(surface, self._font_title, s.block_break_title, colors.TEXT, cy - 20)
        progress = s.block_progress_fmt.format(done=self._trial_idx, total=len(self._trials))
        self._blit_centred(surface, self._font_body, progress, colors.TEXT_2, cy + 16)
        draw_key_hints(surface, (surface.get_width() // 2, _FOOTER_Y), s.block_break_hints)

    def is_done(self) -> bool:
        return self._phase == _Phase.DONE

    def next_scene(self) -> Scene | None:
        if not self.is_done():
            return None
        return self._next
