# src/cognitive_data_arcade/games/word_weight_factory/widgets.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.games.word_weight_factory.corpus import _PRESETS, CorpusState
from cognitive_data_arcade.ui.widgets import draw_checkbox, draw_eyebrow, draw_tooltip

_PANEL_W = 220

_MAX_CUSTOM_LEN = 160
_DOC_ROW_H = 28
_DOCS_TOP = 44  # y inside the panel surface
_CHK_SIZE = 14

_ROW_PX = 14
_SMALL_PX = 13
_ROW_RADIUS = 6
_FIELD_PAD = 4


class CorpusPanel:
    def __init__(self, state: CorpusState) -> None:
        self._state = state
        self._custom_active = False
        pygame.key.set_repeat(400, 50)

        # Checkbox rects (in panel-local coords)
        chk_top = _DOCS_TOP + (len(_PRESETS) + 1) * _DOC_ROW_H + 16
        self._chk_rects = [
            pygame.Rect(8, chk_top, _CHK_SIZE, _CHK_SIZE),
            pygame.Rect(8, chk_top + 24, _CHK_SIZE, _CHK_SIZE),
            pygame.Rect(8, chk_top + 48, _CHK_SIZE, _CHK_SIZE),
        ]
        self._chk_labels = ["Małe litery", "Bez interpunkcji", "Bez stop words"]
        self._chk_flags = ["lowercase", "rm_punct", "rm_stops"]

        # Custom text field rect
        self._field_rect = pygame.Rect(8, chk_top + 82, _PANEL_W - 16, 22)
        # Lang toggle rect
        self._lang_rect = pygame.Rect(8, chk_top + 112, 60, 20)

        self._tooltip_lines: list[str] | None = None
        self._tooltip_panel_pos: tuple[int, int] = (0, 0)

    # ------------------------------------------------------------------
    def is_custom_active(self) -> bool:
        return self._custom_active

    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> bool:
        """Return True if the event was consumed."""
        if event.type == pygame.KEYDOWN and self._custom_active:
            if event.key == pygame.K_BACKSPACE:
                self._state.custom_text = self._state.custom_text[:-1]
                return True
            if event.unicode and len(self._state.custom_text) < _MAX_CUSTOM_LEN:
                self._state.custom_text += event.unicode
                return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            if event.pos[0] < _PANEL_W and event.pos[1] >= 0:
                self._open_tooltip(event.pos)
                return True
            return False

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False

        self._tooltip_lines = None
        pos = event.pos

        # Document rows
        for i, (_title, _, _lang) in enumerate(_PRESETS):
            row_rect = pygame.Rect(4, _DOCS_TOP + i * _DOC_ROW_H, _PANEL_W - 8, _DOC_ROW_H - 2)
            if row_rect.collidepoint(pos):
                self._state.selected_idx = i
                self._custom_active = False
                return True

        # "Wlasny" row
        wlasny_rect = pygame.Rect(
            4, _DOCS_TOP + len(_PRESETS) * _DOC_ROW_H, _PANEL_W - 8, _DOC_ROW_H - 2
        )
        if wlasny_rect.collidepoint(pos):
            self._state.selected_idx = len(_PRESETS)
            self._custom_active = True
            return True

        # Checkboxes: the box and its label both toggle the option
        for i in range(len(self._chk_rects)):
            if self._chk_row_rect(i).collidepoint(pos):
                setattr(
                    self._state, self._chk_flags[i], not getattr(self._state, self._chk_flags[i])
                )
                return True

        # Lang toggle (only in custom mode)
        if self._custom_active and self._lang_rect.collidepoint(pos):
            self._state.lang = "en" if self._state.lang == "pl" else "pl"
            return True

        return False

    # ------------------------------------------------------------------
    def _open_tooltip(self, pos: tuple[int, int]) -> None:
        # Document rows
        for i, (title, text, _lang) in enumerate(_PRESETS):
            row_rect = pygame.Rect(4, _DOCS_TOP + i * _DOC_ROW_H, _PANEL_W - 8, _DOC_ROW_H - 2)
            if row_rect.collidepoint(pos):
                words = text.split()[:6]
                snippet = " ".join(words) + ("…" if len(text.split()) > 6 else "")
                self._tooltip_lines = [
                    f"Dok: {title}",
                    "",
                    snippet,
                    "",
                    "LPM = wybierz ten dokument",
                ]
                self._tooltip_panel_pos = pos
                return
        # Wlasny row
        wi = len(_PRESETS)
        wlasny_rect = pygame.Rect(4, _DOCS_TOP + wi * _DOC_ROW_H, _PANEL_W - 8, _DOC_ROW_H - 2)
        if wlasny_rect.collidepoint(pos):
            self._tooltip_lines = [
                "Własny tekst",
                "",
                "Wpisz swój tekst i obserwuj",
                "jak zmienia się macierze",
                "BoW / TF / IDF / TF-IDF.",
            ]
            self._tooltip_panel_pos = pos
            return
        # Checkboxes
        _chk_explanations = [
            ["Małe litery", "", "Zamienia litery na małe.", "'Ala' i 'ala' to ten sam token."],
            ["Bez interpunkcji", "", "Usuwa kropki, przecinki.", "'słowo.' staje się 'słowo'."],
            ["Bez stop words", "", "Usuwa słowa bez wartości", "informacyjnej (i, w, z, ale…)."],
        ]
        for i in range(len(self._chk_rects)):
            if self._chk_row_rect(i).collidepoint(pos):
                self._tooltip_lines = _chk_explanations[i]
                self._tooltip_panel_pos = pos
                return
        # Lang toggle (only visible when custom active)
        if self._custom_active and self._lang_rect.collidepoint(pos):
            self._tooltip_lines = [
                "Język stop words",
                "",
                "PL = polski słownik słów",
                "EN = angielski słownik słów",
                "LPM = przełącz język",
            ]
            self._tooltip_panel_pos = pos
            return
        self._tooltip_lines = [
            "Panel korpusu",
            "",
            "Wybierz dokument z listy",
            "lub wpisz własny tekst.",
            "Opcje filtrują tokeny",
            "w całym potoku.",
        ]
        self._tooltip_panel_pos = pos

    def draw_tooltip(self, surface: pygame.Surface, pipe_h: int) -> None:
        if not self._tooltip_lines:
            return
        sx, sy = self._tooltip_panel_pos
        draw_tooltip(surface, (max(_PANEL_W + 4, sx + _PANEL_W), sy + pipe_h), self._tooltip_lines)

    # ------------------------------------------------------------------
    def _chk_row_rect(self, i: int) -> pygame.Rect:
        """The whole row of checkbox *i*: the box plus its label."""
        box = self._chk_rects[i]
        return pygame.Rect(box.x - 2, box.y - 4, _PANEL_W - 12, box.h + 8)

    def _custom_display(self, font: pygame.font.Font, max_w: int) -> str:
        """The custom text with a cursor; when too long, its end after a leading "…"."""
        shown = self._state.custom_text + "|"
        if font.size(shown)[0] <= max_w:
            return shown
        while shown and font.size("…" + shown)[0] > max_w:
            shown = shown[1:]
        return "…" + shown

    def draw(self, surface: pygame.Surface) -> None:
        height = surface.get_height()
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _PANEL_W, height))
        pygame.draw.line(surface, colors.LINE, (_PANEL_W - 1, 0), (_PANEL_W - 1, height))

        draw_eyebrow(surface, (10, 16), "Korpus")

        # Document rows
        docs = self._state.active_docs()
        font_row = get_font_px(_ROW_PX)
        for i, (title, _text, _lang) in enumerate(_PRESETS):
            y = _DOCS_TOP + i * _DOC_ROW_H
            row = pygame.Rect(4, y, _PANEL_W - 8, _DOC_ROW_H - 2)
            active = i == self._state.selected_idx and not self._custom_active
            if active:
                pygame.draw.rect(surface, colors.ACCENT_BG, row, border_radius=_ROW_RADIUS)
            lbl = font_row.render(title, True, colors.ACCENT_LIGHT if active else colors.TEXT_2)
            surface.blit(lbl, (12, row.centery - lbl.get_height() // 2))

        # "+ Własny" row
        wi = len(_PRESETS)
        row = pygame.Rect(4, _DOCS_TOP + wi * _DOC_ROW_H, _PANEL_W - 8, _DOC_ROW_H - 2)
        active_custom = self._custom_active
        pygame.draw.rect(
            surface,
            colors.ACCENT_BG if active_custom else colors.SURFACE,
            row,
            border_radius=_ROW_RADIUS,
        )
        pygame.draw.rect(surface, colors.LINE, row, 1, border_radius=_ROW_RADIUS)
        wlbl = font_row.render(
            "+ Własny", True, colors.ACCENT_LIGHT if active_custom else colors.TEXT_2
        )
        surface.blit(wlbl, (12, row.centery - wlbl.get_height() // 2))

        # Separator
        sep_y = _DOCS_TOP + (wi + 1) * _DOC_ROW_H + 8
        pygame.draw.line(surface, colors.LINE, (8, sep_y), (_PANEL_W - 8, sep_y))

        # Checkboxes
        font_small = get_font_px(_SMALL_PX)
        chk_vals = [self._state.lowercase, self._state.rm_punct, self._state.rm_stops]
        for i, rect in enumerate(self._chk_rects):
            draw_checkbox(surface, rect, chk_vals[i])
            clbl = font_small.render(
                self._chk_labels[i], True, colors.TEXT if chk_vals[i] else colors.TEXT_2
            )
            surface.blit(clbl, (rect.right + 8, rect.centery - clbl.get_height() // 2))

        # Custom text field + lang toggle
        if self._custom_active:
            field = self._field_rect
            pygame.draw.rect(surface, colors.SURFACE_2, field, border_radius=4)
            pygame.draw.rect(surface, colors.ACCENT_LIGHT, field, 1, border_radius=4)
            disp = self._custom_display(font_small, field.w - 2 * _FIELD_PAD)
            ts = font_small.render(disp, True, colors.TEXT)
            surface.blit(ts, (field.x + _FIELD_PAD, field.centery - ts.get_height() // 2))

            lang = self._lang_rect
            pygame.draw.rect(surface, colors.SURFACE, lang, border_radius=4)
            pygame.draw.rect(surface, colors.LINE, lang, 1, border_radius=4)
            ll = get_font_px(_SMALL_PX, "medium").render(
                self._state.lang.upper(), True, colors.ACCENT_LIGHT
            )
            surface.blit(ll, ll.get_rect(center=lang.center))

        # Live stat
        vocab_count = len(
            {
                t
                for _, text in docs
                for t in (text.lower().split() if self._state.lowercase else text.split())
            }
        )
        stat = font_small.render(f"Słownik: ~{vocab_count} tokenów", True, colors.TEXT_3)
        surface.blit(stat, (10, height - 24))
