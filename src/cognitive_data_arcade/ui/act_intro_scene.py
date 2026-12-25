"""ActIntroScene — full-screen narrative intro shown once per module/act."""

from __future__ import annotations

import pygame

from cognitive_data_arcade.data.act_content import ACT_INTROS
from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import (
    button_size,
    draw_button,
    draw_eyebrow,
    draw_key_hint,
    key_hint_size,
    wrap_text,
)

_PAD = 60
_BODY_W = 760
_BODY_PX = 17
_PARAGRAPH_GAP = 14
_FOOT_FROM_BOTTOM = 24  # gap between the footer button and the canvas edge


class ActIntroScene(Scene):
    """Full-screen intro card shown before the first game of a module/act."""

    def __init__(
        self,
        module_idx: int,
        pm: ProfileManager,
        strings: Strings,
        back_scene: Scene,
        confirm_scene: Scene | None = None,
    ) -> None:
        self._module_idx = module_idx
        self._pm = pm
        self._strings = strings
        self._back = back_scene
        self._confirm_target = confirm_scene if confirm_scene is not None else back_scene
        self._done = False
        self._next: Scene | None = None
        self._content = ACT_INTROS[module_idx]
        self._start_rect: pygame.Rect | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._confirm()
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self._next = self._back
            self._done = True
        elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
            self._confirm()

    def _confirm(self) -> None:
        self._pm.set_seen_act_intro(self._module_idx)
        self._next = self._confirm_target
        self._done = True

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        w, h = surface.get_size()
        pygame.draw.rect(surface, colors.ACCENT, (0, 0, w, 4))

        is_pl = self._strings.language == "pl"
        act = f"Akt {self._module_idx + 1} / 6" if is_pl else f"Act {self._module_idx + 1} / 6"
        draw_eyebrow(surface, (_PAD, 28), act, colors.ACCENT_LIGHT)

        title = self._content["title_pl" if is_pl else "title_en"]
        surface.blit(get_font_px(32, "semibold").render(title, True, colors.TEXT), (_PAD, 50))
        pygame.draw.line(surface, colors.LINE, (_PAD, 104), (w - _PAD, 104))

        body_font = get_font_px(_BODY_PX)
        y = 128
        for paragraph in self._content["text_pl" if is_pl else "text_en"].split("\n"):
            if not paragraph.strip():
                y += _PARAGRAPH_GAP
                continue
            for line in wrap_text(paragraph, body_font, _BODY_W):
                surface.blit(body_font.render(line, True, colors.TEXT_2), (_PAD, y))
                y += body_font.get_linesize() + 4

        self._draw_footer(surface, w, h)

    def _draw_footer(self, surface: pygame.Surface, w: int, h: int) -> None:
        s = self._strings
        bw, bh = button_size(s.howtoplay_start, s.howtoplay_start_key)
        pos = (w - _PAD - bw, h - _FOOT_FROM_BOTTOM - bh)
        start = draw_button(surface, pos, s.howtoplay_start, "primary", s.howtoplay_start_key)
        self._start_rect = start
        back = "wróć" if s.language == "pl" else "back"
        hint_h = key_hint_size(["Esc"], back)[1]
        draw_key_hint(surface, (_PAD, start.centery - hint_h // 2), ["Esc"], back)


def make_act_intro(
    pm: ProfileManager,
    module_idx: int,
    strings: Strings,
    back_scene: Scene,
) -> Scene:
    """Return ActIntroScene if module intro not yet seen, else back_scene directly."""
    if module_idx in pm.load().seen_act_intros:
        return back_scene
    return ActIntroScene(module_idx=module_idx, pm=pm, strings=strings, back_scene=back_scene)
