"""EventLogDetectiveGame — main game scene for the Event Log Detective mini-game.

State machine: INTRO -> CONFIG_MAP <-> DECISION -> REPORT
"""

from __future__ import annotations

import enum
import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.event_log_detective.scenarios import Option, Scenario
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    KeyItem,
    draw_callout,
    draw_eyebrow,
    draw_key_hints,
    draw_keycap,
    draw_mark,
    wrap_text,
)

_PAD = 24
_TOP_H = 56
_FOOTER_GAP = 28  # footer key hints: centre this far above the bottom edge
_ROW_H = 40
_DOT_R = 4
_SEL_BAR_W = 3
_OPTION_H = 48
_OPTION_GAP = 8
_CARD_RADIUS = 12
_BTN_RADIUS = 9
_INTRO_W = 760
_POPUP_W = 600
_MARK = 14
_REPORT_LINES = 2
_MULTIPLIER = {"easy": 1, "medium": 2, "hard": 3}


# ---------------------------------------------------------------------------
# State enum
# ---------------------------------------------------------------------------


class _State(enum.Enum):
    INTRO = "intro"
    CONFIG_MAP = "config_map"
    DECISION = "decision"
    REPORT = "report"


# ---------------------------------------------------------------------------
# Game scene
# ---------------------------------------------------------------------------


class EventLogDetectiveGame(Scene):
    """Main scene for the Event Log Detective mini-game."""

    def __init__(
        self,
        scenario: Scenario,
        difficulty: str,
        strings: Strings,
        pm: ProfileManager,
    ) -> None:
        self._scenario = scenario
        self._difficulty = difficulty
        self._strings = strings
        self._pm = pm

        self._state = _State.INTRO
        self._node_idx = 0
        self._option_idx = 0
        self._choices: list[int | None] = [None] * len(scenario.decisions)
        self._shuffled_options: list[tuple[Option, ...]] = [
            tuple(random.sample(dec.options, len(dec.options))) for dec in scenario.decisions
        ]
        self._popup_visible = False
        self._hint_visible = False
        self._done = False
        self._next: Scene | None = None
        # Populated during draw so mouse handlers can use them
        self._node_rects: list[pygame.Rect] = []
        self._option_rects: list[pygame.Rect] = []
        self._popup_is_correct: bool = False

        self._report_bottom = 0  # y below the last report row, set on each report draw

        self._font_title = get_font_px(24, "semibold")
        self._font_bar = get_font_px(20, "semibold")
        self._font_body = get_font_px(16)
        self._font_text = get_font_px(15)
        self._font_popup_title = get_font_px(16, "semibold")
        self._font_row = get_font_px(14)
        self._font_note = get_font_px(13)

    # ------------------------------------------------------------------
    # Scene interface
    # ------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self._handle_mouse_motion(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_click(event.pos)
            return
        if event.type != pygame.KEYDOWN:
            return

        # If popup is visible it takes priority
        if self._popup_visible:
            self._handle_popup(event)
            return

        if self._state == _State.INTRO:
            self._handle_intro(event)
        elif self._state == _State.CONFIG_MAP:
            self._handle_config_map(event)
        elif self._state == _State.DECISION:
            self._handle_decision(event)
        elif self._state == _State.REPORT:
            self._handle_report(event)

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next if self._done else None

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        if self._state == _State.INTRO:
            self._draw_intro(surface)
        elif self._state == _State.CONFIG_MAP:
            self._draw_config_map(surface)
        elif self._state == _State.DECISION:
            self._draw_decision(surface)
        elif self._state == _State.REPORT:
            self._draw_report(surface)

        if self._popup_visible:
            self._draw_popup(surface)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _handle_intro(self, event: pygame.event.Event) -> None:
        if event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._state = _State.CONFIG_MAP
        elif event.key == pygame.K_BACKSPACE:
            self._go_level_scene()

    def _handle_config_map(self, event: pygame.event.Event) -> None:
        n = len(self._scenario.decisions)
        if event.key == pygame.K_BACKSPACE:
            self._go_level_scene()
        elif event.key == pygame.K_UP:
            self._node_idx = max(0, self._node_idx - 1)
        elif event.key == pygame.K_DOWN:
            self._node_idx = min(n - 1, self._node_idx + 1)
        elif event.key == pygame.K_RETURN:
            if self._all_decided():
                self._state = _State.REPORT
            else:
                prev = self._choices[self._node_idx]
                self._option_idx = prev if prev is not None else 0
                self._hint_visible = False
                self._state = _State.DECISION

    def _handle_decision(self, event: pygame.event.Event) -> None:
        opts = self._shuffled_options[self._node_idx]
        n_opts = len(opts)

        if event.key == pygame.K_UP:
            self._option_idx = max(0, self._option_idx - 1)
        elif event.key == pygame.K_DOWN:
            self._option_idx = min(n_opts - 1, self._option_idx + 1)
        elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
            idx = event.key - pygame.K_1
            if idx < n_opts:
                self._option_idx = idx
        elif event.key == pygame.K_h and self._difficulty == "medium":
            self._hint_visible = not self._hint_visible
        elif event.key == pygame.K_RETURN:
            opt = opts[self._option_idx]
            if self._difficulty == "easy":
                self._popup_is_correct = opt.is_correct
                if opt.is_correct or opt.consequence_easy_en:
                    self._popup_visible = True
                else:
                    self._confirm_decision()
            else:
                self._confirm_decision()
        elif event.key == pygame.K_BACKSPACE:
            self._hint_visible = False
            self._state = _State.CONFIG_MAP

    def _handle_popup(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_RETURN:
            self._popup_visible = False
            self._confirm_decision()
        elif event.key == pygame.K_BACKSPACE:
            self._popup_visible = False

    def _handle_report(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_RETURN:
            if not self._done:
                self._next = self._build_next_scene()
            self._done = True
        elif event.key == pygame.K_BACKSPACE:
            self._go_level_scene()

    def _handle_mouse_motion(self, pos: tuple[int, int]) -> None:
        if self._popup_visible:
            return
        if self._state == _State.CONFIG_MAP:
            for i, rect in enumerate(self._node_rects):
                if rect.collidepoint(pos):
                    self._node_idx = i
                    break
        elif self._state == _State.DECISION:
            for j, rect in enumerate(self._option_rects):
                if rect.collidepoint(pos):
                    self._option_idx = j
                    break

    def _handle_mouse_click(self, pos: tuple[int, int]) -> None:
        if self._popup_visible:
            return
        if self._state == _State.INTRO:
            self._state = _State.CONFIG_MAP
        elif self._state == _State.CONFIG_MAP:
            for i, rect in enumerate(self._node_rects):
                if rect.collidepoint(pos):
                    self._node_idx = i
                    if self._all_decided():
                        self._state = _State.REPORT
                    else:
                        prev = self._choices[self._node_idx]
                        self._option_idx = prev if prev is not None else 0
                        self._hint_visible = False
                        self._state = _State.DECISION
                    return
        elif self._state == _State.DECISION:
            for j, rect in enumerate(self._option_rects):
                if rect.collidepoint(pos):
                    self._option_idx = j
                    opt = self._shuffled_options[self._node_idx][self._option_idx]
                    if self._difficulty == "easy":
                        self._popup_is_correct = opt.is_correct
                        if opt.is_correct or opt.consequence_easy_en:
                            self._popup_visible = True
                        else:
                            self._confirm_decision()
                    else:
                        self._confirm_decision()
                    return
        elif self._state == _State.REPORT:
            if not self._done:
                self._next = self._build_next_scene()
            self._done = True

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _confirm_decision(self) -> None:
        self._choices[self._node_idx] = self._option_idx
        self._state = _State.CONFIG_MAP

    def _go_level_scene(self) -> None:
        from cognitive_data_arcade.ui.event_log_level_scene import EventLogLevelScene

        self._next = EventLogLevelScene(self._pm, self._strings)
        self._done = True

    def _all_decided(self) -> bool:
        return all(c is not None for c in self._choices)

    def _score(self) -> tuple[int, int, int]:
        """Return (correct, total, weighted_score)."""
        multiplier = _MULTIPLIER.get(self._difficulty, 1)
        total = len(self._scenario.decisions)
        correct = 0
        for i in range(len(self._scenario.decisions)):
            choice = self._choices[i]
            if choice is not None and self._shuffled_options[i][choice].is_correct:
                correct += 1
        weighted_score = correct * multiplier
        return correct, total, weighted_score

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        correct, total, weighted = self._score()
        ap = min(100, weighted * 10)
        session = SessionResult(
            task_name="event_log_detective",
            participant_id=self._pm.load().device_uuid,
            session_id=f"eld_{self._difficulty}",
            total_trials=total,
            correct_trials=correct,
            avg_reaction_time_ms=0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
            arcade_points_earned=ap,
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
        )

    def _score_line(self) -> str:
        correct, total, pts = self._score()
        names = {
            "easy": self._strings.level_easy,
            "medium": self._strings.level_medium,
            "hard": self._strings.level_hard,
        }
        return self._strings.eld_score_fmt.format(
            correct=correct,
            total=total,
            diff=names.get(self._difficulty, self._difficulty),
            mult=_MULTIPLIER.get(self._difficulty, 1),
            pts=pts,
        )

    def _pl(self) -> bool:
        return self._strings.language == "pl"

    # ------------------------------------------------------------------
    # Draw helpers
    # ------------------------------------------------------------------

    def _draw_footer(self, surface: pygame.Surface, items: list[KeyItem]) -> None:
        w, h = surface.get_size()
        draw_key_hints(surface, (w // 2, h - _FOOTER_GAP), items)

    def _draw_top_bar(self, surface: pygame.Surface, eyebrow: str, title: str) -> None:
        w = surface.get_width()
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, w, _TOP_H))
        pygame.draw.line(surface, colors.LINE, (0, _TOP_H - 1), (w, _TOP_H - 1))
        draw_eyebrow(surface, (_PAD, 9), eyebrow)
        title = fit_text(self._font_bar, title, w - 2 * _PAD)
        surface.blit(self._font_bar.render(title, True, colors.TEXT), (_PAD, 25))

    def _blit_lines(
        self,
        surface: pygame.Surface,
        lines: list[str],
        font: pygame.font.Font,
        color: tuple[int, int, int],
        x: int,
        y: int,
        gap: int = 4,
    ) -> int:
        """Blit *lines* top-down from (x, y); returns the y below the last one."""
        for line in lines:
            surface.blit(font.render(line, True, color), (x, y))
            y += font.get_linesize() + gap
        return y

    def _draw_intro(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        sc = self._scenario
        title = sc.title_pl if self._pl() else sc.title_en
        intro_text = sc.intro_pl if self._pl() else sc.intro_en

        title_surf = self._font_title.render(title, True, colors.TEXT)
        surface.blit(title_surf, title_surf.get_rect(midtop=(w // 2, 120)))
        lines = wrap_text(intro_text, self._font_body, _INTRO_W)
        self._blit_lines(
            surface, lines, self._font_body, colors.TEXT_2, (w - _INTRO_W) // 2, 180, 8
        )

        if self._pl():
            items: list[KeyItem] = [
                (("Enter", "Spacja"), "dalej"),
                ("Backspace", "wybór eksperymentu"),
            ]
        else:
            items = [(("Enter", "Space"), "continue"), ("Backspace", "choose experiment")]
        self._draw_footer(surface, items)

    def _draw_config_map(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        sc = self._scenario
        decisions = sc.decisions
        done = sum(c is not None for c in self._choices)
        eyebrow = (
            f"Decyzje {done} z {len(decisions)}"
            if self._pl()
            else f"Decisions {done} of {len(decisions)}"
        )
        self._draw_top_bar(surface, eyebrow, sc.title_pl if self._pl() else sc.title_en)

        # Left: the decision list
        list_w = w // 2 - _PAD - 12
        y = _TOP_H + 16
        self._node_rects = []
        for i, dec in enumerate(decisions):
            rect = pygame.Rect(_PAD, y, list_w, _ROW_H)
            selected = i == self._node_idx
            if selected:
                pygame.draw.rect(surface, colors.ACCENT_BG, rect)
                pygame.draw.rect(surface, colors.ACCENT, (rect.x, rect.y, _SEL_BAR_W, rect.h))
            dot = (rect.x + 20, rect.centery)
            if self._choices[i] is not None:
                pygame.draw.circle(surface, colors.ACCENT_LIGHT, dot, _DOT_R)
            else:
                pygame.draw.circle(surface, colors.TEXT_3, dot, _DOT_R, 1)
            label = dec.title_pl if self._pl() else dec.title_en
            label = fit_text(self._font_body, label, rect.w - 44)
            color = colors.TEXT if selected else colors.TEXT_2
            text = self._font_body.render(label, True, color)
            surface.blit(text, (rect.x + 36, rect.centery - text.get_height() // 2))
            self._node_rects.append(rect)
            y += _ROW_H

        # Right: the context of the selected decision, on a card
        dec = decisions[self._node_idx]
        ctx = dec.context_pl if self._pl() else dec.context_en
        card_x = w // 2 + 12
        card_w = w - _PAD - card_x
        lines = wrap_text(ctx, self._font_text, card_w - 32)
        line_step = self._font_text.get_linesize() + 4
        card = pygame.Rect(card_x, _TOP_H + 16, card_w, 48 + len(lines) * line_step + 8)
        pygame.draw.rect(surface, colors.SURFACE, card, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, colors.LINE, card, 1, border_radius=_CARD_RADIUS)
        draw_eyebrow(surface, (card.x + 16, card.y + 16), "Kontekst" if self._pl() else "Context")
        self._blit_lines(surface, lines, self._font_text, colors.TEXT_2, card.x + 16, card.y + 40)

        if self._all_decided():
            items: list[KeyItem] = [
                ("Enter", "raport" if self._pl() else "report"),
                ("Backspace", "wybór eksperymentu" if self._pl() else "choose experiment"),
            ]
        else:
            items = [
                ("↑↓", "wybierz" if self._pl() else "select"),
                ("Enter", "decyduj" if self._pl() else "decide"),
                ("Backspace", "wybór eksperymentu" if self._pl() else "choose experiment"),
            ]
        self._draw_footer(surface, items)

    def _draw_decision(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        decisions = self._scenario.decisions
        dec = decisions[self._node_idx]
        n = len(decisions)
        eyebrow = (
            f"Decyzja {self._node_idx + 1} z {n}"
            if self._pl()
            else f"Decision {self._node_idx + 1} of {n}"
        )
        self._draw_top_bar(surface, eyebrow, dec.title_pl if self._pl() else dec.title_en)

        ctx = dec.context_pl if self._pl() else dec.context_en
        lines = wrap_text(ctx, self._font_text, w - 2 * _PAD)
        y = self._blit_lines(surface, lines, self._font_text, colors.TEXT_2, _PAD, _TOP_H + 20)
        y += 12

        self._option_rects = []
        for j, opt in enumerate(self._shuffled_options[self._node_idx]):
            rect = pygame.Rect(_PAD, y, w - 2 * _PAD, _OPTION_H)
            selected = j == self._option_idx
            fill = colors.ACCENT_BG if selected else colors.SURFACE
            border = colors.ACCENT_LIGHT if selected else colors.LINE
            pygame.draw.rect(surface, fill, rect, border_radius=_BTN_RADIUS)
            pygame.draw.rect(surface, border, rect, 1, border_radius=_BTN_RADIUS)
            cap_y = rect.centery - KEYCAP_H // 2
            cap = draw_keycap(surface, (rect.x + 14, cap_y), str(j + 1))
            label = opt.label_pl if self._pl() else opt.label_en
            label = fit_text(self._font_body, label, rect.right - cap.right - 26)
            text = self._font_body.render(label, True, colors.TEXT)
            surface.blit(text, (cap.right + 12, rect.centery - text.get_height() // 2))
            self._option_rects.append(rect)
            y += _OPTION_H + _OPTION_GAP

        items: list[KeyItem] = [
            ("↑↓", "wybór" if self._pl() else "select"),
            ("Enter", "zatwierdź" if self._pl() else "confirm"),
        ]
        if self._difficulty == "medium":
            items.append(self._strings.eld_hint_key)
            if self._hint_visible:
                hint_text = dec.hint_medium_pl if self._pl() else dec.hint_medium_en
                font = get_font_px(14)
                n_lines = len(wrap_text(hint_text, font, w - 2 * _PAD - 24))
                callout_h = n_lines * (font.get_height() + 2) + 20
                rect = pygame.Rect(_PAD, h - 56 - callout_h, w - 2 * _PAD, callout_h)
                draw_callout(surface, rect, hint_text)
        items += [
            ("Backspace", "wróć do mapy" if self._pl() else "back to the map"),
            ("Esc", "pauza" if self._pl() else "pause"),
        ]
        self._draw_footer(surface, items)

    def _draw_popup(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        dec = self._scenario.decisions[self._node_idx]
        opt = self._shuffled_options[self._node_idx][self._option_idx]

        label = opt.label_pl if self._pl() else opt.label_en
        if self._popup_is_correct:
            title_text = self._strings.eld_correct_choice_fmt.format(label=label)
            title_color, border = colors.DONE, colors.DONE
            body = dec.report_pl if self._pl() else dec.report_en
        else:
            title_text = self._strings.eld_consequence_fmt.format(label=label)
            title_color, border = colors.TEXT, colors.ACCENT_BORDER
            body = opt.consequence_easy_pl if self._pl() else opt.consequence_easy_en

        box_w = min(_POPUP_W, w - 60)
        text_w = box_w - 2 * _PAD
        lines = wrap_text(body, self._font_text, text_w)
        line_step = self._font_text.get_linesize() + 4
        title_h = self._font_popup_title.get_linesize()
        box_h = _PAD + title_h + 12 + len(lines) * line_step + 16 + 20 + _PAD
        box = pygame.Rect(0, 0, box_w, box_h)
        box.center = (w // 2, h // 2)

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((*colors.CANVAS, 160))
        surface.blit(overlay, (0, 0))
        pygame.draw.rect(surface, colors.SURFACE, box, border_radius=_CARD_RADIUS)
        pygame.draw.rect(surface, border, box, 2, border_radius=_CARD_RADIUS)

        title_text = fit_text(self._font_popup_title, title_text, text_w)
        title_surf = self._font_popup_title.render(title_text, True, title_color)
        surface.blit(title_surf, (box.x + _PAD, box.y + _PAD))
        y = box.y + _PAD + title_h + 12
        self._blit_lines(surface, lines, self._font_text, colors.TEXT_2, box.x + _PAD, y)
        draw_key_hints(
            surface, (box.centerx, box.bottom - _PAD - 10), self._strings.eld_confirm_hint
        )

    def _draw_report(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        sc = self._scenario

        title = self._font_title.render(self._strings.eld_report_title, True, colors.TEXT)
        surface.blit(title, title.get_rect(midtop=(w // 2, 24)))
        score = self._font_body.render(self._score_line(), True, colors.TEXT)
        surface.blit(score, score.get_rect(midtop=(w // 2, 64)))
        pygame.draw.line(surface, colors.LINE, (40, 96), (w - 40, 96), 1)

        text_x = 40 + _MARK + 10
        text_w = w - 40 - text_x
        y = 108
        for i, dec in enumerate(sc.decisions):
            choice = self._choices[i]
            if choice is None:
                continue
            opt = self._shuffled_options[i][choice]
            ok = opt.is_correct
            row_h = self._font_row.get_linesize()
            draw_mark(surface, pygame.Rect(40, y + (row_h - _MARK) // 2, _MARK, _MARK), ok)
            dec_title = dec.title_pl if self._pl() else dec.title_en
            opt_label = opt.label_pl if self._pl() else opt.label_en
            row = fit_text(self._font_row, f"{dec_title}: {opt_label}", text_w)
            surface.blit(self._font_row.render(row, True, colors.TEXT), (text_x, y))
            y += row_h + 2

            # Wrong choice: its specific consequence; correct: the report explanation
            report = dec.report_pl if self._pl() else dec.report_en
            if ok:
                explanation = report
            else:
                consequence = opt.consequence_easy_pl if self._pl() else opt.consequence_easy_en
                explanation = consequence or report
            lines = wrap_text(explanation, self._font_note, text_w)
            if len(lines) > _REPORT_LINES:
                rest = " ".join(lines[_REPORT_LINES - 1 :])
                lines = [*lines[: _REPORT_LINES - 1], fit_text(self._font_note, rest, text_w)]
            y = self._blit_lines(surface, lines, self._font_note, colors.TEXT_2, text_x, y, 1)
            y += 8
        self._report_bottom = y

        self._draw_footer(surface, list(self._strings.eld_play_again))
