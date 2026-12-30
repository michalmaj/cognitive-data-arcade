"""Stage 0: the five games whose data the profile reads, and a way to play the missing ones."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.you_were_the_dataset.game_state import GameState
from cognitive_data_arcade.games.you_were_the_dataset.look import draw_stage_bar
from cognitive_data_arcade.games.you_were_the_dataset.profile_loader import (
    REQUIRED_GAMES,
    check_prerequisites,
)
from cognitive_data_arcade.ui.lab_panel import EYEBROW_GAP, draw_card, draw_key_value
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, button_row, draw_paragraph
from cognitive_data_arcade.ui.widgets import BUTTON_H, button_size, draw_button, draw_mark

_ADVANCE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
_PAD = 16
_X = COLUMN.x + _PAD
_RIGHT = COLUMN.right - _PAD
_ROW_H = 64
_ROW_GAP = 10
_MARK = 16
_PLAY = "Zagraj teraz"
_INTRO = "Aby zobaczyć swój kognitywny profil, potrzebujesz danych z tych gier:"
_ABOUT = (
    "Ta gra czyta dane z pięciu wcześniejszych gier. Gdy każda ma choć jedną sesję, "
    "zobaczysz swój profil."
)
_FOOTER = "Zagraj w brakujące gry, a lista zaktualizuje się."


class _GameLauncher(Scene):
    """Wraps an inner game chain; when the chain ends, returns a fresh PhasePrerequisiteScene."""

    def __init__(
        self,
        inner: Scene,
        state: GameState,
        game_factories: dict[str, Callable[[], Scene]],
        data_dir: Path,
    ) -> None:
        self._current = inner
        self._state = state
        self._factories = game_factories
        self._data_dir = data_dir
        self._chain_done = False

    def handle_event(self, event: pygame.event.Event) -> None:
        self._current.handle_event(event)

    def update(self, dt_ms: float = 0.0) -> None:
        self._current.update(dt_ms)
        if self._current.is_done():
            nxt = self._current.next_scene()
            if nxt is None:
                self._chain_done = True
            elif type(nxt).__name__ == "LessonMenuScene":
                # Inner game chain returned to menu — treat as complete.
                # Using name check to avoid circular import.
                self._chain_done = True
            else:
                self._current = nxt

    def draw(self, surface: pygame.Surface) -> None:
        self._current.draw(surface)

    def is_done(self) -> bool:
        return self._chain_done

    def next_scene(self) -> Scene | None:
        return PhasePrerequisiteScene(self._state, self._factories, self._data_dir)


def _intro_bottom() -> int:
    font = get_font_px(15)
    return CARD.y + _PAD + EYEBROW_GAP + font.get_height() + 16


def _row_rect(idx: int) -> pygame.Rect:
    y = _intro_bottom() + idx * (_ROW_H + _ROW_GAP)
    return pygame.Rect(CARD.x + _PAD, y, CARD.w - 2 * _PAD, _ROW_H)


def _play_rect(idx: int) -> pygame.Rect:
    row = _row_rect(idx)
    w, h = button_size(_PLAY)
    return pygame.Rect(row.right - 12 - w, row.centery - h // 2, w, h)


class PhasePrerequisiteScene(Scene):
    def __init__(
        self,
        state: GameState,
        game_factories: dict[str, Callable[[], Scene]],
        _data_dir: Path | None = None,
    ) -> None:
        self._state = state
        self._factories = game_factories
        self._data_dir = _data_dir
        self._statuses: dict[str, bool] = (
            check_prerequisites(self._data_dir) if self._data_dir else {}
        )
        self._all_done = bool(self._statuses) and all(self._statuses.values())
        self._done = False
        self._next: Scene | None = None

    def _continue_rect(self) -> pygame.Rect:
        y = COLUMN.bottom - _PAD - BUTTON_H
        return button_row([("Dalej", "Enter")], _RIGHT, y)[0]

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._done:
            return
        if event.type == pygame.KEYDOWN:
            # Hidden dev shortcut: Ctrl+D loads synthetic data
            if event.key == pygame.K_d and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import (
                    PhaseRevealScene,
                )
                from cognitive_data_arcade.games.you_were_the_dataset.synthetic_data import (
                    SYNTHETIC_PROFILE,
                )

                self._state.profile = SYNTHETIC_PROFILE
                self._next = PhaseRevealScene(self._state)
                self._done = True
                return
            if event.key in _ADVANCE_KEYS and self._all_done:
                self._advance_to_reveal()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._all_done and self._continue_rect().collidepoint(event.pos):
                self._advance_to_reveal()
                return
            for i, name in enumerate(REQUIRED_GAMES):
                if self._statuses.get(name, False) or name not in self._factories:
                    continue
                if _play_rect(i).collidepoint(event.pos):
                    inner = self._factories[name]()
                    assert self._data_dir is not None
                    self._next = _GameLauncher(inner, self._state, self._factories, self._data_dir)
                    self._done = True
                    return

    def _advance_to_reveal(self) -> None:
        from cognitive_data_arcade.games.you_were_the_dataset.phase_reveal import PhaseRevealScene

        self._next = PhaseRevealScene(self._state)
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        draw_stage_bar(surface, 0)
        self._draw_games(surface)
        self._draw_column(surface)

    def _draw_games(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, CARD, "Potrzebne dane · 5 gier")
        intro = get_font_px(15).render(_INTRO, True, colors.TEXT_2)
        surface.blit(intro, (CARD.x + _PAD, y))
        label_font = get_font_px(15, "medium")
        note_font = get_font_px(13)
        for i, (name, label) in enumerate(REQUIRED_GAMES.items()):
            rect = _row_rect(i)
            has_data = self._statuses.get(name, False)
            pygame.draw.rect(surface, colors.SURFACE_2, rect, border_radius=10)
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=10)
            mark = pygame.Rect(rect.x + 16, rect.centery - _MARK // 2, _MARK, _MARK)
            draw_mark(surface, mark, has_data)
            text = label_font.render(label, True, colors.TEXT)
            surface.blit(text, (mark.right + 14, rect.centery - text.get_height() // 2))
            if has_data:
                note = note_font.render("dane są", True, colors.TEXT_2)
                surface.blit(
                    note,
                    (rect.right - 16 - note.get_width(), rect.centery - note.get_height() // 2),
                )
            else:
                draw_button(surface, _play_rect(i).topleft, _PLAY, "secondary")

    def _draw_column(self, surface: pygame.Surface) -> None:
        y = draw_card(surface, COLUMN, "Twój profil")
        ready = sum(1 for name in REQUIRED_GAMES if self._statuses.get(name, False))
        value = draw_key_value(surface, (_X, y), f"{ready} / {len(REQUIRED_GAMES)}")
        caption = get_font_px(13).render("gier z danymi", True, colors.TEXT_2)
        surface.blit(caption, (value.right + 10, value.bottom - caption.get_height() - 6))
        y = draw_paragraph(surface, _ABOUT, (_X, value.bottom + 12), _RIGHT - _X) + 16
        if self._all_done:
            draw_button(surface, self._continue_rect().topleft, "Dalej", "primary", keycap="Enter")
        else:
            draw_paragraph(surface, _FOOTER, (_X, y), _RIGHT - _X, px=13, color=colors.TEXT_3)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
