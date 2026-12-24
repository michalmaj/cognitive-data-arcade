from __future__ import annotations

import random

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.ui.widgets import button_size, draw_button, wrap_text

_W, _H = 1024, 768
_TOP_H = 44
_BAR_PX = 16
_TITLE_PX = 28
_SCORE_PX = 18
_BEAT_PX = 16
_AHA_PX = 15
_AHA_W = 700
_AHA_STEP = 24
_BUTTONS_Y = 470
_BUTTON_GAP = 12
_PLAY_LABEL = "Zagraj ponownie"
_MENU_LABEL = "Menu"
_MENU_KEY = "Esc"

_AHA_INSIGHTS = [
    "AI najczęściej myli się na negacji — 'nie był zły' to dla modelu chaos.",
    "Detekcja tekstu AI jest trudna nawet dla modeli — formalizm to nie dowód.",
    "Uzupełnianie zdań ujawnia, że AI wybiera 'bezpieczne' zakończenia, nie naturalne.",
]


class PhaseResultScene(Scene):
    def __init__(self, session_score: int, beat_ai_count: int, pm=None, strings=None) -> None:
        self._session_score = session_score
        self._beat_ai_count = beat_ai_count
        self._pm = pm
        self._strings = strings
        self._done = False
        self._next: Scene | None = None
        self._aha = random.choice(_AHA_INSIGHTS)

        if session_score >= 200:
            self._stars = 3
        elif session_score >= 120:
            self._stars = 2
        else:
            self._stars = 1

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if not self._done and self._pm is not None:
                    self._next = self._build_next_scene()
                self._done = True
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            play, menu = self._button_rects()
            if play.collidepoint(event.pos):
                from cognitive_data_arcade.games.human_vs_model.phase_intro import PhaseIntroScene

                self._next = PhaseIntroScene()
                self._done = True
            elif menu.collidepoint(event.pos):
                if not self._done and self._pm is not None:
                    self._next = self._build_next_scene()
                else:
                    self._next = None
                self._done = True

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, self._session_score // 3)
        session = SessionResult(
            task_name="human_vs_model",
            participant_id=self._pm.load().device_uuid,
            session_id="hvm_session",
            total_trials=8,
            correct_trials=min(8, self._beat_ai_count),
            avg_reaction_time_ms=0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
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
        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badge_ids,
            profile_before=profile_before,
            profile_after=profile_after,
            strings=self._strings,
            profile_manager=self._pm,
        )

    def update(self, dt_ms: float = 0.0) -> None:
        pass

    def _button_rects(self) -> tuple[pygame.Rect, pygame.Rect]:
        """The "Zagraj ponownie" and "Menu" buttons, side by side and centred."""
        play = pygame.Rect((0, _BUTTONS_Y), button_size(_PLAY_LABEL))
        menu = pygame.Rect((0, _BUTTONS_Y), button_size(_MENU_LABEL, _MENU_KEY))
        play.x = _W // 2 - (play.w + _BUTTON_GAP + menu.w) // 2
        menu.x = play.right + _BUTTON_GAP
        return play, menu

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._draw_top_bar(surface)
        self._draw_content(surface)
        self._draw_buttons(surface)

    def _draw_top_bar(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _W, _TOP_H))
        pygame.draw.line(surface, colors.LINE, (0, _TOP_H - 1), (_W, _TOP_H - 1))
        label = get_font_px(_BAR_PX, "semibold").render("Wyniki", True, colors.TEXT)
        surface.blit(label, (_W // 2 - label.get_width() // 2, (_TOP_H - label.get_height()) // 2))

    def _draw_content(self, surface: pygame.Surface) -> None:
        def centred(rendered: pygame.Surface, y: int) -> None:
            surface.blit(rendered, (_W // 2 - rendered.get_width() // 2, y))

        centred(get_font_px(_TITLE_PX, "semibold").render("Koniec gry", True, colors.TEXT), 100)
        score = f"Wynik: {self._session_score} / 270 pkt"
        centred(get_font_px(_SCORE_PX).render(score, True, colors.TEXT), 160)
        beat = f"Wygrane z AI: {self._beat_ai_count} z 8"
        centred(get_font_px(_BEAT_PX).render(beat, True, colors.TEXT_2), 196)

        star_y = 250
        for i in range(3):
            filled = i < self._stars
            colour = colors.PUZZLE if filled else colors.KEYCAP_BORDER
            cx = _W // 2 - 40 + i * 40
            pygame.draw.circle(surface, colour, (cx, star_y), 14, 0 if filled else 2)

        aha_font = get_font_px(_AHA_PX)
        y = 310
        for line in wrap_text(self._aha, aha_font, _AHA_W):
            centred(aha_font.render(line, True, colors.TEXT_2), y)
            y += _AHA_STEP

    def _draw_buttons(self, surface: pygame.Surface) -> None:
        play, menu = self._button_rects()
        draw_button(surface, play.topleft, _PLAY_LABEL, "primary")
        draw_button(surface, menu.topleft, _MENU_LABEL, "secondary", _MENU_KEY)

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next
