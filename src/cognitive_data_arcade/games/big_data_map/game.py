from __future__ import annotations

import math
from collections.abc import Callable

import pygame

from cognitive_data_arcade.engine import audio, colors
from cognitive_data_arcade.engine.colors import mix, readable_on
from cognitive_data_arcade.engine.fonts import fit_text, get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.profile.manager import ProfileManager
from cognitive_data_arcade.ui.widgets import (
    draw_key_hints,
    draw_summary_panel,
    key_hints_size,
    wrap_text,
)

from .concept_data import (
    CONCEPT_EDGES,
    CONCEPT_NODES,
    DISPLAY_NUM,
    MODULE_COLORS,
    LessonNode,
    get_connected,
    module_name,
)

_W, _H = 1024, 768
_TITLE_H = 40
_INFO_H = 60
_CX = _W // 2
_CY = _TITLE_H + (_H - _TITLE_H - _INFO_H) // 2  # = 374

_MAP_AREA = pygame.Rect(0, _TITLE_H, _W, _H - _TITLE_H - _INFO_H)

_R_MODULE = 190  # radius for module name labels
_R_NODE = 270  # radius for lesson nodes
_NODE_R = 22  # node circle radius
_MODULE_ARC = 60  # degrees per module
_ARC_MARGIN = 5  # degrees gap at each end

_ZOOM_MIN = 0.5
_ZOOM_MAX = 2.5
_ZOOM_STEP = 1.12
_LABEL_ZOOM_THRESHOLD = 1.3  # show all name labels at this zoom

_FILL_DIM = 0.6  # node fill: the module hue mixed this far toward CANVAS
_FILL_LIT = 0.35  # hovered / selected node fill
_RING_GAP = 2  # px between a selected node and its outer ring
_RING_W = 2

_MODULE_LABEL_W = 120  # module names wider than this wrap
_MODULE_LABEL_CLEAR = 8  # px kept between a module label and any node
_MODULE_LABEL_STEP = 4  # px a colliding module label moves toward the centre
_MODULE_LABEL_MIN_R = 40

_TITLE_PX = 20
_NUM_PX = 13
_NODE_PX = 13
_MODULE_PX = 14
_INFO_PX = 15
_INFO_PAD = 8
_LABEL_GAP = 8  # px between circle edge and nearest label edge
_LABEL_SIDE_UX = 0.3  # |ux| above this: the label aligns to its side of the ring

_DOUBLE_CLICK_MS = 500


def _deg2rad(deg: float) -> float:
    return math.radians(deg)


def _polar(cx: int, cy: int, r: float, deg: float) -> tuple[int, int]:
    """Polar coords (degrees, 0=top, clockwise) -> screen xy."""
    rad = _deg2rad(deg - 90)
    return (cx + int(r * math.cos(rad)), cy + int(r * math.sin(rad)))


def _compute_positions() -> dict[int, tuple[int, int]]:
    """Returns {lesson_num: (x, y)} for all nodes at zoom=1."""
    positions: dict[int, tuple[int, int]] = {}
    by_module: dict[int, list[LessonNode]] = {}
    for node in CONCEPT_NODES:
        by_module.setdefault(node.module, []).append(node)

    for mod_idx, (_mod_num, nodes) in enumerate(sorted(by_module.items())):
        arc_start = mod_idx * _MODULE_ARC
        usable_start = arc_start + _ARC_MARGIN
        usable_end = arc_start + _MODULE_ARC - _ARC_MARGIN
        n = len(nodes)
        if n == 1:
            angles = [(usable_start + usable_end) / 2]
        else:
            step = (usable_end - usable_start) / (n - 1)
            angles = [usable_start + i * step for i in range(n)]
        for node, angle in zip(nodes, angles):
            positions[node.lesson_num] = _polar(_CX, _CY, _R_NODE, angle)
    return positions


def _place_label(
    surfs: list[pygame.Surface], ax: int, top: int, line_h: int, align: str
) -> list[tuple[pygame.Surface, pygame.Rect]]:
    """Rects for the lines of a node label aligned left/right/center on anchor x *ax*."""
    placed = []
    for i, surf in enumerate(surfs):
        w = surf.get_width()
        rx = ax if align == "left" else ax - w if align == "right" else ax - w // 2
        placed.append((surf, pygame.Rect(rx, top + i * line_h, w, surf.get_height())))
    return placed


def _block(placed: list[tuple[pygame.Surface, pygame.Rect]]) -> pygame.Rect:
    return placed[0][1].unionall([rect for _, rect in placed[1:]])


class BigDataMapGame(Scene):
    def __init__(
        self,
        strings: Strings,
        profile_manager: ProfileManager,
        concept_detail_factory: Callable[[int], Scene] | None = None,
    ) -> None:
        self._strings = strings
        self._pm = profile_manager
        self._concept_detail_factory = concept_detail_factory
        self._done = False
        self._next: Scene | None = None
        self._nodes_visited: set[int] = set()
        self._show_summary: bool = False
        self._summary_timer: float = 0.0
        self._session_start_ms: int = pygame.time.get_ticks()

        self._positions = _compute_positions()  # {lesson_num: (x,y)} at zoom=1
        self._zoom: float = 1.0

        self._hovered: int | None = None
        self._selected: int | None = None
        self._connected_nums: set[int] = set()

        # Double-click tracking
        self._last_click_num: int | None = None
        self._last_click_time: int = 0

        self._font_title = get_font_px(_TITLE_PX, "semibold")
        self._font_num = get_font_px(_NUM_PX, "medium")  # lesson number inside circle
        self._font_node = get_font_px(_NODE_PX)  # name label outside circle
        self._font_module = get_font_px(_MODULE_PX, "medium")
        self._font_info = get_font_px(_INFO_PX)

        # Kept for test compatibility (hit rects at zoom=1)
        self._node_by_pos: list[tuple[pygame.Rect, LessonNode]] = []
        for node in CONCEPT_NODES:
            x, y = self._positions[node.lesson_num]
            rect = pygame.Rect(x - _NODE_R, y - _NODE_R, _NODE_R * 2, _NODE_R * 2)
            self._node_by_pos.append((rect, node))

        self._node_map: dict[int, LessonNode] = {n.lesson_num: n for n in CONCEPT_NODES}
        self._nav_order = [n.lesson_num for n in CONCEPT_NODES]
        self._nav_idx = 0
        self._selected = self._nav_order[0]
        self._compute_connected()

        self._lang = getattr(strings, "language", "pl")
        # Module labels: lines and block centre at zoom 1, placed clear of the nodes.
        self._module_labels = self._layout_module_labels()
        self._module_label_rects: list[pygame.Rect] = []

    # --- helpers ---

    def _module_line_h(self) -> int:
        return self._font_module.get_linesize() + 1

    def _layout_module_labels(self) -> list[tuple[int, list[str], tuple[int, int]]]:
        """Each module's label lines and the centre of its block at zoom 1.

        A label starts at radius _R_MODULE on its arc's middle and moves toward the
        centre until it keeps _MODULE_LABEL_CLEAR px from every node and other label.
        """
        nodes = [
            rect.inflate(2 * _MODULE_LABEL_CLEAR, 2 * _MODULE_LABEL_CLEAR)
            for rect, _ in self._node_by_pos
        ]
        line_h = self._module_line_h()
        placed: list[pygame.Rect] = []
        layout: list[tuple[int, list[str], tuple[int, int]]] = []
        for mod_idx, mod_num in enumerate(sorted(MODULE_COLORS)):
            lines = wrap_text(module_name(mod_num, self._lang), self._font_module, _MODULE_LABEL_W)
            w = max(self._font_module.size(line)[0] for line in lines)
            arc_mid = mod_idx * _MODULE_ARC + _MODULE_ARC / 2
            r = _R_MODULE
            while True:
                cx, cy = _polar(_CX, _CY, r, arc_mid)
                block = pygame.Rect(0, 0, w, line_h * len(lines))
                block.center = (cx, cy)
                clear = block.collidelist(nodes) == -1 and block.collidelist(placed) == -1
                if clear or r <= _MODULE_LABEL_MIN_R:
                    break
                r -= _MODULE_LABEL_STEP
            placed.append(block)
            layout.append((mod_num, lines, (cx, cy)))
        return layout

    def _compute_connected(self) -> None:
        if self._selected is None:
            self._connected_nums = set()
            return
        self._connected_nums = {n.lesson_num for n, _, _ in get_connected(self._selected)}

    def _spos(self, lesson_num: int) -> tuple[int, int]:
        """Screen position at current zoom (always around canvas centre _CX,_CY)."""
        bx, by = self._positions[lesson_num]
        return (
            int(_CX + (bx - _CX) * self._zoom),
            int(_CY + (by - _CY) * self._zoom),
        )

    def _spos_base(self, bx: int, by: int) -> tuple[int, int]:
        return (
            int(_CX + (bx - _CX) * self._zoom),
            int(_CY + (by - _CY) * self._zoom),
        )

    def _sr(self) -> int:
        return max(10, int(_NODE_R * self._zoom))

    def _hit_node(self, screen_pos: tuple[int, int]) -> int | None:
        if not _MAP_AREA.collidepoint(screen_pos):
            return None
        sr = self._sr()
        px, py = screen_pos
        for node in CONCEPT_NODES:
            sx, sy = self._spos(node.lesson_num)
            if (px - sx) ** 2 + (py - sy) ** 2 <= sr * sr:
                return node.lesson_num
        return None

    def _navigate_to(self, lesson_num: int) -> None:
        if self._concept_detail_factory is not None:
            audio.play_sfx("navigate")
            self._next = self._concept_detail_factory(lesson_num)
            self._done = True

    # --- events ---

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._show_summary:
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self._summary_timer = 10_001
            return

        if event.type == pygame.MOUSEWHEEL:
            factor = _ZOOM_STEP if event.y > 0 else 1.0 / _ZOOM_STEP
            self._zoom = max(_ZOOM_MIN, min(_ZOOM_MAX, self._zoom * factor))
            return

        if event.type == pygame.MOUSEMOTION:
            self._hovered = self._hit_node(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                hit = self._hit_node(event.pos)
                if hit is not None:
                    now = pygame.time.get_ticks()
                    if (
                        hit == self._last_click_num
                        and now - self._last_click_time <= _DOUBLE_CLICK_MS
                    ):
                        self._navigate_to(hit)
                    else:
                        self._selected = hit
                        self._nodes_visited.add(hit)
                        if hit in self._nav_order:
                            self._nav_idx = self._nav_order.index(hit)
                        self._compute_connected()
                        audio.play_sfx("navigate")
                    self._last_click_num = hit
                    self._last_click_time = now
            return

        if event.type != pygame.KEYDOWN:
            return

        key = event.key
        n = len(self._nav_order)
        if key in (pygame.K_UP, pygame.K_RIGHT):
            self._nav_idx = (self._nav_idx - 1) % n
            self._selected = self._nav_order[self._nav_idx]
            self._nodes_visited.add(self._selected)
            self._compute_connected()
            audio.play_sfx("navigate")
        elif key in (pygame.K_DOWN, pygame.K_LEFT):
            self._nav_idx = (self._nav_idx + 1) % n
            self._selected = self._nav_order[self._nav_idx]
            self._nodes_visited.add(self._selected)
            self._compute_connected()
            audio.play_sfx("navigate")
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self._selected is not None:
                self._navigate_to(self._selected)
        elif key == pygame.K_q:
            if self._concept_detail_factory is None:
                self._show_summary = True
                self._summary_timer = 0.0
        elif key == pygame.K_r:
            self._zoom = 1.0  # reset zoom to default

    # --- drawing ---

    def update(self, dt: float) -> None:
        if self._show_summary:
            self._summary_timer += dt
            if self._summary_timer >= 10_000:
                self._done = True
            return

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(colors.CANVAS)
        # A zoomed map stays between the bars: nothing is drawn under them.
        surface.set_clip(_MAP_AREA)
        self._draw_edges(surface)
        self._draw_module_labels(surface)
        self._draw_node_circles(surface)  # pass 1: circles + numbers
        self._draw_node_labels(surface)  # pass 2: name labels always on top
        surface.set_clip(None)
        self._draw_title(surface)
        self._draw_info_bar(surface)
        if self._show_summary:
            self._draw_summary(surface)

    def _draw_title(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, colors.SURFACE, (0, 0, _W, _TITLE_H))
        pygame.draw.line(surface, colors.LINE, (0, _TITLE_H - 1), (_W, _TITLE_H - 1))
        title = "Sieć pojęć" if self._lang == "pl" else "Concept network"
        rendered = self._font_title.render(title, True, colors.TEXT)
        surface.blit(rendered, (16, (_TITLE_H - rendered.get_height()) // 2))

    def _draw_module_labels(self, surface: pygame.Surface) -> None:
        self._module_label_rects = []
        line_h = self._module_line_h()
        for mod_num, lines, (bx, by) in self._module_labels:
            mx, my = self._spos_base(bx, by)
            color = readable_on(MODULE_COLORS[mod_num], colors.CANVAS)
            y0 = my - (len(lines) * line_h) // 2
            for line in lines:
                surf = self._font_module.render(line, True, color)
                surface.blit(surf, surf.get_rect(midtop=(mx, y0)))
                # The line box, not the glyph surface: descenders render 1 px taller.
                self._module_label_rects.append(
                    pygame.Rect(mx - surf.get_width() // 2, y0, surf.get_width(), line_h)
                )
                y0 += line_h

    def _draw_edges(self, surface: pygame.Surface) -> None:
        selected_edges: set[tuple[int, int]] = set()
        if self._selected is not None:
            for a, b in CONCEPT_EDGES:
                if a == self._selected or b == self._selected:
                    selected_edges.add((a, b))

        for a, b in CONCEPT_EDGES:
            if a not in self._positions or b not in self._positions:
                continue
            is_active = (a, b) in selected_edges
            pygame.draw.line(
                surface,
                colors.ACCENT_BORDER if is_active else colors.LINE,
                self._spos(a),
                self._spos(b),
                2 if is_active else 1,
            )

    def _draw_node_circles(self, surface: pygame.Surface) -> None:
        """Pass 1: all circles and lesson numbers, no labels."""
        sr = self._sr()
        for _rect, node in self._node_by_pos:
            sx, sy = self._spos(node.lesson_num)
            color = MODULE_COLORS[node.module]
            is_selected = node.lesson_num == self._selected
            is_hovered = node.lesson_num == self._hovered
            is_connected = node.lesson_num in self._connected_nums

            if is_selected:
                fill = mix(color, colors.CANVAS, _FILL_LIT)
                pygame.draw.circle(
                    surface, colors.ACCENT_LIGHT, (sx, sy), sr + _RING_GAP + _RING_W, _RING_W
                )
                pygame.draw.circle(surface, fill, (sx, sy), sr)
                pygame.draw.circle(surface, color, (sx, sy), sr, 1)
            elif is_hovered:
                fill = mix(color, colors.CANVAS, _FILL_LIT)
                pygame.draw.circle(surface, fill, (sx, sy), sr)
                pygame.draw.circle(surface, color, (sx, sy), sr, 2)
            elif is_connected:
                fill = mix(color, colors.CANVAS, _FILL_DIM)
                pygame.draw.circle(surface, fill, (sx, sy), sr)
                pygame.draw.circle(surface, colors.TEXT_2, (sx, sy), sr, 2)
            else:
                fill = mix(color, colors.CANVAS, _FILL_DIM)
                pygame.draw.circle(surface, fill, (sx, sy), sr)
                pygame.draw.circle(surface, color, (sx, sy), sr, 1)

            display = DISPLAY_NUM.get(node.lesson_num, node.lesson_num)
            num_col = readable_on(colors.TEXT, fill)
            num_surf = self._font_num.render(str(display), True, num_col)
            surface.blit(
                num_surf,
                (sx - num_surf.get_width() // 2, sy - num_surf.get_height() // 2),
            )

    def _draw_node_labels(self, surface: pygame.Surface) -> None:
        """Pass 2: name labels rendered after all circles so nothing covers them."""
        sr = self._sr()
        show_all = self._zoom >= _LABEL_ZOOM_THRESHOLD
        lang = self._lang
        self._label_rects: list[pygame.Rect] = []

        # The selected and hovered labels go first, so they keep their natural spot
        # and any neighbour that would cover them is the one that moves.
        def _priority(entry: tuple[pygame.Rect, LessonNode]) -> int:
            num = entry[1].lesson_num
            return 0 if num == self._selected else 1 if num == self._hovered else 2

        for _rect, node in sorted(self._node_by_pos, key=_priority):
            is_selected = node.lesson_num == self._selected
            is_hovered = node.lesson_num == self._hovered
            is_connected = node.lesson_num in self._connected_nums
            if not (is_selected or is_hovered or is_connected or show_all):
                continue

            sx, sy = self._spos(node.lesson_num)
            # Outward unit vector from canvas centre
            dx, dy = sx - _CX, sy - _CY
            dist = math.hypot(dx, dy)
            ux, uy = (dx / dist, dy / dist) if dist > 0 else (0.0, 1.0)

            # Anchor point: just outside the circle edge
            ax = sx + ux * (sr + _LABEL_GAP)
            ay = sy + uy * (sr + _LABEL_GAP)

            name = node.name_pl if lang == "pl" else node.name_en
            lines = name.split("\n")
            line_h = self._font_node.get_height()
            total_h = len(lines) * line_h
            text_color = colors.TEXT if (is_selected or is_hovered) else colors.TEXT_2

            # Vertical start: anchor is top / bottom / middle of text block
            if uy > 0.3:  # lower half → anchor = top of block
                ry = int(ay)
            elif uy < -0.3:  # upper half → anchor = bottom of block
                ry = int(ay) - total_h
            else:  # sides → vertically centred on anchor
                ry = int(ay) - total_h // 2

            surfs = [self._font_node.render(line, True, text_color) for line in lines]
            # Horizontal alignment relative to the anchor: right half → left-align,
            # left half → right-align, top / bottom → centred.
            if ux > _LABEL_SIDE_UX:
                align = "left"
            elif ux < -_LABEL_SIDE_UX:
                align = "right"
            else:
                align = "center"
            own_side = "right" if ux < 0 else "left"
            other_side = "left" if own_side == "right" else "right"
            # Outward shift by one block: up for the upper half, down otherwise.
            shift = -total_h if uy < 0 else total_h
            candidates = [
                (align, ry),
                (own_side, ry),
                (other_side, ry),
                (align, ry + shift),
                (own_side, ry + shift),
            ]
            # Last resort: slide just below / above the first label it would cover.
            first = _place_label(surfs, int(ax), ry, line_h, align)
            hit = _block(first).collidelist(self._label_rects)
            if hit != -1:
                other = self._label_rects[hit]
                candidates += [(align, other.bottom + 2), (align, other.top - total_h - 2)]
            area = _MAP_AREA
            options = [_place_label(surfs, int(ax), y, line_h, a) for a, y in candidates]
            placed = next(
                (
                    o
                    for o in options
                    if area.contains(_block(o)) and _block(o).collidelist(self._label_rects) == -1
                ),
                options[0],
            )
            for surf, rect in placed:
                surface.blit(surf, rect)
            if placed:
                self._label_rects.append(_block(placed))

    def _hint_items(self) -> list[tuple[str | tuple[str, ...], str]]:
        if self._lang == "pl":
            return [
                (("←", "→"), "wybór pojęcia"),
                ("Enter", "szczegóły"),
                ("R", "reset widoku"),
                ("Esc", "pauza"),
                ((), "kółko myszy: zoom · 2× klik: szczegóły"),
            ]
        return [
            (("←", "→"), "choose concept"),
            ("Enter", "details"),
            ("R", "reset view"),
            ("Esc", "pause"),
            ((), "scroll: zoom · double-click: details"),
        ]

    def _draw_info_bar(self, surface: pygame.Surface) -> None:
        bar_y = _H - _INFO_H
        pygame.draw.rect(surface, colors.SURFACE, (0, bar_y, _W, _INFO_H))
        pygame.draw.line(surface, colors.LINE, (0, bar_y), (_W, bar_y), 1)

        active_num = self._hovered if self._hovered is not None else self._selected
        if active_num is not None and active_num in self._node_map:
            node = self._node_map[active_num]
            name = (node.name_pl if self._lang == "pl" else node.name_en).replace("\n", " ")
            body = node.description_pl if self._lang == "pl" else node.description_en
            desc = fit_text(self._font_info, f"{name} — {body}", _W - 32)
            surface.blit(self._font_info.render(desc, True, colors.TEXT), (16, bar_y + _INFO_PAD))

        items = self._hint_items()
        w, h = key_hints_size(items)
        hint_y = _H - _INFO_PAD - h // 2
        draw_key_hints(surface, (16 + w // 2, hint_y), items)

    def _draw_summary(self, surface: pygame.Surface) -> None:
        elapsed_s = (pygame.time.get_ticks() - self._session_start_ms) // 1000
        mins, secs = divmod(elapsed_s, 60)
        visited = len(self._nodes_visited)
        if self._lang == "pl":
            title = "Sieć pojęć — podsumowanie"
            lines = [f"Czas sesji: {mins} min {secs} s", f"Odwiedzone węzły: {visited} z 31"]
            hint = "Naciśnij dowolny klawisz lub kliknij"
        else:
            title = "Concept network — summary"
            lines = [f"Session time: {mins} min {secs} s", f"Nodes visited: {visited} of 31"]
            hint = "Press any key or click"
        draw_summary_panel(surface, title, lines, hint)

    def _build_next_scene(self) -> Scene:
        from cognitive_data_arcade.engine.badges import BadgeEngine, SessionResult
        from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

        visited = len(self._nodes_visited)
        ap = min(100, visited * 2)
        session = SessionResult(
            task_name="big_data_map",
            participant_id=self._pm.load().device_uuid,
            session_id="map_exploration",
            total_trials=31,
            correct_trials=min(visited, 31),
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

    def is_done(self) -> bool:
        return self._done or (self._show_summary and self._summary_timer >= 10_000)

    def next_scene(self) -> Scene | None:
        done = self.is_done()
        if done and self._next is None and self._concept_detail_factory is None:
            self._next = self._build_next_scene()
        return self._next if done else None
