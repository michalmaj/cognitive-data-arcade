from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import MIN_LEGACY_PX, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.event_log_detective.scenarios import SCENARIOS
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.menu import LessonMenuScene
from cognitive_data_arcade.ui.widgets import draw_eyebrow, draw_key_hints

_TILE_W, _TILE_H = 190, 90
_TILE_GAP = 14  # four experiment tiles fit inside the 1024 px canvas
_TILE_RADIUS = 9
_SUBTITLE_MAX_PX = 15
_TILES_X = 188
_ROW1_Y = 180
_ROW2_Y = 360
_N_LEVELS = 3


def _tile_rect(col: int, row_y: int) -> pygame.Rect:
    return pygame.Rect(_TILES_X + col * (_TILE_W + _TILE_GAP), row_y, _TILE_W, _TILE_H)


def _fit_subtitle(text: str, max_w: int) -> tuple[pygame.font.Font, str]:
    """Largest font (down to 13 px) that fits *text* in *max_w*; then cut with an ellipsis."""
    font = get_font_px(MIN_LEGACY_PX, "semibold")
    for px in range(_SUBTITLE_MAX_PX, MIN_LEGACY_PX - 1, -1):
        font = get_font_px(px, "semibold")
        if font.size(text)[0] <= max_w:
            return font, text
    words = text.split()
    while len(words) > 1 and font.size(" ".join(words) + "…")[0] > max_w:
        words.pop()
    text = " ".join(words)
    while text and font.size(text + "…")[0] > max_w:  # a single word that is still too long
        text = text[:-1]
    return font, text + "…"


class EventLogLevelScene(Scene):
    def __init__(self, pm: ProfileManager, strings: Strings) -> None:
        self._pm = pm
        self._strings = strings
        self._exp_idx: int = 0
        self._diff_idx: int = 1
        self._active_row: int = 0
        self._hover_exp: int = -1
        self._hover_diff: int = -1
        self._done = False
        self._next: Scene | None = None
        self._font_title = get_font_px(24, "semibold")
        self._font_tile = get_font_px(16, "semibold")
        self._font_desc = get_font_px(13)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            pos = event.pos
            self._hover_exp = -1
            self._hover_diff = -1
            for i in range(len(SCENARIOS)):
                if _tile_rect(i, _ROW1_Y).collidepoint(pos):
                    self._hover_exp = i
            for i in range(_N_LEVELS):
                if _tile_rect(i, _ROW2_Y).collidepoint(pos):
                    self._hover_diff = i
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for i in range(len(SCENARIOS)):
                if _tile_rect(i, _ROW1_Y).collidepoint(pos):
                    self._exp_idx = i
                    self._active_row = 0
                    return
            for i in range(_N_LEVELS):
                if _tile_rect(i, _ROW2_Y).collidepoint(pos):
                    self._diff_idx = i
                    self._active_row = 1
                    return
            return
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            from cognitive_data_arcade.lessons.lesson_03 import REFLECTION
            from cognitive_data_arcade.ui.reflection_scene import ReflectionScene

            self._pm.complete_lesson(3)
            menu = LessonMenuScene(self._pm, self._strings)
            self._next = ReflectionScene(REFLECTION, self._strings, back_scene=menu)
            self._done = True
        elif event.key == pygame.K_UP:
            self._active_row = 0
        elif event.key == pygame.K_DOWN:
            self._active_row = 1
        elif event.key == pygame.K_LEFT:
            if self._active_row == 0:
                self._exp_idx = max(0, self._exp_idx - 1)
            else:
                self._diff_idx = max(0, self._diff_idx - 1)
        elif event.key == pygame.K_RIGHT:
            if self._active_row == 0:
                self._exp_idx = min(len(SCENARIOS) - 1, self._exp_idx + 1)
            else:
                self._diff_idx = min(_N_LEVELS - 1, self._diff_idx + 1)
        elif event.key == pygame.K_RETURN:
            self._launch()

    def _launch(self) -> None:
        from cognitive_data_arcade.engine.pause import PausableGame
        from cognitive_data_arcade.games.event_log_detective.game import EventLogDetectiveGame
        from cognitive_data_arcade.games.event_log_detective.info import get_game_info
        from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

        difficulties = ["easy", "medium", "hard"]
        scenario = SCENARIOS[self._exp_idx]
        difficulty = difficulties[self._diff_idx]
        pm, strings = self._pm, self._strings

        inner = EventLogDetectiveGame(scenario, difficulty, strings, pm)
        game_info = get_game_info(strings)
        restart_factory = lambda: EventLogLevelScene(pm, strings)
        pausable = PausableGame(inner, game_info, restart_factory, strings, pm)
        self._next = HowToPlayScene(
            game_info,
            strings,
            back_scene=pausable,
            esc_scene=EventLogLevelScene(pm, strings),
            lesson=3,
        )
        self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next if self._done else None

    def _draw_tile(
        self, surface: pygame.Surface, rect: pygame.Rect, selected: bool, hovered: bool
    ) -> None:
        if selected:
            pygame.draw.rect(surface, colors.ACCENT_BG, rect, border_radius=_TILE_RADIUS)
            pygame.draw.rect(surface, colors.ACCENT_LIGHT, rect, 2, border_radius=_TILE_RADIUS)
        else:
            fill = colors.SURFACE_2 if hovered else colors.SURFACE
            pygame.draw.rect(surface, fill, rect, border_radius=_TILE_RADIUS)
            pygame.draw.rect(surface, colors.LINE, rect, 1, border_radius=_TILE_RADIUS)

    def _blit_centred(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        text: str,
        color: tuple[int, int, int],
        cx: int,
        y: int,
    ) -> None:
        rendered = font.render(text, True, color)
        surface.blit(rendered, rendered.get_rect(midtop=(cx, y)))

    def _draw_row_label(self, surface: pygame.Surface, text: str, row_y: int) -> None:
        draw_eyebrow(surface, (24, row_y + _TILE_H // 2 - 7), text)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, h = surface.get_size()
        pl = self._strings.language == "pl"

        title = self._font_title.render("Event Log Detective", True, colors.TEXT)
        surface.blit(title, (_TILES_X, 72))

        self._draw_row_label(surface, "Eksperyment" if pl else "Experiment", _ROW1_Y)
        for i, scenario in enumerate(SCENARIOS):
            full_name = scenario.title_pl if pl else scenario.title_en
            # Split "Exp 3: Multi-site Clinical Study" into prefix + subtitle
            prefix, _, subtitle = full_name.partition(": ")
            n_decisions = len(scenario.decisions)
            desc = f"{n_decisions} decyzji" if pl else f"{n_decisions} decisions"
            rect = _tile_rect(i, _ROW1_Y)
            selected = i == self._exp_idx
            self._draw_tile(surface, rect, selected, i == self._hover_exp)
            text_color = colors.TEXT if selected else colors.TEXT_2
            old_clip = surface.get_clip()
            surface.set_clip(rect)
            self._blit_centred(
                surface, self._font_tile, prefix, text_color, rect.centerx, rect.y + 12
            )
            if subtitle:
                sub_font, sub_text = _fit_subtitle(subtitle, _TILE_W - 12)
                self._blit_centred(
                    surface, sub_font, sub_text, text_color, rect.centerx, rect.y + 37
                )
            self._blit_centred(
                surface, self._font_desc, desc, colors.TEXT_2, rect.centerx, rect.y + 63
            )
            surface.set_clip(old_clip)

        self._draw_row_label(surface, self._strings.picker_difficulty, _ROW2_Y)
        diff_names = [
            self._strings.level_easy,
            self._strings.level_medium,
            self._strings.level_hard,
        ]
        diff_colors = [colors.DONE, colors.PUZZLE, colors.ERROR]
        if pl:
            diff_descs = ["efekty wyboru", "wskazówka (H)", "bez pomocy"]
        else:
            diff_descs = ["see effects", "hint (H)", "no help"]
        for i, (name, desc) in enumerate(zip(diff_names, diff_descs, strict=True)):
            rect = _tile_rect(i, _ROW2_Y)
            self._draw_tile(surface, rect, i == self._diff_idx, i == self._hover_diff)
            self._blit_centred(
                surface, self._font_tile, name, diff_colors[i], rect.centerx, rect.y + 22
            )
            self._blit_centred(
                surface, self._font_desc, desc, colors.TEXT_2, rect.centerx, rect.y + 52
            )

        # Active-row indicator
        active_row_y = _ROW1_Y if self._active_row == 0 else _ROW2_Y
        pygame.draw.rect(surface, colors.ACCENT, (_TILES_X - 12, active_row_y + 35, 3, 20))

        draw_key_hints(surface, (w // 2, h - 40), self._strings.level_key_hints)
