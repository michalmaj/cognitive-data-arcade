from __future__ import annotations

import datetime
import enum
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

from cognitive_data_arcade.engine import audio, colors
from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.engine.storage import write_trial
from cognitive_data_arcade.games.stroop.config import COLORS, StroopConfig
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    draw_eyebrow,
    draw_key_hints,
    draw_keycap,
    draw_mark,
    draw_trial_progress,
    eyebrow_size,
    keycap_size,
)

_W, _H = 1024, 768
_BAND_H = 64  # the colour-key band at the bottom: a keycap and the colour word
_FOOTER_Y = _H - 28
_MARK = 32
_KEY_GAP = 10

_COLOR_TO_RESPONSE: dict[str, str] = {
    "red": "r",
    "green": "g",
    "blue": "b",
    "yellow": "y",
}


class _Phase(enum.Enum):
    INSTRUCTIONS = "instructions"
    COUNTDOWN = "countdown"
    ITI = "iti"
    STIMULUS = "stimulus"
    FEEDBACK = "feedback"
    BETWEEN_BLOCKS = "between_blocks"
    DONE = "done"


@dataclass
class _Stimulus:
    word: str
    ink_name: str
    ink_rgb: tuple[int, int, int]
    expected_key: int
    condition: str
    word_color: str


@dataclass(frozen=True)
class _TrialRecord:
    participant_id: str
    session_id: str
    trial_id: int
    task_name: str
    condition: str
    stimulus: str
    ink_color: str
    word_color: str
    expected_response: str
    actual_response: str
    correct: bool
    reaction_time_ms: float
    timestamp: str


class StroopGame(Scene):
    def __init__(
        self,
        config: StroopConfig,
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
        self._key_to_color: dict[int, str] = {
            kc: name for _, name, _, kc in COLORS[: self._config.num_colors]
        }

        # The level comes from the level picker; the game starts at its instructions.
        self._phase = _Phase.INSTRUCTIONS
        self._phase_timer = 0.0
        self._iti_duration = float(config.iti_min_ms)
        self._countdown_val = 3
        self._trial_index = 0
        self._last_rt: float | None = None
        self._last_correct: bool | None = None
        self._stimulus_queue: list[_Stimulus] = []
        self._current_stimulus: _Stimulus | None = None
        self._records: list[_TrialRecord] = []
        self._next_cache: Scene | None = None
        self._color_rects: dict[str, pygame.Rect] = {}
        self._mark_rect = pygame.Rect(0, 0, 0, 0)

        pygame.font.init()
        self._font_word = get_font_px(67, "semibold")  # the stimulus word, size unchanged
        self._font_fix = get_font_px(28, "semibold")
        self._font_body = get_font_px(20)
        self._font_hint = get_font_px(16)
        # 24 px: the blue ink on the band is 4.08:1, which passes only as large text.
        self._font_key_word = get_font_px(24, "semibold")
        self._font_rt = get_font_px(48, "semibold")
        self._font_warn = get_font_px(24, "semibold")
        self._font_count = get_font_px(64, "semibold")

    # ── Scene interface ───────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            from cognitive_data_arcade.engine.mouse import hit

            if self._phase == _Phase.INSTRUCTIONS:
                self._start_countdown()
            elif self._phase == _Phase.BETWEEN_BLOCKS:
                self._enter_iti()
            elif self._phase == _Phase.STIMULUS:
                color_name_map = {"r": "red", "g": "green", "b": "blue", "y": "yellow"}
                for key, rect in self._color_rects.items():
                    if hit(rect, event.pos):
                        color = color_name_map[key]
                        correct = color == self._current_stimulus.ink_name
                        self._complete_trial(
                            rt=self._phase_timer,
                            actual=key,
                            correct=correct,
                        )
                        break
            return
        if event.type != pygame.KEYDOWN:
            return
        if self._phase == _Phase.INSTRUCTIONS:
            if event.key == pygame.K_SPACE:
                self._start_countdown()
        elif self._phase == _Phase.STIMULUS:
            if event.key in self._key_to_color:
                color = self._key_to_color[event.key]
                correct = color == self._current_stimulus.ink_name
                self._complete_trial(
                    rt=self._phase_timer,
                    actual=_COLOR_TO_RESPONSE[color],
                    correct=correct,
                )
        elif self._phase == _Phase.BETWEEN_BLOCKS and event.key == pygame.K_SPACE:
            self._enter_iti()

    def _start_countdown(self) -> None:
        self._phase = _Phase.COUNTDOWN
        self._phase_timer = 0.0
        self._countdown_val = 3

    def update(self, dt_ms: float) -> None:
        if self._phase in (
            _Phase.INSTRUCTIONS,
            _Phase.DONE,
            _Phase.BETWEEN_BLOCKS,
        ):
            return
        self._phase_timer += dt_ms

        if self._phase == _Phase.COUNTDOWN:
            self._countdown_val = max(1, 3 - int(self._phase_timer / 1000.0))
            if self._phase_timer >= 3000.0:
                self._enter_iti()
        elif self._phase == _Phase.ITI:
            if self._phase_timer >= self._iti_duration:
                excess = self._phase_timer - self._iti_duration
                self._enter_stimulus(excess)
        elif self._phase == _Phase.STIMULUS:
            if self._phase_timer >= self._config.timeout_ms:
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
        return float(random.randint(self._config.iti_min_ms, self._config.iti_max_ms))

    def _enter_iti(self) -> None:
        self._phase = _Phase.ITI
        self._phase_timer = 0.0
        self._iti_duration = self._rand_iti()

    def _enter_stimulus(self, excess: float = 0.0) -> None:
        self._current_stimulus = self._next_stimulus()
        self._phase = _Phase.STIMULUS
        self._phase_timer = excess

    def _next_stimulus(self) -> _Stimulus:
        if not self._stimulus_queue:
            self._stimulus_queue = self._build_block()
        return self._stimulus_queue.pop(0)

    def _build_block(self) -> list[_Stimulus]:
        active = COLORS[: self._config.num_colors]
        stimuli: list[_Stimulus] = []
        for word, name, rgb, key in active:
            stimuli.append(_Stimulus(word, name, rgb, key, "congruent", name))
            stimuli.append(_Stimulus("XXXXX", name, rgb, key, "neutral", "none"))
        for word, name, _rgb, _key in active:
            wrong = [(n, r, k) for (w, n, r, k) in active if n != name]
            ink_name, ink_rgb, ink_key = random.choice(wrong)
            stimuli.append(_Stimulus(word, ink_name, ink_rgb, ink_key, "incongruent", name))
        random.shuffle(stimuli)
        return stimuli

    def _complete_trial(self, rt: float, actual: str, correct: bool) -> None:
        stim = self._current_stimulus
        record = _TrialRecord(
            participant_id=self._participant_id,
            session_id=self._session_id,
            trial_id=self._trial_index + 1,
            task_name="stroop",
            condition=stim.condition,
            stimulus=stim.word,
            ink_color=stim.ink_name,
            word_color=stim.word_color,
            expected_response=_COLOR_TO_RESPONSE[stim.ink_name],
            actual_response=actual,
            correct=correct,
            reaction_time_ms=rt,
            timestamp=datetime.datetime.now(datetime.UTC).isoformat(),
        )
        self._records.append(record)
        write_trial(self._csv_path, record)
        self._last_rt = rt if rt > 0 else None
        self._last_correct = correct
        audio.play_sfx("correct" if correct else "wrong")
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
            task_name="stroop",
            participant_id=self._participant_id,
            session_id=self._session_id,
            total_trials=self._config.num_trials,
            correct_trials=correct_count,
            avg_reaction_time_ms=avg_rt,
            min_reaction_time_ms=min_rt,
            max_reaction_time_ms=max_rt,
            arcade_points_earned=correct_count * self._config.ap_per_correct,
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
            # csv_path intentionally omitted: Stroop analysis accessed via Z picker
        )

    # ── draw ─────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, h = surface.get_size()
        if self._phase == _Phase.INSTRUCTIONS:
            self._draw_instructions(surface, w, h)
        elif self._phase == _Phase.COUNTDOWN:
            self._draw_game_frame(surface, w, h, show_fixation=False)
            self._draw_countdown(surface, w, h)
        elif self._phase in (_Phase.ITI, _Phase.STIMULUS):
            self._draw_game_frame(surface, w, h, show_stimulus=(self._phase == _Phase.STIMULUS))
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
        color: colors.RGB,
        cy: int,
    ) -> pygame.Rect:
        rendered = font.render(text, True, color)
        return surface.blit(rendered, rendered.get_rect(center=(surface.get_width() // 2, cy)))

    def _draw_instructions(self, surface: pygame.Surface, w: int, h: int) -> None:
        lines = self._strings.stroop_instructions.split("\n")
        step = self._font_body.get_linesize() + 12
        y = h // 2 - (len(lines) * step) // 2
        title = self._strings.stroop_title
        draw_eyebrow(surface, (w // 2 - eyebrow_size(title)[0] // 2, y - 40), title)
        for i, line in enumerate(lines):
            if line:
                color = colors.TEXT if i == 0 else colors.TEXT_2
                self._blit_centred(surface, self._font_body, line, color, y + step // 2)
            y += step
        hints = [self._strings.start_key_hint, ((), self._strings.or_click)]
        draw_key_hints(surface, (w // 2, _FOOTER_Y), hints)

    def _draw_countdown(self, surface: pygame.Surface, w: int, h: int) -> None:
        self._blit_centred(surface, self._font_count, str(self._countdown_val), colors.TEXT, h // 2)

    def _draw_game_frame(
        self,
        surface: pygame.Surface,
        w: int,
        h: int,
        show_stimulus: bool = False,
        show_fixation: bool = True,
    ) -> None:
        total = self._config.num_trials
        label = self._strings.rt_trial_fmt.format(n=min(self._trial_index + 1, total), total=total)
        draw_trial_progress(surface, self._trial_index, total, label)

        if show_stimulus and self._current_stimulus is not None:
            stim = self._current_stimulus
            word_surf = self._font_word.render(stim.word, True, stim.ink_rgb)
            surface.blit(word_surf, (w // 2 - word_surf.get_width() // 2, h // 2 - 60))
            self._blit_centred(
                surface, self._font_hint, self._strings.stroop_hint_ink, colors.TEXT_3, h // 2 + 72
            )
        elif show_fixation:
            self._blit_centred(surface, self._font_fix, "+", colors.TEXT_3, h // 2)

        self._draw_key_band(surface, w, h)

    def _draw_key_band(self, surface: pygame.Surface, w: int, h: int) -> None:
        """The colour keys: a band of columns, each a keycap and the word in its ink."""
        band = pygame.Rect(0, h - _BAND_H, w, _BAND_H)
        pygame.draw.rect(surface, colors.SURFACE, band)
        pygame.draw.line(surface, colors.LINE, band.topleft, band.topright)
        active = COLORS[: self._config.num_colors]
        col_w = w // len(active)
        self._color_rects = {}
        for i, (word, name, rgb, key_const) in enumerate(active):
            x = i * col_w
            column = pygame.Rect(x, band.y, (w - x) if i == len(active) - 1 else col_w, band.h)
            self._color_rects[_COLOR_TO_RESPONSE[name]] = column
            if i > 0:
                pygame.draw.line(surface, colors.LINE, (x, band.y + 12), (x, band.bottom - 12))
            letter = chr(key_const).upper()
            word_surf = self._font_key_word.render(word, True, rgb)
            cap_w = keycap_size(letter)[0]
            group_w = cap_w + _KEY_GAP + word_surf.get_width()
            left = column.centerx - group_w // 2
            draw_keycap(surface, (left, column.centery - KEYCAP_H // 2), letter)
            surface.blit(
                word_surf,
                (left + cap_w + _KEY_GAP, column.centery - word_surf.get_height() // 2),
            )

    def _draw_feedback(self, surface: pygame.Surface, w: int, h: int) -> None:
        """A drawn check or cross beside the reaction time ("Za wolno" after a timeout)."""
        if self._last_rt is not None:
            text = self._font_rt.render(f"{self._last_rt:.0f} ms", True, colors.TEXT)
        else:
            text = self._font_warn.render(self._strings.stroop_too_slow, True, colors.ERROR)
        cy = h // 2 + 100
        group_w = _MARK + 16 + text.get_width()
        left = w // 2 - group_w // 2
        self._mark_rect = pygame.Rect(left, cy - _MARK // 2, _MARK, _MARK)
        draw_mark(surface, self._mark_rect, bool(self._last_correct))
        surface.blit(text, (left + _MARK + 16, cy - text.get_height() // 2))

    def _draw_between_blocks(self, surface: pygame.Surface, w: int, h: int) -> None:
        self._blit_centred(
            surface, self._font_body, self._strings.rt_between_blocks, colors.TEXT_2, h // 2
        )
        hints = [*self._strings.block_break_hints, ((), self._strings.or_click)]
        draw_key_hints(surface, (w // 2, _FOOTER_Y), hints)
