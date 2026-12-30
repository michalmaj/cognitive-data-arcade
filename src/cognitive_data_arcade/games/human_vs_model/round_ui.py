"""Drawing shared by the three round phases (classify, detect, complete).

Each round screen is split in half: the player ("Ty") on the left and the
model ("AI") on the right, under the shared round bar that counts the session's
9 rounds across the three tasks.
"""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.games.human_vs_model.session import ROUND_OFFSET, TOTAL_ROUNDS
from cognitive_data_arcade.ui.round_bar import BAR_H, draw_round_bar
from cognitive_data_arcade.ui.widgets import (
    KEYCAP_H,
    draw_eyebrow,
    draw_key_hint,
    draw_mark,
    wrap_text,
)

RGB = tuple[int, int, int]

W, H = 1024, 768
TOP_H = BAR_H
MID = 512
EDGE = 16
TASK_LABEL_Y = TOP_H + 40
TEXT_Y = TOP_H + 64

# Keys that move on from a revealed round.
NEXT_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

_LEVEL_PX = 13
_LEVEL_GAP = 12
_TEXT_PX = 16
_TEXT_STEP = 4
_OPTION_PX = 15
_HINT_PX = 13
_GAIN_PX = 20
_AI_PX = 16
_VERDICT_PX = 14
_BEAT_PX = 15
_EXPLAIN_PX = 14
_WAIT_MARK_PX = 24
_WAIT_PX = 14
_RADIUS = 6
_MARK = 14
_MARK_INSET = 12


def draw_bar(
    surface: pygame.Surface, task: str, task_label: str, round_idx: int, score: int
) -> None:
    """The round bar for round *round_idx* of *task*, numbered across the whole session."""
    n = ROUND_OFFSET[task] + round_idx
    title = f"Runda {n + 1} / {TOTAL_ROUNDS} · {task_label}"
    draw_round_bar(surface, title, n, TOTAL_ROUNDS, score)


def draw_halves(surface: pygame.Surface, task_label: str, level: tuple[str, RGB]) -> None:
    """CANVAS halves split by a LINE, the "Ty" / "AI" eyebrows, the task label and its level."""
    pygame.draw.line(surface, colors.LINE, (MID, TOP_H), (MID, H))
    for x0, x1, label in ((0, MID, "Ty"), (MID, W, "AI")):
        draw_eyebrow(surface, (x0 + EDGE, TOP_H + 10), label)
        pygame.draw.line(surface, colors.LINE, (x0, TOP_H + 30), (x1, TOP_H + 30))
    eyebrow = draw_eyebrow(surface, (EDGE, TASK_LABEL_Y), task_label)
    name, colour = level
    rendered = get_font_px(_LEVEL_PX, "medium").render(name, True, colour)
    surface.blit(
        rendered, (eyebrow.right + _LEVEL_GAP, eyebrow.centery - rendered.get_height() // 2)
    )


def draw_text_block(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    max_w: int,
    px: int = _TEXT_PX,
    colour: RGB = colors.TEXT,
) -> int:
    """Wrap *text* to *max_w* and draw it from *pos*; returns the y after the last line."""
    font = get_font_px(px)
    x, y = pos
    for line in wrap_text(text, font, max_w):
        surface.blit(font.render(line, True, colour), (x, y))
        y += font.get_height() + _TEXT_STEP
    return y


def draw_option(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    state: str,
    selected: bool,
    correct: bool,
    *,
    answer: bool = False,
) -> None:
    """An answer button in the "task", "ai_thinking" or "reveal" state.

    On reveal the pick gets a check or a cross, and the right *answer* a check.
    """
    bg, border, width, fg = colors.SURFACE, colors.LINE, 1, colors.TEXT
    if state == "ai_thinking":
        if selected:
            bg, border = colors.ACCENT_BG, colors.ACCENT_LIGHT
        else:
            fg = colors.TEXT_3
    elif state == "reveal":
        if selected:
            border, width = (colors.DONE if correct else colors.ERROR), 2
        elif not answer:
            fg = colors.TEXT_3
    pygame.draw.rect(surface, bg, rect, border_radius=_RADIUS)
    pygame.draw.rect(surface, border, rect, width, border_radius=_RADIUS)
    lbl = get_font_px(_OPTION_PX).render(label, True, fg)
    surface.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))
    if state == "reveal" and (selected or answer):
        mark = pygame.Rect(
            rect.right - _MARK_INSET - _MARK, rect.centery - _MARK // 2, _MARK, _MARK
        )
        draw_mark(surface, mark, correct if selected else True)


def draw_player_footer(surface: pygame.Surface, state: str, round_score: int, gain_y: int) -> None:
    """The click hint while answering; the points won and the Space hint on reveal."""
    if state == "task":
        hint = get_font_px(_HINT_PX).render("Kliknij odpowiedź", True, colors.TEXT_3)
        surface.blit(hint, (EDGE, H - EDGE - hint.get_height()))
    elif state == "reveal":
        if round_score > 0:
            gain = get_font_px(_GAIN_PX, "semibold").render(
                f"+{round_score} pkt", True, colors.DONE
            )
            surface.blit(gain, (EDGE, gain_y))
        draw_key_hint(surface, (EDGE, H - EDGE - KEYCAP_H), ["Enter"], "następna runda")


def _centred(surface: pygame.Surface, rendered: pygame.Surface, y: int) -> None:
    surface.blit(rendered, (MID + MID // 2 - rendered.get_width() // 2, y))


def draw_ai_waiting(surface: pygame.Surface) -> None:
    _centred(surface, get_font_px(_WAIT_MARK_PX).render("?", True, colors.TEXT_3), H // 2 - 30)
    _centred(surface, get_font_px(_WAIT_PX).render("AI czeka…", True, colors.TEXT_3), H // 2 + 10)


def draw_ai_thinking(surface: pygame.Surface, dots: str) -> None:
    font = get_font_px(_AI_PX)
    # Anchor on the widest label so the text does not shift as the dots grow.
    x = MID + MID // 2 - font.size("AI analizuje...")[0] // 2
    surface.blit(font.render(f"AI analizuje{dots}", True, colors.ACCENT_LIGHT), (x, H // 2 - 16))


def draw_ai_reveal(
    surface: pygame.Surface,
    answer: str,
    ai_correct: bool,
    verdict: str,
    beat_bonus: int | None,
    explanation: str,
) -> None:
    """The model's answer and verdict, the beat-the-AI line and the explanation."""
    colour = colors.DONE if ai_correct else colors.ERROR
    _centred(
        surface, get_font_px(_AI_PX, "medium").render(f"AI: {answer}", True, colour), TOP_H + 60
    )
    _centred(surface, get_font_px(_VERDICT_PX).render(f"({verdict})", True, colour), TOP_H + 86)
    if beat_bonus is not None:
        beat = get_font_px(_BEAT_PX, "medium").render(
            f"Pokonano AI! +{beat_bonus} pkt bonusu", True, colors.ACCENT_LIGHT
        )
        _centred(surface, beat, TOP_H + 116)
    draw_text_block(
        surface, explanation, (MID + EDGE, TOP_H + 160), MID - 2 * EDGE, _EXPLAIN_PX, colors.TEXT_2
    )
