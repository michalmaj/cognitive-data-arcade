# src/cognitive_data_arcade/games/eda/scene.py
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.display import CANVAS_SIZE
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.games.eda.simulator import simulate
from cognitive_data_arcade.games.eda.ui_controls import ControlPanel
from cognitive_data_arcade.games.eda.ui_results import ChartPanel, ResultsPanel
from cognitive_data_arcade.ui.widgets import KeyItem, draw_key_hints, draw_summary_panel

if TYPE_CHECKING:
    from cognitive_data_arcade.engine.i18n import Strings
    from cognitive_data_arcade.profile.manager import ProfileManager

_CANVAS_W, _CANVAS_H = CANVAS_SIZE
_PANEL_W, _PANEL_H = 680, 660
_OVERLAY_RECT = pygame.Rect((_CANVAS_W - _PANEL_W) // 2, 40, _PANEL_W, _PANEL_H)
_PANEL_RADIUS = 12
_PANEL_PAD = 18  # text inset from the panel's top and bottom
_HEADER_PX = 15
_BODY_PX = 14
_BLANK_H = 8
_FOOTER_Y_FROM_BOTTOM = 24  # centre of the footer key hints
_OVERLAY_ALPHA = 180

_LEGEND_LINES: list[tuple[str, bool]] = [
    ("Legenda suwaków", True),
    ("", False),
    ("Uczestnicy (N)", True),
    ("Liczba uczestników na warunek.", False),
    ("Większe N = bardziej stabilne wyniki.", False),
    ("Typowy zakres: 10–30 w lab, 100+ online.", False),
    ("", False),
    ("Bazowy RT (ms)", True),
    ("Średni czas reakcji w warunku 1 (bez efektu).", False),
    ("Typowo: 300–500 ms dla prostego RT.", False),
    ("Stroop / Flanker mogą być wolniejsze.", False),
    ("", False),
    ("Różnica efektu (ms)", True),
    ("O ile ms wolniejszy jest warunek 2 od warunku 1.", False),
    ("To jest efekt, który chcesz wykryć.", False),
    ("Mały efekt: < 20 ms. Duży: > 80 ms.", False),
    ("", False),
    ("Szum / SD (ms)", True),
    ("Odchylenie standardowe rozkładu RT.", False),
    ("Im większy szum względem efektu, tym trudniej", False),
    ("wykryć różnicę. Typowo: 60–120 ms w lab.", False),
    ("", False),
    ("Outliery (%)", True),
    ("Odsetek prób z „luką uwagową” (800–1500 ms).", False),
    ("Outliery zaburzają średnią i t-test.", False),
    ("Porównaj linię pełną / przerywaną na histogramie.", False),
]

_HELP_LINES: list[tuple[str, bool]] = [
    ("EDA Sandbox — pomoc", True),
    ("", False),
    ("Co to jest?", True),
    ("Wcielasz się w badacza projektującego eksperyment RT.", False),
    ("RT (czas reakcji) mierzy, jak szybko uczestnik", False),
    ("odpowiada na bodziec. Dwa warunki = dwa zestawy prób.", False),
    ("Cel: sprawdzić, czy warunki różnią się RT.", False),
    ("", False),
    ("Pętla badania:", True),
    ("1. Postaw hipotezę: wpisz próg różnicy (ms)", False),
    ("2. Ustaw parametry suwakami (N, efekt, szum…)", False),
    ("3. Kliknij „Generuj” lub naciśnij Enter", False),
    ("4. Sprawdź wyniki — potwierdzona czy obalona?", False),
    ("5. Zmodyfikuj parametry i powtórz.", False),
    ("", False),
    ("Histogramy — jak czytać?", True),
    ("Każdy histogram = rozkład RT w jednym warunku.", False),
    ("Oś X = czas reakcji (ms). Oś Y = liczba prób.", False),
    ("Szerokość histogramu = szum (SD).", False),
    ("Przesunięcie średnich = efekt.", False),
    ("Pełna linia = średnia z outlierami.", False),
    ("Przerywana linia = średnia bez outlierów.", False),
    ("Żółte słupki = outliery (800–1500 ms).", False),
    ("", False),
    ("Efekt vs. szum — kluczowa intuicja:", True),
    ("Cohen's d = efekt / szum.", False),
    ("d = 0.2: mały efekt (trudno wykryć).", False),
    ("d = 0.5: średni efekt.", False),
    ("d = 0.8: duży efekt (łatwo wykryć).", False),
    ("Jeśli szum = 80 ms i efekt = 40 ms, d = 0.5.", False),
    ("Zwiększ N, żeby wykryć mały efekt przy dużym szumie.", False),
    ("", False),
    ("t-statistic i p-value:", True),
    ("t = różnica średnich / błąd standardowy.", False),
    ("Większe |t| = grupy bardziej się różnią względem szumu.", False),
    ("p = prawdopodobieństwo takiego wyniku, gdy efekt = 0.", False),
    ("p < 0.05 = istotny statystycznie (konwencja APA).", False),
    ("Uwaga: p > 0.05 NIE znaczy „brak efektu”.", False),
    ("Może znaczyć: za mało uczestników (za małe N).", False),
    ("", False),
    ("Outliery i ich wpływ:", True),
    ("Outliery zaburzają średnią i zwiększają wariancję.", False),
    ("Jeden outlier 1500 ms może przesunąć średnią", False),
    ("o kilkadziesiąt ms przy N=10.", False),
    ("t-test na surowych danych uwzględnia outliery —", False),
    ("dlatego t jest mniej czuły, gdy outliery są obecne.", False),
    ("Porównaj linię pełną / przerywaną na histogramie.", False),
    ("", False),
    ("Praktyczne wskazówki:", True),
    ("- Zacznij od N=20, efekt=50, szum=80, outl=5%.", False),
    ("- Zwiększ N do 100: wyniki bardziej stabilne.", False),
    ("- Ustaw efekt=0: p powinno być losowe (fałszywe alarmy).", False),
    ("- Zwiększ outliery do 20%: obserwuj, co dzieje się", False),
    ("  z linią pełną vs przerywaną na histogramie.", False),
    ("", False),
    ("Klawisze:", True),
    ("Enter / klik „Generuj” — generuj nowe dane", False),
    ("Tab — następny suwak", False),
    ("← / → — zmień wartość suwaka", False),
    ("L — legenda suwaków", False),
    ("H — ta pomoc", False),
    ("Q — zakończ sesję i pokaż podsumowanie", False),
    ("Esc — menu pauzy", False),
]


def _line_height(text: str, is_header: bool) -> int:
    if not text:
        return _BLANK_H
    if is_header:
        return get_font_px(_HEADER_PX, "semibold").get_linesize() + 6
    return get_font_px(_BODY_PX).get_linesize() + 2


def _visible_count(lines: list[tuple[str, bool]], start: int) -> int:
    """How many lines from *start* fit in the overlay panel."""
    room = _OVERLAY_RECT.height - 2 * _PANEL_PAD
    used = count = 0
    for text, is_header in lines[max(0, start) :]:
        used += _line_height(text, is_header)
        if used > room:
            break
        count += 1
    return count


def _max_scroll(lines: list[tuple[str, bool]]) -> int:
    """The smallest scroll that brings the last line on screen."""
    start = 0
    while start + _visible_count(lines, start) < len(lines):
        start += 1
    return start


class EDAScene(Scene):
    def __init__(self, pm: ProfileManager | None = None, strings: Strings | None = None) -> None:
        self._pm = pm
        self._strings = strings
        self._generate_count: int = 0
        self._done: bool = False
        self._next: Scene | None = None
        self._controls = ControlPanel()
        self._charts = ChartPanel()
        self._results = ResultsPanel()
        self._show_legend: bool = False
        self._show_help: bool = False
        self._help_scroll: int = 0
        self._show_summary: bool = False
        self._summary_timer: float = 0.0
        self._session_start_ms: int = pygame.time.get_ticks()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._show_summary:
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self._summary_timer = 10_001
                self._done = True
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                self._show_summary = True
                self._summary_timer = 0.0
                return
            if event.key == pygame.K_l:
                self._show_legend = not self._show_legend
                if self._show_legend:
                    self._show_help = False
                return
            if event.key == pygame.K_h:
                self._show_help = not self._show_help
                if self._show_help:
                    self._show_legend = False
                    self._help_scroll = 0
                return

        if event.type == pygame.MOUSEWHEEL and self._show_help:
            max_scroll = _max_scroll(_HELP_LINES)
            self._help_scroll = max(0, min(max_scroll, self._help_scroll - event.y))
            return

        if self._show_legend or self._show_help:
            return

        action = self._controls.handle_event(event)
        if action == "generate":
            self._generate_count += 1
            params = self._controls.get_params()
            threshold = self._controls.get_hypothesis_threshold()
            result = simulate(**params)
            self._charts.update(result)
            self._results.update(result, threshold)

    def update(self, dt_ms: float) -> None:
        if self._show_summary:
            self._summary_timer += dt_ms
            if self._summary_timer >= 10_000:
                self._done = True
            return

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        self._controls.draw(surface)
        self._charts.draw(surface, x=360, y=55)
        self._results.draw(surface, x=360, y=310)
        if self._show_summary:
            pass  # the summary panel below covers everything
        elif self._show_legend:
            self._draw_overlay(surface, _LEGEND_LINES, scroll=0)
        elif self._show_help:
            self._draw_overlay(surface, _HELP_LINES, scroll=self._help_scroll)
        # After the overlays: their footer says how to close them, so it stays readable.
        self._draw_key_hints(surface)
        if self._show_summary:
            self._draw_summary(surface)

    def _footer_items(self) -> list[KeyItem]:
        if self._show_legend:
            return [("L", "zamknij legendę")]
        if self._show_help:
            return [("H", "zamknij pomoc"), ((), "przewijaj kółkiem myszy")]
        return [("L", "legenda"), ("H", "pomoc"), ("Q", "zakończ")]

    def _draw_key_hints(self, surface: pygame.Surface) -> None:
        center = (surface.get_width() // 2, surface.get_height() - _FOOTER_Y_FROM_BOTTOM)
        draw_key_hints(surface, center, self._footer_items())

    def _draw_overlay(
        self,
        surface: pygame.Surface,
        lines: list[tuple[str, bool]],
        scroll: int,
    ) -> None:
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill((*colors.CANVAS, _OVERLAY_ALPHA))
        surface.blit(dim, (0, 0))

        panel = _OVERLAY_RECT
        pygame.draw.rect(surface, colors.SURFACE, panel, border_radius=_PANEL_RADIUS)
        pygame.draw.rect(surface, colors.LINE, panel, 1, border_radius=_PANEL_RADIUS)

        font_hdr = get_font_px(_HEADER_PX, "semibold")
        font_body = get_font_px(_BODY_PX)
        shown = _visible_count(lines, scroll)
        y = panel.y + _PANEL_PAD
        for text, is_header in lines[scroll : scroll + shown]:
            if text:
                f = font_hdr if is_header else font_body
                color = colors.TEXT if is_header else colors.TEXT_2
                surface.blit(f.render(text, True, color), (panel.x + 20, y))
            y += _line_height(text, is_header)

        max_scroll = _max_scroll(lines)
        if max_scroll > 0:
            pct = scroll / max_scroll
            bar_x = panel.right - 10
            bar_y = panel.y + 10
            bar_h = panel.height - 20
            thumb_h = max(20, round(shown / len(lines) * bar_h))
            thumb_y = bar_y + round(pct * (bar_h - thumb_h))
            track = (bar_x, bar_y, 6, bar_h)
            pygame.draw.rect(surface, colors.SURFACE_2, track, border_radius=3)
            thumb = (bar_x, thumb_y, 6, thumb_h)
            pygame.draw.rect(surface, colors.TEXT_3, thumb, border_radius=3)

    def _draw_summary(self, surface: pygame.Surface) -> None:
        elapsed_s = (pygame.time.get_ticks() - self._session_start_ms) // 1000
        mins, secs = divmod(elapsed_s, 60)
        draw_summary_panel(
            surface,
            "EDA Sandbox — podsumowanie",
            [f"Czas sesji: {mins} min {secs} s", f"Symulacje: {self._generate_count}"],
            "Naciśnij dowolny klawisz lub kliknij",
        )

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        ap = min(100, 30 + self._generate_count * 5)
        session = SessionResult(
            task_name="eda_sandbox",
            participant_id=self._pm.load().device_uuid,  # type: ignore[union-attr]
            session_id="eda_session",
            total_trials=self._generate_count,
            correct_trials=self._generate_count,
            avg_reaction_time_ms=0.0,
            min_reaction_time_ms=0.0,
            max_reaction_time_ms=0.0,
            arcade_points_earned=ap,
            science_points_earned=0,
        )
        profile_before = self._pm.load()  # type: ignore[union-attr]
        badge_engine = BadgeEngine()
        new_badge_ids = badge_engine.evaluate(session, profile_before)
        self._pm.add_ap(session.arcade_points_earned)  # type: ignore[union-attr]
        for bid in new_badge_ids:
            self._pm.award_badge(bid)  # type: ignore[union-attr]
        profile_after = self._pm.load()  # type: ignore[union-attr]
        return SessionSummaryScene(
            session=session,
            new_badge_ids=new_badge_ids,
            profile_before=profile_before,
            profile_after=profile_after,
            strings=self._strings,  # type: ignore[arg-type]
            profile_manager=self._pm,  # type: ignore[arg-type]
        )

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        if self._done and self._next is None and self._pm is not None:
            self._next = self._build_next_scene()
        return self._next if self._done else None
