"""The bar, the tokens and the choice card The Architect's Trial's screens share."""

from __future__ import annotations

from typing import NamedTuple

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA
from cognitive_data_arcade.games.architects_trial.game_state import GameState
from cognitive_data_arcade.ui.lab_panel import draw_stat_row
from cognitive_data_arcade.ui.round_bar import CARD, COLUMN, button_row, draw_round_bar
from cognitive_data_arcade.ui.widgets import (
    BUTTON_H,
    draw_button,
    draw_keycap,
    draw_mark,
    draw_mini_bar,
    wrap_text,
)

TITLE = "The Architect's Trial"
ACT_NAMES = ("Dane", "Model", "Sukces", "Konsekwencje", "Trybunał")
TOTAL_ACTS = len(ACT_NAMES)
PICKER_TITLE = f"{TITLE} — wybór projektu"
SESSION_TITLE = f"{TITLE} — wyniki sesji"


class Domain(NamedTuple):
    key: str
    name: str
    description: str


DOMAINS = (
    Domain(
        "social", "Opieka społeczna", "Oceniasz ryzyko dla dzieci na podstawie danych miejskich."
    ),
    Domain("hiring", "Rekrutacja AI", "Selekcjonujesz CV na stanowiska w magistracie."),
    Domain("triage", "Triage SOR", "Priorytyzujesz pacjentów na szpitalnym oddziale ratunkowym."),
)
DOMAIN_NAMES = {d.key: d.name for d in DOMAINS}

# (state attribute prefix, Polish name)
CRITERIA = (
    ("fairness", "Sprawiedliwość"),
    ("compliance", "Zgodność"),
    ("effectiveness", "Skuteczność"),
)
CRITERION_NAMES = dict(CRITERIA)

# A card note judges its decision: green helps, orange is a risk, red harms.
NOTE_COLORS = {"green": colors.DONE, "orange": colors.PUZZLE, "red": colors.ERROR}
# Each verdict's word colour and mark (a check or a cross).
VERDICT_STYLE = {
    "ZATWIERDZONY": (colors.DONE, True),
    "ZATWIERDZONY Z ZALECENIAMI": (colors.ACCENT_LIGHT, True),
    "ZAWIESZONY": (colors.PUZZLE, False),
    "ODRZUCONY": (colors.ERROR, False),
}

PAD = 16
CARD_X = CARD.x + PAD
CARD_W = CARD.w - 2 * PAD
X = COLUMN.x + PAD
RIGHT = COLUMN.right - PAD
COL_W = RIGHT - X
SECTION_GAP = 24

_CHOICE_RADIUS = 10
_CHOICE_PAD = 14
_LABEL_PX = 16
_BODY_PX = 14
_NOTE_PX = 13
_NOTE_DOT = 4
_MARK = 26
_BAR_GAP = 6
_BAR_H = 8
_ROW_GAP = 14


def act_title(act: int, suffix: str = "") -> str:
    """ "Akt 2 / 5 · Model", with *suffix* such as " — wynik"."""
    return f"Akt {act} / {TOTAL_ACTS} · {ACT_NAMES[act - 1]}{suffix}"


def draw_act_bar(surface: pygame.Surface, act: int, suffix: str = "") -> None:
    """The bar of act *act* (1-based): one dot per act, no score."""
    draw_round_bar(surface, act_title(act, suffix), act - 1, TOTAL_ACTS, None)


def draw_picker_bar(surface: pygame.Surface) -> None:
    draw_round_bar(surface, PICKER_TITLE, -1, TOTAL_ACTS, None)


def draw_session_bar(surface: pygame.Surface) -> None:
    draw_round_bar(surface, SESSION_TITLE, TOTAL_ACTS - 1, TOTAL_ACTS, None, finished=True)


def draw_choice(
    surface: pygame.Surface,
    rect: pygame.Rect,
    keycap: str,
    label: str,
    body: str,
    *,
    selected: bool,
    note: str = "",
    note_color: str = "",
) -> None:
    """A choice card: keycap and label, the wrapped body, and the note in its token."""
    fill = colors.ACCENT_BG if selected else colors.SURFACE_2
    border = colors.ACCENT_BORDER if selected else colors.LINE
    pygame.draw.rect(surface, fill, rect, border_radius=_CHOICE_RADIUS)
    pygame.draw.rect(surface, border, rect, 2 if selected else 1, border_radius=_CHOICE_RADIUS)
    x = rect.x + _CHOICE_PAD
    w = rect.w - 2 * _CHOICE_PAD
    cap = draw_keycap(surface, (x, rect.y + _CHOICE_PAD), keycap)
    label_font = get_font_px(_LABEL_PX, "semibold")
    rendered = label_font.render(label, True, colors.TEXT)
    surface.blit(rendered, (cap.right + 10, cap.centery - rendered.get_height() // 2))
    y = max(cap.bottom, cap.centery + rendered.get_height() // 2) + 8
    body_font = get_font_px(_BODY_PX)
    for line in wrap_text(body, body_font, w):
        y = surface.blit(body_font.render(line, True, colors.TEXT_2), (x, y)).bottom
    if note:
        token = NOTE_COLORS.get(note_color, colors.TEXT_3)
        note_font = get_font_px(_NOTE_PX, "medium")
        rendered = note_font.render(note, True, token)
        ny = rect.bottom - _CHOICE_PAD - rendered.get_height()
        nx = x
        if note_color in NOTE_COLORS:
            center = (x + _NOTE_DOT, ny + rendered.get_height() // 2)
            pygame.draw.circle(surface, token, center, _NOTE_DOT)
            nx += 2 * _NOTE_DOT + 8
        surface.blit(rendered, (nx, ny))


def draw_verdict(surface: pygame.Surface, pos: tuple[int, int], verdict: str, px: int) -> int:
    """The verdict word in its token after its mark; returns the y under it."""
    color, ok = VERDICT_STYLE.get(verdict, (colors.TEXT, False))
    x, y = pos
    rendered = get_font_px(px, "semibold").render(verdict, True, color)
    size = min(_MARK, rendered.get_height())
    draw_mark(surface, pygame.Rect(x, y + (rendered.get_height() - size) // 2, size, size), ok)
    return surface.blit(rendered, (x + size + 12, y)).bottom


def text(
    surface: pygame.Surface,
    pos: tuple[int, int],
    value: str,
    px: int,
    color: colors.RGB = colors.TEXT,
    weight: str = "regular",
) -> int:
    """One line of text at *pos*; returns the y under it."""
    rendered = get_font_px(px, weight).render(value, True, color)
    return surface.blit(rendered, pos).bottom


def column_button_rect(label: str) -> pygame.Rect:
    """The column's one primary button, at its bottom right."""
    return button_row([(label, "Enter")], RIGHT, COLUMN.bottom - PAD - BUTTON_H)[0]


def draw_column_button(surface: pygame.Surface, label: str, *, enabled: bool) -> None:
    kind = "primary" if enabled else "disabled"
    draw_button(surface, column_button_rect(label).topleft, label, kind, keycap="Enter")


def decision_label(domain: str, act: int, key: str) -> str:
    """The label of the decision *key* made in act *act*."""
    for card in DOMAIN_DATA[domain][f"act{act}_cards"]:
        if card.key == key:
            return card.label
    return key


def draw_criteria(surface: pygame.Surface, x: int, right: int, y: int, state: GameState) -> int:
    """The three criterion scores as stat rows over bars; returns the y under them."""
    for attr, name in CRITERIA:
        score = getattr(state, f"{attr}_score")
        row = draw_stat_row(surface, x, right, y, name, f"{score} / 100")
        bar = pygame.Rect(x, row.bottom + _BAR_GAP, right - x, _BAR_H)
        draw_mini_bar(surface, bar, score / 100, colors.ACCENT_LIGHT)
        y = bar.bottom + _ROW_GAP
    return y
