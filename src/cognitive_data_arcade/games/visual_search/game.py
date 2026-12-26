from __future__ import annotations

import datetime
import enum
import math
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

from cognitive_data_arcade.engine import audio, colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import PL, Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.engine.storage import write_trial
from cognitive_data_arcade.games.visual_search.config import (
    FEEDBACK_MS,
    FIXATION_MS,
    ITI_MS,
    TIMEOUT_MS,
    VSConfig,
)
from cognitive_data_arcade.games.visual_search.stimuli import (
    Item,
    draw_item,
    generate_items,
)
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.analysis_layout import fmt_ms, fmt_pct
from cognitive_data_arcade.ui.widgets import (
    draw_eyebrow,
    draw_key_hints,
    draw_mark,
    draw_trial_progress,
)

_W, _H = 1024, 768
_FOOTER_Y = _H - 28
_MARK = 32
_STIM_FIXATION = (240, 240, 240)

# The game is Polish-only (as before the restyle), so its copy lives here.
_SEARCH_HINTS = (("F", "brak celu"), ("J", "cel jest"))
_BREAK_HINTS = (("Enter", "dalej"),)
_SUMMARY_HINTS = (("Enter", "dalej"), ("Esc", "wyjdź"))
_CONDITIONS = (("feature", "Cecha (proste)"), ("conjunction", "Koniunkcja (złożone)"))
_TABLE_X, _TABLE_W = 232, 560  # the results table, centred
_COL_RT, _COL_ACC = 300, 440  # column offsets inside the table
_ROW_H, _ROW_GAP = 56, 8


class _Phase(enum.Enum):
    FIXATION = "fixation"
    SEARCH = "search"
    FEEDBACK = "feedback"
    ITI = "iti"
    BLOCK_BREAK = "block_break"
    SUMMARY = "summary"
    DONE = "done"


@dataclass(frozen=True)
class _TrialRecord:
    participant_id: str
    session_id: str
    trial_id: int
    mode: str
    condition: str
    set_size: int
    target_present: bool
    response: str  # "present" | "absent" | "timeout"
    correct: bool
    rt_ms: float  # float("nan") on timeout
    timestamp: str


def _generate_block(trials_per_block: int, condition: str) -> list[dict]:
    half = trials_per_block // 2
    trials: list[dict] = [{"condition": condition, "target_present": True}] * half + [
        {"condition": condition, "target_present": False}
    ] * half
    random.shuffle(trials)
    return trials


class VisualSearchGame(Scene):
    def __init__(
        self,
        config: VSConfig,
        pm: ProfileManager,
        strings: Strings,
        participant_id: str,
        session_id: str,
        csv_path: Path,
    ) -> None:
        self._config = config
        self._pm = pm
        self._strings = strings
        self._pid = participant_id
        self._sid = session_id
        self._csv_path = csv_path

        self._rng = random.Random()
        feature_block = _generate_block(config.trials_per_block, "feature")
        conjunction_block = _generate_block(config.trials_per_block, "conjunction")
        self._trials: list[dict] = feature_block + conjunction_block
        self._trial_idx: int = 0
        self._records: list[_TrialRecord] = []

        self._phase = _Phase.FIXATION
        self._phase_timer: float = 0.0
        self._rt_start: int = 0
        self._current_items: list[Item] = []
        self._last_correct: bool = False
        self._last_rt: float = 0.0
        self._next_scene_cache: Scene | None = None

        self._mark_rect = pygame.Rect(0, 0, 0, 0)

        self._font_fix = get_font_px(45, "semibold")  # stimulus sizes unchanged
        self._font_stim = get_font_px(29, "semibold")
        self._font_rt = get_font_px(48, "semibold")
        self._font_title = get_font_px(24, "semibold")
        self._font_body = get_font_px(16)
        self._font_value = get_font_px(20, "semibold")

        self._load_trial()

    def _load_trial(self) -> None:
        if self._trial_idx >= len(self._trials):
            return
        t = self._trials[self._trial_idx]
        self._current_items = generate_items(
            self._config.mode,
            t["condition"],
            t["target_present"],
            self._config.set_size,
            self._rng,
        )

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if self._phase == _Phase.SEARCH:
            if event.key == pygame.K_f:
                self._respond("absent")
            elif event.key == pygame.K_j:
                self._respond("present")
        elif self._phase == _Phase.BLOCK_BREAK:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._load_trial()
                self._phase = _Phase.ITI
                self._phase_timer = 0.0
        elif self._phase == _Phase.SUMMARY:
            if event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                self._phase = _Phase.DONE

    def update(self, dt_ms: float) -> None:
        if self._phase in (_Phase.BLOCK_BREAK, _Phase.SUMMARY, _Phase.DONE):
            return
        self._phase_timer += dt_ms
        if self._phase == _Phase.FIXATION and self._phase_timer >= FIXATION_MS:
            self._phase = _Phase.SEARCH
            self._phase_timer = 0.0
            self._rt_start = pygame.time.get_ticks()
        elif self._phase == _Phase.SEARCH and self._phase_timer >= TIMEOUT_MS:
            self._respond("timeout")
        elif self._phase == _Phase.FEEDBACK and self._phase_timer >= FEEDBACK_MS:
            self._after_feedback()
        elif self._phase == _Phase.ITI and self._phase_timer >= ITI_MS:
            self._phase = _Phase.FIXATION
            self._phase_timer = 0.0

    def _respond(self, response: str) -> None:
        t = self._trials[self._trial_idx]
        if response == "timeout":
            rt_ms = float("nan")
            correct = False
        else:
            rt_ms = float(pygame.time.get_ticks() - self._rt_start)
            expected = "present" if t["target_present"] else "absent"
            correct = response == expected

        record = _TrialRecord(
            participant_id=self._pid,
            session_id=self._sid,
            trial_id=self._trial_idx + 1,
            mode=self._config.mode,
            condition=t["condition"],
            set_size=self._config.set_size,
            target_present=t["target_present"],
            response=response,
            correct=correct,
            rt_ms=rt_ms,
            timestamp=datetime.datetime.now(datetime.UTC).isoformat(),
        )
        self._records.append(record)
        write_trial(self._csv_path, record)
        self._last_correct = correct
        self._last_rt = rt_ms
        audio.play_sfx("correct" if correct else "wrong")
        self._trial_idx += 1
        self._phase = _Phase.FEEDBACK
        self._phase_timer = 0.0

    def _after_feedback(self) -> None:
        n = self._config.trials_per_block
        if self._trial_idx >= len(self._trials):
            self._phase = _Phase.SUMMARY
        elif self._trial_idx == n:
            self._phase = _Phase.BLOCK_BREAK
            self._phase_timer = 0.0
        else:
            self._phase = _Phase.ITI
            self._phase_timer = 0.0
            self._load_trial()

    def is_done(self) -> bool:
        return self._phase == _Phase.DONE

    def next_scene(self) -> Scene | None:
        if not self.is_done():
            return None
        if self._next_scene_cache is None:
            self._next_scene_cache = self._build_next_scene()
        return self._next_scene_cache

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        valid_rts = [r.rt_ms for r in self._records if r.correct and not math.isnan(r.rt_ms)]
        total = len(self._records)
        correct = sum(1 for r in self._records if r.correct)
        avg_rt = sum(valid_rts) / len(valid_rts) if valid_rts else 0.0
        min_rt = min(valid_rts) if valid_rts else 0.0
        max_rt = max(valid_rts) if valid_rts else 0.0

        feat_rec = [r for r in self._records if r.condition == "feature"]
        conj_rec = [r for r in self._records if r.condition == "conjunction"]
        feat_acc = sum(1 for r in feat_rec if r.correct) / len(feat_rec) if feat_rec else 0.0
        conj_acc = sum(1 for r in conj_rec if r.correct) / len(conj_rec) if conj_rec else 0.0

        ap = int(correct / total * 70) if total > 0 else 0
        if feat_acc >= 0.9:
            ap += 15
        if conj_acc >= 0.8:
            ap += 15

        session = SessionResult(
            task_name="visual_search",
            participant_id=self._pid,
            session_id=self._sid,
            total_trials=total,
            correct_trials=min(correct, total),
            avg_reaction_time_ms=avg_rt,
            min_reaction_time_ms=min_rt,
            max_reaction_time_ms=max_rt,
            arcade_points_earned=ap,
            science_points_earned=0,
        )
        profile_before = self._pm.load()
        badge_engine = BadgeEngine()
        new_badge_ids = badge_engine.evaluate(session, profile_before)
        self._pm.add_ap(ap)
        for bid in new_badge_ids:
            self._pm.award_badge(bid)
        profile_after = self._pm.load()

        def _analysis_factory(csv_path, strings, back_scene):
            from cognitive_data_arcade.ui.visual_search_analysis_scene import (
                VisualSearchAnalysisScene,
            )

            return VisualSearchAnalysisScene(csv_path, strings, back_scene)

        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badge_ids,
            profile_before=profile_before,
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
        surface.blit(rendered, rendered.get_rect(center=(_W // 2, cy)))

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        if self._phase == _Phase.BLOCK_BREAK:
            self._draw_break(surface)
            return
        if self._phase in (_Phase.SUMMARY, _Phase.DONE):
            self._draw_summary(surface)
            return
        cx, cy = _W // 2, _H // 2
        total = len(self._trials)
        label = PL.rt_trial_fmt.format(n=min(self._trial_idx + 1, total), total=total)
        draw_trial_progress(surface, self._trial_idx, total, label)
        if self._phase == _Phase.FIXATION:
            fix = self._font_fix.render("+", True, _STIM_FIXATION)
            surface.blit(fix, (cx - fix.get_width() // 2, cy - fix.get_height() // 2))
        elif self._phase == _Phase.SEARCH:
            for item in self._current_items:
                draw_item(surface, item, self._font_stim)
        elif self._phase == _Phase.FEEDBACK:
            self._draw_feedback(surface)
        draw_key_hints(surface, (cx, _FOOTER_Y), _SEARCH_HINTS)

    def _draw_feedback(self, surface: pygame.Surface) -> None:
        """A drawn check or cross beside the reaction time, or the time-limit note."""
        if math.isnan(self._last_rt):
            text = self._font_rt.render("limit czasu", True, colors.ERROR)
        else:
            text = self._font_rt.render(f"{self._last_rt:.0f} ms", True, colors.TEXT)
        group_w = _MARK + 16 + text.get_width()
        left = _W // 2 - group_w // 2
        cy = _H // 2
        self._mark_rect = pygame.Rect(left, cy - _MARK // 2, _MARK, _MARK)
        draw_mark(surface, self._mark_rect, self._last_correct)
        surface.blit(text, (left + _MARK + 16, cy - text.get_height() // 2))

    def _draw_break(self, surface: pygame.Surface) -> None:
        cy = _H // 2
        done, total = self._trial_idx, len(self._trials)
        block = self._trial_idx // self._config.trials_per_block
        title = f"Koniec bloku {block} — {done}/{total}"
        self._blit_centred(surface, self._font_title, title, colors.TEXT, cy - 20)
        self._blit_centred(
            surface, self._font_body, "Teraz szukanie złożone.", colors.TEXT_2, cy + 16
        )
        draw_key_hints(surface, (_W // 2, _FOOTER_Y), _BREAK_HINTS)

    def _condition_cells(self, condition: str) -> tuple[str, str]:
        """Mean RT of correct answers and accuracy for *condition*; "—" with no data."""
        trials = [r for r in self._records if r.condition == condition]
        rts = [r.rt_ms for r in trials if r.correct and not math.isnan(r.rt_ms)]
        mean_rt = sum(rts) / len(rts) if rts else float("nan")
        accuracy = sum(1 for r in trials if r.correct) / len(trials) if trials else float("nan")
        return fmt_ms(mean_rt), fmt_pct(accuracy)

    def _draw_summary(self, surface: pygame.Surface) -> None:
        """The in-game results table: one row per condition."""
        x = _TABLE_X
        y = 200
        self._blit_centred(surface, self._font_title, "Wyniki sesji", colors.TEXT, y)
        y += 60
        for text, dx in (("Warunek", 20), ("Średni czas", _COL_RT), ("Dokładność", _COL_ACC)):
            draw_eyebrow(surface, (x + dx, y), text)
        y += 24
        for condition, label in _CONDITIONS:
            row = pygame.Rect(x, y, _TABLE_W, _ROW_H)
            pygame.draw.rect(surface, colors.SURFACE, row, border_radius=8)
            name = self._font_body.render(label, True, colors.TEXT_2)
            surface.blit(name, (x + 20, row.centery - name.get_height() // 2))
            for value, dx in zip(self._condition_cells(condition), (_COL_RT, _COL_ACC)):
                rendered = self._font_value.render(value, True, colors.TEXT)
                surface.blit(rendered, (x + dx, row.centery - rendered.get_height() // 2))
            y += _ROW_H + _ROW_GAP
        draw_key_hints(surface, (_W // 2, _FOOTER_Y), _SUMMARY_HINTS)
