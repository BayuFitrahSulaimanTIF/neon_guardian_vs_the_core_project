import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

import pygame

from .constants import (
    BLUE,
    CYAN,
    GAME_HEIGHT,
    GOLD,
    GREEN,
    ORANGE,
    PINK,
    PURPLE,
    RED,
    WHITE,
    WIDTH,
    YELLOW,
)
from .utils import (
    draw_glow_circle,
    draw_glow_polygon,
    draw_thruster_flame,
    scale_points,
    shift_points,
    tint_color,
    to_int_points,
)


class GameObject:
    def __init__(self, x: float, y: float, color: Tuple[int, int, int]):
        self.x = x
        self.y = y
        self.color = color
        self.alive = True

    def update(self, *args, **kwargs) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass


class Ship(GameObject):
    def __init__(
        self,
        x: float,
        y: float,
        color: Tuple[int, int, int],
        hp: int,
        radius: int,
    ):
        super().__init__(x, y, color)
        self.max_hp = hp
        self.hp = hp
        self.radius = radius

    def take_damage(self, amount: int) -> None:
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def collides_with_point(self, px: float, py: float, extra: float = 0) -> bool:
        return math.hypot(self.x - px, self.y - py) <= self.radius + extra


class Bullet(GameObject):
    def __init__(
        self,
        x: float,
        y: float,
        angle: float,
        speed: float,
        color: Tuple[int, int, int],
        damage: int = 10,
        radius: int = 4,
    ):
        super().__init__(x, y, color)
        self.angle = angle
        self.speed = speed
        self.damage = damage
        self.radius = radius

    def update(self) -> None:
        self.x += math.cos(self.angle) * self.speed
        self.y += math.sin(self.angle) * self.speed
        if self.y < -60 or self.y > GAME_HEIGHT + 60 or self.x < -60 or self.x > WIDTH + 60:
            self.alive = False

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)


class LaserBullet(Bullet):
    def __init__(
        self,
        x: float,
        y: float,
        angle: float,
        speed: float,
        color: Tuple[int, int, int],
        damage: int = 12,
        radius: int = 5,
        length: int = 42,
    ):
        super().__init__(x, y, angle, speed, color, damage, radius)
        self.length = length

    def draw(self, surface: pygame.Surface) -> None:
        end_x = self.x + math.cos(self.angle) * self.length
        end_y = self.y + math.sin(self.angle) * self.length
        pygame.draw.line(surface, self.color, (self.x, self.y), (end_x, end_y), self.radius * 2)
        pygame.draw.line(surface, WHITE, (self.x, self.y), (end_x, end_y), max(1, self.radius // 2))


class ExplosionParticle(GameObject):
    def __init__(self, x: float, y: float, color: Optional[Tuple[int, int, int]] = None):
        super().__init__(x, y, color or random.choice([RED, ORANGE, YELLOW, WHITE]))
        self.vx = random.uniform(-5.5, 5.5)
        self.vy = random.uniform(-5.5, 5.5)
        self.life = random.randint(18, 40)
        self.size = random.randint(2, 5)

    def update(self) -> None:
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if self.life <= 0:
            self.alive = False

    def draw(self, surface: pygame.Surface) -> None:
        if self.life > 0:
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), max(1, self.size))


class DropItem(GameObject):
    ITEM_WEIGHTS = [45, 20, 20, 15]
    ITEM_TYPES = ("power", "shield", "drone", "life")
    ITEM_COLORS = {
        "power": GOLD,
        "shield": CYAN,
        "drone": GREEN,
        "life": PINK,
    }

    def __init__(self, x: float, y: float):
        item_type = random.choices(self.ITEM_TYPES, weights=self.ITEM_WEIGHTS, k=1)[0]
        super().__init__(x, y, self.ITEM_COLORS[item_type])
        self.item_type = item_type
        self.timer = 0.0
        self.radius = 12

    def update(self) -> None:
        self.y += 2.1
        self.timer += 0.1
        self.x += math.sin(self.timer) * 1.2
        if self.y > GAME_HEIGHT + 20:
            self.alive = False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), self.radius, 2)
        label = font.render(self.item_type[0].upper(), True, WHITE)
        surface.blit(label, (self.x - 5, self.y - 8))


class Player(Ship):
    def __init__(self, x: float, y: float):
        super().__init__(x, y, BLUE, hp=100, radius=24)
        self.lives = 3
        self.power_level = 1
        self.shield_timer = 180
        self.shoot_cooldown = 0
        self.invincible_blink_timer = 0
        self.speed = 7.5
        self.drones: List["Drone"] = []

    def move(self, keys: Sequence[bool]) -> None:
        dx = 0
        dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += self.speed

        self.x = max(30, min(WIDTH - 30, self.x + dx))
        self.y = max(80, min(GAME_HEIGHT - 30, self.y + dy))

    def update(self) -> None:
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        if self.shield_timer > 0:
            self.shield_timer -= 1
        self.invincible_blink_timer += 1

    def shoot(self) -> List[Bullet]:
        if self.shoot_cooldown > 0:
            return []

        self.shoot_cooldown = 7
        bullets: List[Bullet] = []
        capped_power = min(self.power_level, 10)
        base_damage = 10 + capped_power

        if capped_power <= 5:
            for i in range(capped_power):
                offset = (i - (capped_power - 1) / 2) * 10
                bullets.append(Bullet(self.x + offset, self.y - 25, -math.pi / 2, 14, WHITE, base_damage, 4))
        else:
            laser_count = 1 + (capped_power - 6) // 2
            width = min(20, 5 + capped_power - 5)
            for i in range(laser_count):
                offset = (i - (laser_count - 1) / 2) * 25
                bullets.append(LaserBullet(self.x + offset, self.y - 32, -math.pi / 2, 18, BLUE, base_damage, width))
        return bullets

    def respawn(self) -> None:
        self.hp = self.max_hp
        self.shield_timer = 220
        self.x = WIDTH // 2
        self.y = GAME_HEIGHT - 90
        self.power_level = max(1, self.power_level - 1)

    def add_drone(self) -> None:
        if len(self.drones) < 2:
            side = 1 if len(self.drones) == 0 else -1
            self.drones.append(Drone(self, side))

    def _ship_polygons(self) -> Dict[str, List[Tuple[float, float]]]:
        return {
            "body": [
                (0, -38), (-12, -18), (-24, 2), (-20, 20), (-10, 28),
                (0, 34), (10, 28), (20, 20), (24, 2), (12, -18),
            ],
            "left_wing": [(-12, 2), (-40, 12), (-48, 20), (-24, 24), (-10, 16)],
            "right_wing": [(12, 2), (40, 12), (48, 20), (24, 24), (10, 16)],
            "left_fin": [(-8, 14), (-18, 30), (-9, 28), (-2, 18)],
            "right_fin": [(8, 14), (18, 30), (9, 28), (2, 18)],
            "cockpit": [(0, -30), (-7, -10), (-5, 9), (0, 15), (5, 9), (7, -10)],
        }

    def draw(self, surface: pygame.Surface) -> None:
        if self.shield_timer > 0 and (self.invincible_blink_timer // 5) % 2 == 0:
            return

        x, y = self.x, self.y
        shape = self._ship_polygons()
        body = shift_points(shape["body"], x, y)
        left_wing = shift_points(shape["left_wing"], x, y)
        right_wing = shift_points(shape["right_wing"], x, y)
        left_fin = shift_points(shape["left_fin"], x, y)
        right_fin = shift_points(shape["right_fin"], x, y)
        cockpit = shift_points(shape["cockpit"], x, y)

        draw_thruster_flame(surface, x - 11, y + 25, 5.2, 28, ORANGE)
        draw_thruster_flame(surface, x + 11, y + 25, 5.2, 28, ORANGE)
        draw_thruster_flame(surface, x, y + 21, 4.0, 22, CYAN)

        draw_glow_polygon(surface, BLUE, body, glow=10, alpha=70)
        pygame.draw.polygon(surface, tint_color(BLUE, -35), to_int_points(body))
        pygame.draw.polygon(surface, tint_color(BLUE, 18), to_int_points(left_wing))
        pygame.draw.polygon(surface, tint_color(BLUE, 18), to_int_points(right_wing))
        pygame.draw.polygon(surface, tint_color(BLUE, -10), to_int_points(left_fin))
        pygame.draw.polygon(surface, tint_color(BLUE, -10), to_int_points(right_fin))

        nose_highlight = [(x, y - 38), (x - 6, y - 20), (x, y - 12), (x + 6, y - 20)]
        pygame.draw.polygon(surface, CYAN, to_int_points(nose_highlight))
        pygame.draw.polygon(surface, tint_color(CYAN, 30), to_int_points(cockpit))
        pygame.draw.circle(surface, WHITE, (int(x), int(y - 17)), 4)

        for offset in (-23, 23):
            pygame.draw.rect(surface, tint_color(CYAN, 10), pygame.Rect(int(x + offset - 4), int(y + 5), 8, 10), border_radius=3)
            pygame.draw.rect(surface, WHITE, pygame.Rect(int(x + offset - 4), int(y + 5), 8, 10), 1, border_radius=3)

        pygame.draw.line(surface, CYAN, (int(x), int(y - 8)), (int(x), int(y + 24)), 2)
        pygame.draw.polygon(surface, WHITE, to_int_points(body), 2)
        pygame.draw.polygon(surface, tint_color(WHITE, -20), to_int_points(left_wing), 2)
        pygame.draw.polygon(surface, tint_color(WHITE, -20), to_int_points(right_wing), 2)
        pygame.draw.polygon(surface, WHITE, to_int_points(cockpit), 2)

        if self.shield_timer > 0:
            draw_glow_circle(surface, CYAN, (self.x, self.y), 48, glow=12, alpha=52)
            pygame.draw.circle(surface, CYAN, (int(self.x), int(self.y)), 50, 2)

    def draw_icon(self, surface: pygame.Surface, x: float, y: float, scale: float = 0.45) -> None:
        shape = self._ship_polygons()
        body = shift_points(scale_points(shape["body"], scale, scale), x, y)
        left_wing = shift_points(scale_points(shape["left_wing"], scale, scale), x, y)
        right_wing = shift_points(scale_points(shape["right_wing"], scale, scale), x, y)
        cockpit = shift_points(scale_points(shape["cockpit"], scale, scale), x, y)
        draw_thruster_flame(surface, x - 5 * scale, y + 10 * scale, 3.2 * scale, 13 * scale, ORANGE)
        draw_thruster_flame(surface, x + 5 * scale, y + 10 * scale, 3.2 * scale, 13 * scale, ORANGE)
        pygame.draw.polygon(surface, tint_color(BLUE, -20), to_int_points(body))
        pygame.draw.polygon(surface, tint_color(BLUE, 20), to_int_points(left_wing))
        pygame.draw.polygon(surface, tint_color(BLUE, 20), to_int_points(right_wing))
        pygame.draw.polygon(surface, CYAN, to_int_points(cockpit))
        pygame.draw.polygon(surface, WHITE, to_int_points(body), 1)


class Drone(Ship):
    def __init__(self, parent: Player, side: int):
        super().__init__(parent.x + 40 * side, parent.y + 10, GREEN, hp=1, radius=10)
        self.parent = parent
        self.side = side
        self.shoot_timer = random.randint(0, 25)

    def update(self) -> List[Bullet]:
        self.x = self.parent.x + 40 * self.side
        self.y = self.parent.y + 10
        self.shoot_timer += 1
        if self.shoot_timer >= 20:
            self.shoot_timer = 0
            return [Bullet(self.x, self.y, -math.pi / 2, 12, GREEN, damage=6, radius=3)]
        return []

    def draw(self, surface: pygame.Surface) -> None:
        x, y = self.x, self.y
        body = [(x, y - 12), (x - 8, y - 2), (x - 10, y + 8), (x, y + 12), (x + 10, y + 8), (x + 8, y - 2)]
        left_wing = [(x - 8, y + 1), (x - 18, y + 6), (x - 13, y + 11), (x - 4, y + 7)]
        right_wing = [(x + 8, y + 1), (x + 18, y + 6), (x + 13, y + 11), (x + 4, y + 7)]
        cockpit = [(x, y - 8), (x - 3, y - 1), (x, y + 4), (x + 3, y - 1)]

        draw_thruster_flame(surface, x - 4, y + 7, 2.8, 10, GREEN)
        draw_thruster_flame(surface, x + 4, y + 7, 2.8, 10, CYAN)
        draw_glow_polygon(surface, GREEN, body, glow=5, alpha=65)
        pygame.draw.polygon(surface, tint_color(GREEN, -15), to_int_points(body))
        pygame.draw.polygon(surface, tint_color(GREEN, 20), to_int_points(left_wing))
        pygame.draw.polygon(surface, tint_color(GREEN, 20), to_int_points(right_wing))
        pygame.draw.polygon(surface, CYAN, to_int_points(cockpit))
        pygame.draw.polygon(surface, WHITE, to_int_points(body), 1)


class Enemy(Ship):
    def __init__(self, x: float, y: float, hp: int = 30):
        super().__init__(x, y, PURPLE, hp=hp, radius=18)
        self.timer = random.randint(0, 150)

    def update(self, player_x: float, player_y: float) -> List[Bullet]:
        self.timer += 1
        self.x += math.sin(self.timer * 0.04) * 2.8
        self.x = max(20, min(WIDTH - 20, self.x))
        shots: List[Bullet] = []
        if self.timer % 150 == 0:
            angle = math.atan2(player_y - self.y, player_x - self.x)
            shots.append(Bullet(self.x, self.y, angle, 4.3, RED, damage=7, radius=4))
        return shots

    def draw(self, surface: pygame.Surface) -> None:
        x, y = self.x, self.y
        body = [(x, y + 18), (x - 10, y + 6), (x - 18, y - 6), (x - 8, y - 18), (x, y - 10), (x + 8, y - 18), (x + 18, y - 6), (x + 10, y + 6)]
        left_wing = [(x - 9, y), (x - 26, y - 4), (x - 22, y - 13), (x - 12, y - 10)]
        right_wing = [(x + 9, y), (x + 26, y - 4), (x + 22, y - 13), (x + 12, y - 10)]
        cockpit = [(x, y - 8), (x - 4, y - 2), (x, y + 5), (x + 4, y - 2)]

        draw_thruster_flame(surface, x - 8, y + 8, 4.2, 18, PURPLE)
        draw_thruster_flame(surface, x + 8, y + 8, 4.2, 18, RED)
        draw_thruster_flame(surface, x, y + 11, 3.2, 14, ORANGE)

        draw_glow_polygon(surface, PURPLE, body, glow=7, alpha=70)
        pygame.draw.polygon(surface, tint_color(PURPLE, -20), to_int_points(body))
        pygame.draw.polygon(surface, tint_color(PURPLE, 18), to_int_points(left_wing))
        pygame.draw.polygon(surface, tint_color(PURPLE, 18), to_int_points(right_wing))
        pygame.draw.polygon(surface, tint_color(RED, -20), [(int(x - 6), int(y + 10)), (int(x + 6), int(y + 10)), (int(x + 4), int(y + 16)), (int(x - 4), int(y + 16))])
        pygame.draw.polygon(surface, CYAN, to_int_points(cockpit))
        pygame.draw.line(surface, RED, (int(x), int(y + 16)), (int(x), int(y - 10)), 2)
        pygame.draw.polygon(surface, WHITE, to_int_points(body), 2)
        pygame.draw.polygon(surface, tint_color(WHITE, -20), to_int_points(left_wing), 1)
        pygame.draw.polygon(surface, tint_color(WHITE, -20), to_int_points(right_wing), 1)


class Boss(Ship):
    def __init__(self, stage: int):
        hp = 1000 * stage
        super().__init__(WIDTH // 2, -120, RED, hp=hp, radius=82)
        self.stage = stage
        self.target_y = 150
        self.timer = 0
        self.pattern = 0
        self.pattern_timer = 0
        self.dying = False
        self.death_timer = 120

    def update(self, player_x: float, player_y: float) -> List[Bullet]:
        if self.hp <= 0:
            self.dying = True
            self.death_timer -= 1
            return []

        if self.y < self.target_y:
            self.y += 2

        self.timer += 1
        self.pattern_timer += 1
        if self.pattern_timer > 200:
            self.pattern = random.randint(0, 5)
            self.pattern_timer = 0

        bullets: List[Bullet] = []
        if self.pattern == 0 and self.timer % 5 == 0:
            angle = self.timer * 0.2
            bullets.append(Bullet(self.x, self.y, angle, 5, ORANGE, damage=8, radius=5))
        elif self.pattern == 1 and self.timer % 40 == 0:
            count = 15 + self.stage
            for i in range(count):
                bullets.append(Bullet(self.x, self.y, (i / count) * math.pi * 2, 4, PURPLE, damage=8, radius=5))
        elif self.pattern == 2 and self.timer % 10 == 0:
            angle = math.atan2(player_y - self.y, player_x - self.x)
            bullets.append(Bullet(self.x, self.y, angle, 7, RED, damage=10, radius=5))
        elif self.pattern == 3 and self.timer % 20 == 0:
            for spread in (-0.28, 0, 0.28):
                angle = math.atan2(player_y - self.y, player_x - self.x) + spread
                bullets.append(Bullet(self.x, self.y, angle, 6, GOLD, damage=9, radius=5))
        elif self.pattern == 4 and self.timer % 30 == 0:
            for i in range(-3, 4):
                bullets.append(Bullet(self.x + i * 18, self.y + 20, math.pi / 2, 5, ORANGE, damage=8, radius=5))
        elif self.pattern == 5 and self.timer % 16 == 0:
            angle_to_player = math.atan2(player_y - self.y, player_x - self.x)
            bullets.append(Bullet(self.x, self.y, angle_to_player + random.uniform(-0.2, 0.2), 8, CYAN, damage=9, radius=4))
        return bullets

    def draw(self, surface: pygame.Surface) -> None:
        if self.dying:
            return

        x, y = self.x, self.y
        spread = min(self.stage * 10, 90)
        length = min(32 + self.stage * 6, 92)
        body = [
            (x, y - 44 - length * 0.22),
            (x - 28 - spread * 0.25, y - 18),
            (x - 68 - spread, y + 8),
            (x - 94 - spread, y + 42),
            (x - 46 - spread * 0.55, y + 56 + length * 0.15),
            (x - 18, y + 78 + length * 0.22),
            (x + 18, y + 78 + length * 0.22),
            (x + 46 + spread * 0.55, y + 56 + length * 0.15),
            (x + 94 + spread, y + 42),
            (x + 68 + spread, y + 8),
            (x + 28 + spread * 0.25, y - 18),
        ]
        left_wing = [
            (x - 30, y - 2),
            (x - 118 - spread, y + 16),
            (x - 102 - spread, y + 46),
            (x - 48 - spread * 0.42, y + 40),
        ]
        right_wing = [
            (x + 30, y - 2),
            (x + 118 + spread, y + 16),
            (x + 102 + spread, y + 46),
            (x + 48 + spread * 0.42, y + 40),
        ]
        core_shell = [
            (x, y - 8),
            (x - 32, y + 18),
            (x - 18, y + 48),
            (x + 18, y + 48),
            (x + 32, y + 18),
        ]
        left_engine = pygame.Rect(int(x - 78 - spread * 0.5), int(y + 26), 28, 20)
        right_engine = pygame.Rect(int(x + 50 + spread * 0.5), int(y + 26), 28, 20)

        draw_thruster_flame(surface, x - 62 - spread * 0.38, y + 40, 11, 38, ORANGE)
        draw_thruster_flame(surface, x, y + 52, 14, 48, RED)
        draw_thruster_flame(surface, x + 62 + spread * 0.38, y + 40, 11, 38, ORANGE)

        draw_glow_polygon(surface, RED, body, glow=12, alpha=70)
        draw_glow_polygon(surface, PURPLE, left_wing, glow=9, alpha=55)
        draw_glow_polygon(surface, PURPLE, right_wing, glow=9, alpha=55)
        pygame.draw.polygon(surface, tint_color(RED, -25), to_int_points(body))
        pygame.draw.polygon(surface, tint_color(PURPLE, -5), to_int_points(left_wing))
        pygame.draw.polygon(surface, tint_color(PURPLE, -5), to_int_points(right_wing))
        pygame.draw.polygon(surface, tint_color(CYAN, 18), to_int_points(core_shell))
        draw_glow_circle(surface, CYAN, (x, y + 20), 18 + self.stage // 2, glow=14, alpha=70)
        pygame.draw.circle(surface, WHITE, (int(x), int(y + 20)), 10 + self.stage // 3)
        pygame.draw.circle(surface, CYAN, (int(x), int(y + 20)), 18 + self.stage // 2, 3)
        pygame.draw.rect(surface, tint_color(RED, -40), left_engine, border_radius=6)
        pygame.draw.rect(surface, tint_color(RED, -40), right_engine, border_radius=6)
        pygame.draw.rect(surface, WHITE, left_engine, 2, border_radius=6)
        pygame.draw.rect(surface, WHITE, right_engine, 2, border_radius=6)

        for offset in (-1, 1):
            spine_x = x + offset * 24
            pygame.draw.line(surface, CYAN, (int(spine_x), int(y - 6)), (int(spine_x), int(y + 64)), 2)
        pygame.draw.line(surface, CYAN, (int(x), int(y - 20)), (int(x), int(y + 74)), 3)
        pygame.draw.polygon(surface, WHITE, to_int_points(body), 3)
        pygame.draw.polygon(surface, tint_color(WHITE, -30), to_int_points(left_wing), 2)
        pygame.draw.polygon(surface, tint_color(WHITE, -30), to_int_points(right_wing), 2)
        pygame.draw.polygon(surface, WHITE, to_int_points(core_shell), 2)
