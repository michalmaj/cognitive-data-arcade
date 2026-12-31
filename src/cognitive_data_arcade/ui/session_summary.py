from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pygame

from cognitive_data_arcade.data.lesson_catalogue import Lesson, lesson_by_num, lesson_label
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.badges import SessionResult
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings, level_title
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import Profile, ProfileManager
from cognitive_data_arcade.ui.learning_goals import draw_goals
from cognitive_data_arcade.ui.widgets import (
    CHIP_H,
    KeyItem,
    draw_eyebrow,
    draw_key_hints,
    eyebrow_size,
)

_TILE_W, _TILE_H, _TILE_GAP, _TILE_Y = 240, 100, 20, 164
_TILE_RADIUS = 12
_FOOTER_Y = 740
_BANNER_RADIUS = 9
_GOALS_GAP = 28  # above the learning goals self-check

# Maps SessionResult.task_name → lesson number for completion tracking.
# L03 (event_log_detective) is handled separately in EventLogLevelScene.
_TASK_LESSON_MAP: dict[str, int] = {
    "reaction_time": 2,
    "big_data_map": 1,
    "data_quality_lab": 4,
    "eda_sandbox": 6,
    "stroop": 7,
    "flanker": 8,
    "gono": 9,
    "nback": 10,
    "visual_search": 11,
    "cognitive_dashboard": 12,
    "distribution_playground": 13,
    "correlation_trap": 14,
    "hypothesis_arena": 15,
    "prediction_slider": 16,
    "feature_hunter": 17,
    "classifier_battle": 18,
    "overfitting_monster": 19,
    "anomaly_alert": 20,
    "text_tokenizer_lab": 21,
    "word_weight_factory": 22,
    "emotion_classifier": 23,
    "semantic_space_explorer": 24,
    "topic_detective": 25,
    "human_vs_model": 26,
    "social_network_simulator": 27,
    "misinformation_spread": 28,
    "recommendation_bubble": 29,
    "bias_blind_spot": 30,
    "you_were_the_dataset": 31,
    "architects_trial": 32,
}

# Tasks whose summary names their lesson but whose completion is tracked elsewhere.
_TITLE_ONLY_TASKS: dict[str, int] = {"event_log_detective": 3}

_REFLECTION_TASK_MAP: dict[str, tuple[str, str]] = {
    "big_data_map": ("lesson_01", "REFLECTION"),
    "data_quality_lab": ("lesson_04", "REFLECTION"),
    "eda_sandbox": ("lesson_06", "REFLECTION"),
    "distribution_playground": ("lesson_13", "REFLECTION"),
    "correlation_trap": ("lesson_14", "REFLECTION"),
    "hypothesis_arena": ("lesson_15", "REFLECTION"),
    "prediction_slider": ("lesson_16", "REFLECTION"),
    "feature_hunter": ("lesson_17", "REFLECTION"),
    "classifier_battle": ("lesson_18", "REFLECTION"),
    "overfitting_monster": ("lesson_19", "REFLECTION"),
    "anomaly_alert": ("lesson_20", "REFLECTION"),
    "text_tokenizer_lab": ("lesson_21", "REFLECTION"),
    "word_weight_factory": ("lesson_22", "REFLECTION"),
    "emotion_classifier": ("lesson_23", "REFLECTION"),
    "semantic_space_explorer": ("lesson_24", "REFLECTION"),
    "topic_detective": ("lesson_25", "REFLECTION"),
    "human_vs_model": ("lesson_26", "REFLECTION"),
    "social_network_simulator": ("lesson_27", "REFLECTION"),
    "misinformation_spread": ("lesson_28", "REFLECTION"),
    "recommendation_bubble": ("lesson_29", "REFLECTION"),
    "bias_blind_spot": ("lesson_30", "REFLECTION"),
    "you_were_the_dataset": ("lesson_31", "REFLECTION"),
    "architects_trial": ("lesson_32", "REFLECTION"),
}


class SessionSummaryScene(Scene):
    def __init__(
        self,
        session: SessionResult,
        new_badge_ids: list[str],
        profile_before: Profile,
        profile_after: Profile,
        strings: Strings,
        profile_manager: ProfileManager,
        csv_path: Path | None = None,
        analysis_factory: Callable[[Path, Strings, Scene], Scene] | None = None,
    ) -> None:
        self._session = session
        self._new_badge_ids = new_badge_ids
        self._profile_before = profile_before
        self._profile_after = profile_after
        self._strings = strings
        self._pm = profile_manager
        self._next: Scene | None = None
        self._done = False
        self._go_to_profile = False
        self._csv_path = csv_path
        self._analysis_factory = analysis_factory
        self._go_to_analysis = False
        self._goals_rect: pygame.Rect | None = None
        lesson_num = _TASK_LESSON_MAP.get(session.task_name)
        if lesson_num is not None:
            profile_manager.complete_lesson(lesson_num)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._done = True
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
            self._done = True
        elif event.key == pygame.K_p:
            self._done = True
            self._go_to_profile = True
        elif event.key == pygame.K_s and self._csv_path is not None:
            self._done = True
            self._go_to_analysis = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        if self._next is not None:
            return self._next
        if not self._done:
            return None
        from cognitive_data_arcade.ui.menu import LessonMenuScene

        if self._go_to_analysis and self._csv_path is not None:
            # The analysis comes back to this summary, so the hand-off is one-shot: a summary
            # left done would send the game loop straight back to the analysis.
            self._done = False
            self._go_to_analysis = False
            if self._analysis_factory is not None:
                return self._analysis_factory(self._csv_path, self._strings, self)
            from cognitive_data_arcade.ui.analysis_scene import AnalysisScene

            return AnalysisScene.from_csv(self._csv_path, self._strings, self)
        if self._go_to_profile:
            from cognitive_data_arcade.ui.profile_screen import ProfileScene

            back = LessonMenuScene(self._pm, self._strings)
            self._next = ProfileScene(self._pm, self._strings, back)
        else:
            menu = LessonMenuScene(self._pm, self._strings)
            self._next = self._maybe_reflection(menu)
        return self._next

    def _maybe_reflection(self, back: Scene) -> Scene:
        entry = _REFLECTION_TASK_MAP.get(self._session.task_name)
        if entry is None:
            return back
        from importlib import import_module

        mod = import_module(f"cognitive_data_arcade.lessons.{entry[0]}")
        reflection = getattr(mod, entry[1], None)
        if reflection is None:
            return back
        from cognitive_data_arcade.ui.reflection_scene import ReflectionScene

        return ReflectionScene(reflection, self._strings, back_scene=back)

    def _lesson(self) -> Lesson | None:
        """The lesson this session's game belongs to, or None for an unknown task."""
        task = self._session.task_name
        return lesson_by_num(_TASK_LESSON_MAP.get(task, _TITLE_ONLY_TASKS.get(task)))

    def _eyebrow_text(self) -> str | None:
        lesson = self._lesson()
        if lesson is None:
            return None
        return f"{self._strings.menu_lesson_prefix} {lesson_label(lesson.num)} · {lesson.name}"

    def _avg_rt_text(self) -> str:
        avg = self._session.avg_reaction_time_ms
        return "—" if avg <= 0 else f"{avg:.0f} ms"

    def _footer_items(self) -> list[KeyItem]:
        items: list[KeyItem] = list(self._strings.summary_key_hints)
        if self._csv_path is not None:
            items.append(self._strings.summary_key_analysis)
        return items

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w = surface.get_width()
        cx = w // 2

        eyebrow = self._eyebrow_text()
        if eyebrow is not None:
            draw_eyebrow(surface, (cx - eyebrow_size(eyebrow)[0] // 2, 32), eyebrow)

        title = get_font_px(32, "semibold").render(
            self._strings.session_complete, True, colors.TEXT
        )
        surface.blit(title, (cx - title.get_width() // 2, 54))
        sub = get_font_px(16).render(self._strings.session_subtitle, True, colors.TEXT_2)
        surface.blit(sub, (cx - sub.get_width() // 2, 102))
        pygame.draw.line(surface, colors.LINE, (100, 140), (w - 100, 140))

        stats = [
            (
                self._strings.label_arcade_points,
                f"+{self._session.arcade_points_earned}",
                colors.ACCENT_LIGHT,
            ),
            (self._strings.label_accuracy, f"{self._session.accuracy:.0%}", colors.TEXT),
            (self._strings.label_avg_rt, self._avg_rt_text(), colors.TEXT),
        ]
        x0 = (w - (3 * _TILE_W + 2 * _TILE_GAP)) // 2
        label_font = get_font_px(13)
        value_font = get_font_px(32, "semibold")
        for i, (label, value, color) in enumerate(stats):
            tile = pygame.Rect(x0 + i * (_TILE_W + _TILE_GAP), _TILE_Y, _TILE_W, _TILE_H)
            pygame.draw.rect(surface, colors.SURFACE, tile, border_radius=_TILE_RADIUS)
            pygame.draw.rect(surface, colors.LINE, tile, 1, border_radius=_TILE_RADIUS)
            lbl = label_font.render(label, True, colors.TEXT_3)
            surface.blit(lbl, (tile.centerx - lbl.get_width() // 2, tile.y + 16))
            val = value_font.render(value, True, color)
            surface.blit(val, (tile.centerx - val.get_width() // 2, tile.y + 40))

        section_y = _TILE_Y + _TILE_H + 28
        draw_eyebrow(surface, (x0, section_y), self._strings.label_new_badges)
        section_y += 24
        chip_font = get_font_px(14)
        if self._new_badge_ids:
            right = w - x0
            chip_x = x0
            for bid in self._new_badge_ids:
                name = self._strings.badge_names.get(bid, bid)
                text = chip_font.render(f"★ {name}", True, colors.PUZZLE)
                chip = pygame.Rect(chip_x, section_y, text.get_width() + 24, CHIP_H)
                if chip.right > right and chip_x > x0:
                    section_y += CHIP_H + 8
                    chip.topleft = (x0, section_y)
                pygame.draw.rect(surface, colors.SURFACE, chip, border_radius=CHIP_H // 2)
                pygame.draw.rect(surface, colors.PUZZLE, chip, 1, border_radius=CHIP_H // 2)
                surface.blit(text, (chip.x + 12, chip.centery - text.get_height() // 2))
                chip_x = chip.right + 10
        else:
            none = chip_font.render(self._strings.label_no_new_badges, True, colors.TEXT_3)
            surface.blit(none, (x0, section_y))

        before_total = self._profile_before.arcade_points + self._profile_before.science_points
        after_total = self._profile_after.arcade_points + self._profile_after.science_points
        before_lvl = level_title(before_total, self._strings)
        after_lvl = level_title(after_total, self._strings)
        content_bottom = section_y + CHIP_H
        if before_lvl != after_lvl:
            banner = pygame.Rect(100, section_y + CHIP_H + 24, w - 200, 44)
            content_bottom = banner.bottom
            pygame.draw.rect(surface, colors.ACCENT_BG, banner, border_radius=_BANNER_RADIUS)
            pygame.draw.rect(surface, colors.ACCENT_BORDER, banner, 1, border_radius=_BANNER_RADIUS)
            level_up = f"★  {self._strings.label_level_up}  {before_lvl} → {after_lvl}"
            lvl = get_font_px(15, "medium").render(level_up, True, colors.ACCENT_LIGHT)
            surface.blit(
                lvl, (banner.centerx - lvl.get_width() // 2, banner.centery - lvl.get_height() // 2)
            )

        self._goals_rect = self._draw_goals(surface, (x0, content_bottom + _GOALS_GAP), w - 2 * x0)
        draw_key_hints(surface, (cx, _FOOTER_Y), self._footer_items())

    def _draw_goals(
        self, surface: pygame.Surface, pos: tuple[int, int], width: int
    ) -> pygame.Rect | None:
        """The lesson's goals as a self-check, or None when the lesson is unknown."""
        lesson = self._lesson()
        goals = lesson.goals(self._strings.language) if lesson is not None else ()
        if not goals:
            return None
        return draw_goals(surface, pos, width, self._strings.goals_check_heading, goals)
