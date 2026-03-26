import random
import sys
from typing import List, Optional, Tuple

import pygame

from .audio import SoundManager
from .constants import (
    AUDIO_SAMPLE_RATE,
    BLACK,
    CYAN,
    DARK_GRAY,
    FPS,
    GAME_HEIGHT,
    GOLD,
    GREEN,
    HEIGHT,
    ORANGE,
    RED,
    TITLE,
    UI_HEIGHT,
    WHITE,
    WIDTH,
)
from .entities import Boss, Bullet, DropItem, Enemy, ExplosionParticle, LaserBullet, Player


class Game:
    def __init__(self):
        pygame.mixer.pre_init(AUDIO_SAMPLE_RATE, -16, 2, 512)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font_ui = pygame.font.SysFont("Consolas", 18, bold=True)
        self.font_big = pygame.font.SysFont("Consolas", 42, bold=True)
        self.font_mid = pygame.font.SysFont("Consolas", 28, bold=True)
        self.sound_manager = SoundManager()
        self.reset()
        self.sound_manager.start_background_audio()

    def reset(self) -> None:
        self.player = Player(WIDTH // 2, GAME_HEIGHT - 90)
        self.wave = 1
        self.enemies: List[Enemy] = []
        self.items: List[DropItem] = []
        self.enemy_bullets: List[Bullet] = []
        self.player_bullets: List[Bullet] = []
        self.particles: List[ExplosionParticle] = []
        self.boss: Optional[Boss] = None
        self.game_over = False
        self.game_cleared = False
        self.spawn_wave_enemies()

    @property
    def stage(self) -> int:
        return min(((self.wave - 1) // 10) + 1, 10)

    @property
    def sub_wave(self) -> int:
        return ((self.wave - 1) % 10) + 1

    def spawn_wave_enemies(self) -> None:
        enemy_count = 6 + self.stage + self.sub_wave
        if self.sub_wave == 1:
            enemy_count += 1
        self.enemies = [
            Enemy(random.randint(50, WIDTH - 50), random.randint(40, 180), hp=28 + self.stage * 3)
            for _ in range(enemy_count)
        ]

    def create_explosion(self, x: float, y: float, amount: int = 12, color: Optional[Tuple[int, int, int]] = None) -> None:
        for _ in range(amount):
            self.particles.append(
                ExplosionParticle(
                    x + random.randint(-10, 10),
                    y + random.randint(-10, 10),
                    color,
                )
            )

    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if self.game_over and event.key == pygame.K_r:
                    self.reset()
        return True

    def update_player(self) -> None:
        keys = pygame.key.get_pressed()
        self.player.move(keys)
        self.player.update()

        if keys[pygame.K_SPACE]:
            new_shots = self.player.shoot()
            if new_shots:
                self.player_bullets.extend(new_shots)
                if any(isinstance(shot, LaserBullet) for shot in new_shots):
                    self.sound_manager.play("laser", cooldown_ms=70)
                else:
                    self.sound_manager.play("bullet", cooldown_ms=55)

        for drone in self.player.drones:
            drone_shots = drone.update()
            if drone_shots:
                self.player_bullets.extend(drone_shots)
                self.sound_manager.play("bullet", cooldown_ms=45)

    def update_items(self) -> None:
        for item in self.items[:]:
            item.update()
            if not item.alive:
                self.items.remove(item)
                continue

            if ((item.x - self.player.x) ** 2 + (item.y - self.player.y) ** 2) ** 0.5 < 30:
                if item.item_type == "power":
                    self.player.power_level = min(10, self.player.power_level + 1)
                elif item.item_type == "shield":
                    self.player.shield_timer = 400
                elif item.item_type == "drone":
                    self.player.add_drone()
                elif item.item_type == "life":
                    self.player.lives += 1
                self.sound_manager.play("pickup", cooldown_ms=60)
                self.items.remove(item)

    def update_player_bullets(self) -> None:
        for bullet in self.player_bullets[:]:
            bullet.update()
            if not bullet.alive:
                self.player_bullets.remove(bullet)
                continue

            hit = False
            for enemy in self.enemies[:]:
                if enemy.collides_with_point(bullet.x, bullet.y, extra=10):
                    enemy.take_damage(bullet.damage)
                    hit = not isinstance(bullet, LaserBullet)
                    if not enemy.alive:
                        self.create_explosion(enemy.x, enemy.y, 10)
                        self.sound_manager.play("explosion", cooldown_ms=35)
                        if random.random() < 0.35:
                            self.items.append(DropItem(enemy.x, enemy.y))
                        self.enemies.remove(enemy)
                    break

            if self.boss and not self.boss.dying and self.boss.collides_with_point(bullet.x, bullet.y, extra=30):
                self.boss.take_damage(bullet.damage)
                hit = not isinstance(bullet, LaserBullet)

            if hit and bullet in self.player_bullets:
                self.player_bullets.remove(bullet)

    def update_enemies_and_boss(self) -> None:
        if self.sub_wave == 10 and self.boss is None:
            self.enemies.clear()
            self.enemy_bullets.clear()
            self.boss = Boss(self.stage)

        if self.boss:
            self.enemy_bullets.extend(self.boss.update(self.player.x, self.player.y))
            if self.boss.dying:
                for _ in range(8):
                    self.particles.append(
                        ExplosionParticle(
                            self.boss.x + random.randint(-60, 60),
                            self.boss.y + random.randint(-60, 60),
                        )
                    )
                if self.boss.death_timer % 14 == 0:
                    self.sound_manager.play("explosion", cooldown_ms=80)
                if self.boss.death_timer <= 0:
                    self.create_explosion(self.boss.x, self.boss.y, 45, ORANGE)
                    self.sound_manager.play("boss_explosion", cooldown_ms=0)
                    self.boss = None
                    self.wave += 1
                    self.enemy_bullets.clear()
                    self.player.shield_timer = 180
                    if self.wave > 100:
                        self.game_over = True
                        self.game_cleared = True
                    elif self.sub_wave != 10:
                        self.spawn_wave_enemies()
        else:
            for enemy in self.enemies:
                self.enemy_bullets.extend(enemy.update(self.player.x, self.player.y))

            if not self.enemies:
                self.wave += 1
                self.enemy_bullets.clear()
                if self.wave <= 100 and self.sub_wave != 10:
                    self.spawn_wave_enemies()

    def update_enemy_bullets(self) -> None:
        for bullet in self.enemy_bullets[:]:
            bullet.update()
            if not bullet.alive:
                self.enemy_bullets.remove(bullet)
                continue

            if self.player.shield_timer <= 0 and self.player.collides_with_point(bullet.x, bullet.y, extra=2):
                self.player.take_damage(bullet.damage)
                self.create_explosion(self.player.x, self.player.y, 6, CYAN)
                self.sound_manager.play("damage", cooldown_ms=70)
                self.enemy_bullets.remove(bullet)
                if not self.player.alive:
                    self.sound_manager.play("explosion", cooldown_ms=0)
                    if self.player.lives > 0:
                        self.player.lives -= 1
                        self.player.alive = True
                        self.player.respawn()
                        self.enemy_bullets.clear()
                    else:
                        self.game_over = True
                        self.game_cleared = False

    def update_particles(self) -> None:
        for particle in self.particles[:]:
            particle.update()
            if not particle.alive:
                self.particles.remove(particle)

    def update(self) -> None:
        self.sound_manager.start_background_audio()
        if self.game_over:
            self.update_particles()
            return
        self.update_player()
        self.update_items()
        self.update_player_bullets()
        self.update_enemies_and_boss()
        self.update_enemy_bullets()
        self.update_particles()

    def draw_background(self) -> None:
        self.screen.fill(BLACK)
        for i in range(35):
            sx = (i * 37 + pygame.time.get_ticks() // 12) % WIDTH
            sy = (i * 73 + pygame.time.get_ticks() // 18) % GAME_HEIGHT
            self.screen.set_at((sx, sy), WHITE)

    def draw_ui(self) -> None:
        pygame.draw.rect(self.screen, DARK_GRAY, (0, GAME_HEIGHT, WIDTH, UI_HEIGHT))
        pygame.draw.rect(self.screen, (100, 0, 0), (20, HEIGHT - 45, 170, 22))
        pygame.draw.rect(self.screen, GREEN, (20, HEIGHT - 45, int(170 * (self.player.hp / self.player.max_hp)), 22))
        hp_text = self.font_ui.render("HP", True, WHITE)
        self.screen.blit(hp_text, (22, HEIGHT - 68))

        for i in range(self.player.lives):
            self.player.draw_icon(self.screen, 235 + i * 34, HEIGHT - 30, 0.38)

        info_text = self.font_ui.render(
            f"STAGE: {self.stage}/10   WAVE: {self.sub_wave}/10   POWER: {min(self.player.power_level, 10)}/10",
            True,
            WHITE,
        )
        self.screen.blit(info_text, (330, HEIGHT - 43))

        title_text = self.font_ui.render(TITLE, True, CYAN)
        self.screen.blit(title_text, (20, 10))

        if self.boss and not self.boss.dying:
            pygame.draw.rect(self.screen, (50, 0, 0), (WIDTH // 2 - 200, 42, 400, 15))
            pygame.draw.rect(
                self.screen,
                RED,
                (WIDTH // 2 - 200, 42, int(400 * (self.boss.hp / self.boss.max_hp)), 15),
            )
            boss_text = self.font_ui.render("CORE HP", True, WHITE)
            self.screen.blit(boss_text, (WIDTH // 2 - 198, 20))

    def draw(self) -> None:
        self.draw_background()

        for item in self.items:
            item.draw(self.screen, self.font_ui)

        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)

        for bullet in self.player_bullets:
            bullet.draw(self.screen)

        for enemy in self.enemies:
            enemy.draw(self.screen)

        if self.boss:
            self.boss.draw(self.screen)

        for drone in self.player.drones:
            drone.draw(self.screen)

        if not self.game_over:
            self.player.draw(self.screen)

        for particle in self.particles:
            particle.draw(self.screen)

        self.draw_ui()

        if self.game_over:
            message = "MISSION ACCOMPLISHED" if self.game_cleared else "MISSION FAILED"
            color = GOLD if self.game_cleared else RED
            msg = self.font_big.render(message, True, color)
            tip = self.font_mid.render("Press R to Restart", True, WHITE)
            controls = self.font_ui.render("Move: Arrow / WASD   Shoot: SPACE   Exit: ESC", True, WHITE)
            self.screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 40))
            self.screen.blit(tip, (WIDTH // 2 - tip.get_width() // 2, HEIGHT // 2 + 20))
            self.screen.blit(controls, (WIDTH // 2 - controls.get_width() // 2, HEIGHT // 2 + 60))

        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()
