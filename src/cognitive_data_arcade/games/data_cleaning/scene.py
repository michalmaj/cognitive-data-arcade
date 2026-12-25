# src/cognitive_data_arcade/games/data_cleaning/scene.py
from __future__ import annotations

import datetime
import enum
from typing import TYPE_CHECKING

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.data_cleaning.difficulty import (
    ALL_DIFFICULTIES,
    EASY,
    DifficultyConfig,
)
from cognitive_data_arcade.games.data_cleaning.generator import (
    FALSE_FLAG_HINT_EN,
    FALSE_FLAG_HINT_PL,
    GENERIC_HINT_EN,
    GENERIC_HINT_PL,
    IDENTIFY_HINTS_EN,
    IDENTIFY_HINTS_PL,
    CleaningSession,
    generate_dataset,
    get_fix_feedback,
    get_fix_feedback_text,
)
from cognitive_data_arcade.games.data_cleaning.ui_legend import draw_legend_overlay
from cognitive_data_arcade.games.data_cleaning.ui_popup import DecisionPopup
from cognitive_data_arcade.games.data_cleaning.ui_table import ROW_H, TableWidget
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    KeyItem,
    draw_eyebrow,
    draw_key_hints,
    draw_keycap,
    wrap_text,
)

if TYPE_CHECKING:
    from cognitive_data_arcade.profile.manager import ProfileManager

# Difficulty names: Easy=DONE, Medium=PUZZLE, Hard=ERROR
_DIFF_COLORS = (colors.DONE, colors.PUZZLE, colors.ERROR)

_MARGIN = 40
_INTRO_W = 900
_CARD_H = 48
_CARD_GAP = 8
_CARD_RADIUS = 9
_FOOTER_GAP = 28  # footer key hints: centre this far above the bottom edge

_HINT_MS = 2000.0
_WRONG_HINT_MS = 2500.0
_CORRECT_HINT_MS = 1500.0
_TABLE_Y0: int = 100  # y pixel offset where table rows start in IDENTIFY


class Phase(enum.Enum):
    INTRO = "intro"
    IDENTIFY = "identify"
    FIX = "fix"
    REPORT = "report"


class DataCleaningScene(Scene):
    def __init__(
        self,
        strings: Strings,
        pm: ProfileManager,
        seed: int | None = None,
        difficulty: DifficultyConfig = EASY,
    ) -> None:
        self._strings = strings
        self._pm = pm
        self._seed = seed
        self._difficulty = difficulty
        self._diff_idx = ALL_DIFFICULTIES.index(difficulty)

        # Generate initial dataset (allows tests to skip INTRO)
        self._session: CleaningSession = generate_dataset(difficulty, seed)

        self._phase = Phase.INTRO
        self._done = False
        self._next: Scene | None = None

        # Hints / legend overlay state
        self._hints_visible: bool = difficulty.hints_mode == "always"
        self._legend_visible: bool = False

        # IDENTIFY state
        self._table = TableWidget(self._session.rows)
        self._hint_text = ""
        self._hint_color = colors.DONE
        self._hint_timer = 0.0
        self._h_hint_active = False  # H-key hint persists until H again or cursor move

        # FIX state
        self._fix_queue: list[int] = []
        self._fix_idx = 0
        self._popup: DecisionPopup | None = None
        self._fixes: dict[int, str] = {}
        self._fix_hint_text = ""
        self._fix_hint_color = colors.DONE
        self._fix_hint_timer = 0.0

        self._diff_rects: list[pygame.Rect] = []

        # Fonts
        self._font_title = get_font_px(24, "semibold")
        self._font_body = get_font_px(16)
        self._font_name = get_font_px(16, "semibold")
        self._font_note = get_font_px(14)

    # ── Scene interface ──────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == pygame.K_l:
                self._legend_visible = not self._legend_visible
                return
            if self._phase == Phase.INTRO:
                self._handle_intro(key)
            elif self._phase == Phase.IDENTIFY:
                self._handle_identify(key)
            elif self._phase == Phase.FIX:
                self._handle_fix(key)
            elif self._phase == Phase.REPORT:
                self._handle_report(key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._legend_visible:
                return  # the legend covers the screen; clicks must not reach what is under it
            if self._phase == Phase.INTRO:
                self._handle_intro_click(event.pos)
            elif self._phase == Phase.IDENTIFY:
                self._handle_identify_click(event.pos)
        elif event.type == pygame.MOUSEWHEEL:
            if self._phase == Phase.IDENTIFY:
                self._table.handle_wheel(-event.y)  # event.y: positive = up in pygame
        elif event.type == pygame.MOUSEMOTION:
            if self._phase == Phase.IDENTIFY:
                self._table.handle_mousemotion(event.pos, event.buttons)

    def update(self, dt_ms: float) -> None:
        if self._hint_timer > 0:
            self._hint_timer = max(0.0, self._hint_timer - dt_ms)
        if self._fix_hint_timer > 0:
            self._fix_hint_timer = max(0.0, self._fix_hint_timer - dt_ms)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        if self._phase == Phase.INTRO:
            self._draw_intro(surface)
        elif self._phase == Phase.IDENTIFY:
            self._draw_identify(surface)
        elif self._phase == Phase.FIX:
            self._draw_fix(surface)
        elif self._phase == Phase.REPORT:
            self._draw_report(surface)
        if self._legend_visible:
            draw_legend_overlay(surface, self._strings)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next if self._done else None

    # ── Event handlers ──────────────────────────────────────────────────────────

    def _handle_intro(self, key: int) -> None:
        if key == pygame.K_1:
            self._set_difficulty(0)
        elif key == pygame.K_2:
            self._set_difficulty(1)
        elif key == pygame.K_3:
            self._set_difficulty(2)
        elif key in (pygame.K_RIGHT, pygame.K_DOWN):
            self._set_difficulty((self._diff_idx + 1) % len(ALL_DIFFICULTIES))
        elif key in (pygame.K_LEFT, pygame.K_UP):
            self._set_difficulty((self._diff_idx - 1) % len(ALL_DIFFICULTIES))
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self._start_game()

    def _handle_intro_click(self, pos: tuple[int, int]) -> None:
        for i, rect in enumerate(self._diff_rects):
            if rect.collidepoint(pos):
                self._set_difficulty(i)
                return

    def _handle_identify_click(self, pos: tuple[int, int]) -> None:
        if self._table.handle_mousedown(pos):
            return
        if not self._table.row_area(_MARGIN, _TABLE_Y0).collidepoint(pos):
            return
        row = (pos[1] - _TABLE_Y0) // ROW_H + self._table.scroll
        if not (0 <= row < len(self._session.rows)):
            return
        prev_cursor = self._table.cursor
        self._table.set_cursor(row)
        if row != prev_cursor:
            self._clear_h_hint()
        result = self._table.flag_toggle(row)
        if result == "flagged" and self._hints_visible:
            self._show_identify_hint(row)
        elif result == "unflagged":
            self._hint_text = ""
            self._hint_timer = 0.0
            self._h_hint_active = False

    def _set_difficulty(self, idx: int) -> None:
        self._diff_idx = idx
        self._difficulty = ALL_DIFFICULTIES[idx]

    def _start_game(self) -> None:
        self._session = generate_dataset(self._difficulty, self._seed)
        self._table = TableWidget(self._session.rows)
        self._hints_visible = self._difficulty.hints_mode == "always"
        self._phase = Phase.IDENTIFY

    def _handle_identify(self, key: int) -> None:
        if key == pygame.K_h:
            if self._difficulty.hints_mode == "toggle":
                self._toggle_h_hint()
        elif key == pygame.K_f:
            self._enter_fix_phase()
        else:
            prev_cursor = self._table.cursor
            result = self._table.handle_keydown(key)
            if self._table.cursor != prev_cursor:
                self._clear_h_hint()
            if result == "flagged":
                if self._hints_visible:
                    self._show_identify_hint(self._table.cursor)
            elif result == "unflagged":
                self._hint_text = ""
                self._hint_timer = 0.0
                self._h_hint_active = False

    def _handle_fix(self, key: int) -> None:
        if self._popup is None:
            return
        choice = self._popup.handle_keydown(key)
        if choice is not None:
            row_idx = self._fix_queue[self._fix_idx]
            self._fixes[row_idx] = choice
            error_type = self._session.ground_truth.get(row_idx)
            level = get_fix_feedback(error_type, choice)
            self._fix_hint_text = get_fix_feedback_text(
                error_type, choice, level, self._strings.language
            )
            if level == "correct":
                self._fix_hint_color = colors.DONE
                self._fix_hint_timer = _CORRECT_HINT_MS
            elif level == "suboptimal":
                self._fix_hint_color = colors.PUZZLE
                self._fix_hint_timer = _WRONG_HINT_MS
            else:
                self._fix_hint_color = colors.ERROR
                self._fix_hint_timer = _WRONG_HINT_MS
            self._advance_fix()

    def _handle_report(self, key: int) -> None:
        if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            if not self._done:
                self._next = self._build_next_scene()
            self._done = True

    def _build_next_scene(self) -> Scene | None:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.games.data_cleaning.generator import compute_score
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        _d, _f, total = compute_score(self._session, self._table.flagged, self._fixes)

        profile_before = self._pm.load()
        participant_id = profile_before.device_uuid or "anon"
        session_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        session = SessionResult(
            task_name="data_quality_lab",
            participant_id=participant_id,
            session_id=session_id,
            total_trials=len(self._session.ground_truth),
            correct_trials=len(set(self._table.flagged) & set(self._session.ground_truth.keys())),
            avg_reaction_time_ms=0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
            arcade_points_earned=total,
            science_points_earned=0,
        )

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
            csv_path=None,
        )

    # ── Helpers ─────────────────────────────────────────────────────────────────

    def _show_identify_hint(self, idx: int) -> None:
        error_type = self._session.ground_truth.get(idx)
        lang = self._strings.language
        hints = IDENTIFY_HINTS_PL if lang == "pl" else IDENTIFY_HINTS_EN
        if error_type is not None:
            self._hint_text = hints[error_type]
            self._hint_color = colors.DONE
        else:
            self._hint_text = FALSE_FLAG_HINT_PL if lang == "pl" else FALSE_FLAG_HINT_EN
            self._hint_color = colors.ERROR
        self._hint_timer = _HINT_MS

    def _toggle_h_hint(self) -> None:
        if self._h_hint_active:
            self._hint_text = ""
            self._h_hint_active = False
            return
        cursor = self._table.cursor
        lang = self._strings.language
        if cursor in self._table.flagged:
            error_type = self._session.ground_truth.get(cursor)
            hints = IDENTIFY_HINTS_PL if lang == "pl" else IDENTIFY_HINTS_EN
            if error_type is not None:
                self._hint_text = hints[error_type]
                self._hint_color = colors.DONE
            else:
                self._hint_text = FALSE_FLAG_HINT_PL if lang == "pl" else FALSE_FLAG_HINT_EN
                self._hint_color = colors.ERROR
        else:
            self._hint_text = GENERIC_HINT_PL if lang == "pl" else GENERIC_HINT_EN
            self._hint_color = colors.TEXT_2
        self._h_hint_active = True

    def _clear_h_hint(self) -> None:
        if self._h_hint_active:
            self._hint_text = ""
            self._h_hint_active = False

    def _enter_fix_phase(self) -> None:
        self._fix_queue = sorted(self._table.flagged)
        self._fix_idx = 0
        if not self._fix_queue:
            self._phase = Phase.REPORT
            return
        self._phase = Phase.FIX
        self._load_popup()

    def _load_popup(self) -> None:
        row_idx = self._fix_queue[self._fix_idx]
        row = self._session.rows[row_idx]
        has_format_fix = row.accuracy is not None and row.accuracy > 1.0
        self._popup = DecisionPopup(row, has_format_fix=has_format_fix, strings=self._strings)

    def _advance_fix(self) -> None:
        self._fix_idx += 1
        if self._fix_idx >= len(self._fix_queue):
            self._phase = Phase.REPORT
            self._popup = None
        else:
            self._load_popup()

    # ── Draw helpers ─────────────────────────────────────────────────────────────

    def _pl(self) -> bool:
        return self._strings.language == "pl"

    def _draw_footer(self, surface: pygame.Surface, items: list[KeyItem]) -> None:
        w, h = surface.get_size()
        draw_key_hints(surface, (w // 2, h - _FOOTER_GAP), items)

    def _draw_intro(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        title = self._font_title.render(self._strings.data_cleaning_title, True, colors.TEXT)
        surface.blit(title, title.get_rect(midtop=(w // 2, 60)))

        x0 = (w - _INTRO_W) // 2
        y = 116
        for line in wrap_text(self._strings.data_cleaning_intro, self._font_body, _INTRO_W):
            surface.blit(self._font_body.render(line, True, colors.TEXT_2), (x0, y))
            y += self._font_body.get_linesize() + 6

        draw_eyebrow(surface, (x0, y + 20), self._strings.difficulty_label)
        y += 44
        names = [
            self._strings.difficulty_easy,
            self._strings.difficulty_medium,
            self._strings.difficulty_hard,
        ]
        descs = [
            self._strings.difficulty_easy_desc,
            self._strings.difficulty_medium_desc,
            self._strings.difficulty_hard_desc,
        ]
        self._diff_rects = []
        for i, (name, desc) in enumerate(zip(names, descs, strict=True)):
            rect = pygame.Rect(x0, y, _INTRO_W, _CARD_H)
            selected = i == self._diff_idx
            fill = colors.ACCENT_BG if selected else colors.SURFACE
            border = colors.ACCENT_LIGHT if selected else colors.LINE
            pygame.draw.rect(surface, fill, rect, border_radius=_CARD_RADIUS)
            pygame.draw.rect(surface, border, rect, 1, border_radius=_CARD_RADIUS)
            cap = draw_keycap(surface, (rect.x + 14, rect.centery - KEYCAP_H // 2), str(i + 1))
            name_surf = self._font_name.render(name, True, _DIFF_COLORS[i])
            surface.blit(name_surf, (cap.right + 12, rect.centery - name_surf.get_height() // 2))
            desc_x = cap.right + 12 + 90
            desc_surf = self._font_note.render(desc, True, colors.TEXT_2)
            surface.blit(desc_surf, (desc_x, rect.centery - desc_surf.get_height() // 2))
            self._diff_rects.append(rect)
            y += _CARD_H + _CARD_GAP

        self._draw_footer(
            surface,
            [
                (("1", "2", "3"), "poziom" if self._pl() else "difficulty"),
                ("←→", "zmień" if self._pl() else "change"),
                self._strings.hint_key_legend,
                ("Enter", "start"),
                ("Esc", "pauza" if self._pl() else "pause"),
            ],
        )

    def _draw_identify(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        title = self._font_title.render(self._strings.data_cleaning_title, True, colors.TEXT)
        surface.blit(title, (_MARGIN, 20))
        self._table.draw(surface, x0=_MARGIN, y0=_TABLE_Y0, hints_visible=self._hints_visible)
        if (self._hint_timer > 0 or self._h_hint_active) and self._hint_text:
            text = fit_text(self._font_note, self._hint_text, w - 2 * _MARGIN)
            surface.blit(self._font_note.render(text, True, self._hint_color), (_MARGIN, h - 72))
        items: list[KeyItem] = [
            ("↑↓", "wiersz" if self._pl() else "row"),
            ("Spacja" if self._pl() else "Space", "oznacz" if self._pl() else "flag"),
            self._strings.data_cleaning_done_btn,
        ]
        if self._difficulty.hints_mode == "toggle":
            items.append(self._strings.hint_key_hints)
        items.append(self._strings.hint_key_legend)
        self._draw_footer(surface, items)

    def _draw_fix(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        if self._popup is None:
            return
        title = self._font_title.render(self._strings.data_cleaning_title, True, colors.TEXT)
        surface.blit(title, (_MARGIN, 20))
        box = self._popup.draw(surface)
        progress = f"{self._fix_idx + 1} / {len(self._fix_queue)}"
        rendered = self._font_note.render(progress, True, colors.TEXT_3)
        surface.blit(rendered, rendered.get_rect(bottomright=(box.right, box.top - 8)))
        if self._fix_hint_timer > 0 and self._fix_hint_text:
            text = fit_text(self._font_note, self._fix_hint_text, w - 2 * _MARGIN)
            rendered = self._font_note.render(text, True, self._fix_hint_color)
            surface.blit(rendered, rendered.get_rect(midtop=(w // 2, box.bottom + 16)))

    def _draw_report(self, surface: pygame.Surface) -> None:
        from cognitive_data_arcade.games.data_cleaning.ui_report import draw_report

        draw_report(surface, self._session, self._table.flagged, self._fixes, self._strings)
