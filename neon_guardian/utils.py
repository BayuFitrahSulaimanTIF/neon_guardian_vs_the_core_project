import math
from typing import List, Sequence, Tuple

import pygame

from .constants import WHITE


def clamp_color(value: int) -> int:
    return max(0, min(255, int(value)))


def tint_color(color: Tuple[int, int, int], delta: int) -> Tuple[int, int, int]:
    return tuple(clamp_color(channel + delta) for channel in color)


def scale_points(points: Sequence[Tuple[float, float]], sx: float, sy: float) -> List[Tuple[float, float]]:
    return [(px * sx, py * sy) for px, py in points]


def shift_points(points: Sequence[Tuple[float, float]], ox: float, oy: float) -> List[Tuple[float, float]]:
    return [(px + ox, py + oy) for px, py in points]


def to_int_points(points: Sequence[Tuple[float, float]]) -> List[Tuple[int, int]]:
    return [(int(px), int(py)) for px, py in points]


def draw_glow_polygon(
    surface: pygame.Surface,
    color: Tuple[int, int, int],
    points: Sequence[Tuple[float, float]],
    glow: int = 8,
    alpha: int = 75,
) -> None:
    if len(points) < 3:
        return
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    min_x = int(min(xs) - glow * 2)
    min_y = int(min(ys) - glow * 2)
    max_x = int(max(xs) + glow * 2)
    max_y = int(max(ys) + glow * 2)
    width = max(1, max_x - min_x)
    height = max(1, max_y - min_y)
    glow_surface = pygame.Surface((width, height), pygame.SRCALPHA)
    local_points = [(px - min_x, py - min_y) for px, py in points]
    for layer in range(glow, 0, -2):
        glow_color = (*color, max(10, alpha // max(1, layer // 2 + 1)))
        pygame.draw.polygon(glow_surface, glow_color, to_int_points(local_points), max(1, layer))
    surface.blit(glow_surface, (min_x, min_y))


def draw_glow_circle(
    surface: pygame.Surface,
    color: Tuple[int, int, int],
    center: Tuple[float, float],
    radius: int,
    glow: int = 12,
    alpha: int = 65,
) -> None:
    size = radius * 2 + glow * 4
    circle_surface = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = size // 2
    cy = size // 2
    for extra in range(glow, 0, -2):
        pygame.draw.circle(circle_surface, (*color, max(8, alpha // max(1, extra // 2 + 1))), (cx, cy), radius + extra)
    surface.blit(circle_surface, (center[0] - cx, center[1] - cy))


def draw_thruster_flame(
    surface: pygame.Surface,
    x: float,
    y: float,
    width: float,
    height: float,
    base_color: Tuple[int, int, int],
    core_color: Tuple[int, int, int] = WHITE,
) -> None:
    flicker = 0.82 + 0.18 * math.sin(pygame.time.get_ticks() * 0.02 + x * 0.1 + y * 0.03)
    flame_h = height * flicker
    outer = [(x - width, y), (x + width, y), (x, y + flame_h)]
    mid = [(x - width * 0.55, y + 2), (x + width * 0.55, y + 2), (x, y + flame_h * 0.72)]
    inner = [(x - width * 0.26, y + 3), (x + width * 0.26, y + 3), (x, y + flame_h * 0.48)]
    draw_glow_polygon(surface, base_color, outer, glow=max(4, int(width * 0.45)), alpha=75)
    pygame.draw.polygon(surface, base_color, to_int_points(outer))
    pygame.draw.polygon(surface, tint_color(base_color, 45), to_int_points(mid))
    pygame.draw.polygon(surface, core_color, to_int_points(inner))
