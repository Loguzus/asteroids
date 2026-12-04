"""Процедурные изображения, тайловый атлас и отрисовка игрового мира."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame

import settings as cfg

if TYPE_CHECKING:
    from main import Game


def wrapped_blit(
    target: pygame.Surface,
    sprite: pygame.Surface,
    position: pygame.Vector2,
) -> None:
    """Нарисовать изображение и необходимые копии за границами тора."""
    rect = sprite.get_rect(center=(round(position.x), round(position.y)))
    offsets_x, offsets_y = [0], [0]
    if rect.left < 0:
        offsets_x.append(cfg.WIDTH)
    if rect.right > cfg.WIDTH:
        offsets_x.append(-cfg.WIDTH)
    if rect.top < 0:
        offsets_y.append(cfg.HEIGHT)
    if rect.bottom > cfg.HEIGHT:
        offsets_y.append(-cfg.HEIGHT)
    for dx in offsets_x:
        for dy in offsets_y:
            target.blit(sprite, rect.move(dx, dy))


class Art:
    """Создаёт и хранит все изображения, не обращаясь к файлам или сети."""

    def __init__(self) -> None:
        """Построить изображения и нарезать общий атлас взрыва на кадры."""
        self.rocks = [self.make_rock(i) for i in range(cfg.ROCK_VARIANTS)]
        self.scaled_rocks: dict[tuple[int, int], pygame.Surface] = {}
        self.ship_idle = self.make_ship(False)
        self.ship_thrust = self.make_ship(True)
        self.missile = self.make_missile()
        self.background = self.make_background()
        self.foreground = self.make_foreground()
        self.explosion_sheet = self.make_explosion_sheet()
        tile = cfg.EXPLOSION_TILE_SIZE
        self.explosion_frames = [
            self.explosion_sheet.subsurface(
                (
                    index % cfg.EXPLOSION_COLUMNS * tile,
                    index // cfg.EXPLOSION_COLUMNS * tile,
                    tile,
                    tile,
                )
            )
            for index in range(cfg.EXPLOSION_FRAMES)
        ]

    @staticmethod
    def make_ship(thrust: bool) -> pygame.Surface:
        """Создать отдельный спрайт корабля с двигателем или без него."""
        surface = pygame.Surface((80, 80), pygame.SRCALPHA)
        if thrust:
            pygame.draw.polygon(
                surface,
                (42, 155, 188, 80),
                [(0, 40), (29, 26), (24, 54)],
            )
            pygame.draw.polygon(
                surface,
                cfg.ACCENT_COLOR,
                [(2, 40), (29, 33), (29, 47)],
            )
            pygame.draw.polygon(
                surface,
                (240, 255, 242),
                [(12, 40), (29, 36), (29, 44)],
            )
        outline = [(70, 40), (19, 17), (29, 35), (24, 40), (29, 45), (19, 63)]
        pygame.draw.polygon(surface, (28, 50, 70), outline)
        pygame.draw.polygon(surface, (174, 197, 213), outline, 2)
        pygame.draw.polygon(
            surface, (231, 242, 247), [(70, 40), (31, 32), (39, 40)]
        )
        pygame.draw.polygon(
            surface, (101, 130, 151), [(70, 40), (31, 48), (39, 40)]
        )
        pygame.draw.polygon(
            surface, cfg.ACCENT_COLOR, [(50, 40), (36, 35), (36, 45)]
        )
        pygame.draw.line(surface, cfg.ACCENT_COLOR, (23, 23), (30, 32), 2)
        pygame.draw.line(surface, cfg.ACCENT_COLOR, (23, 57), (30, 48), 2)
        return pygame.transform.smoothscale(
            surface, (cfg.SHIP_SIZE, cfg.SHIP_SIZE)
        )

    @staticmethod
    def make_missile() -> pygame.Surface:
        """Создать яркую ракету с коротким светящимся следом."""
        surface = pygame.Surface(cfg.MISSILE_IMAGE_SIZE, pygame.SRCALPHA)
        width, height = cfg.MISSILE_IMAGE_SIZE
        y = height // 2
        pygame.draw.line(surface, (255, 156, 80, 55), (0, y), (width, y), 10)
        pygame.draw.line(
            surface, cfg.WARM_COLOR, (width // 3, y), (width, y), 4
        )
        pygame.draw.line(
            surface, (255, 250, 218), (width // 2, y), (width, y), 2
        )
        return surface

    @staticmethod
    def make_rock(variant: int) -> pygame.Surface:
        """Создать воспроизводимый многогранный астероид с кратерами."""
        rng = random.Random(cfg.ART_SEED + variant)
        size = cfg.ROCK_IMAGE_SIZE
        surface = pygame.Surface((size, size), pygame.SRCALPHA)
        center = pygame.Vector2(size / 2, size / 2)
        points = []
        for index in range(cfg.ROCK_VERTICES):
            vector = pygame.Vector2(rng.uniform(size * 0.34, size * 0.43), 0)
            points.append(
                center + vector.rotate(index * 360 / cfg.ROCK_VERTICES)
            )
        pygame.draw.polygon(surface, (74, 91, 109), points)
        pygame.draw.polygon(surface, (152, 169, 181), points, 2)
        pygame.draw.polygon(
            surface,
            (108, 126, 143),
            [points[0], points[1], center, points[-1]],
        )
        pygame.draw.polygon(
            surface, (46, 64, 82), [points[5], points[6], points[7], center]
        )
        placed = 0
        for _ in range(cfg.ROCK_CRATER_ATTEMPTS):
            location = center + pygame.Vector2(
                rng.uniform(-size * 0.27, size * 0.27),
                rng.uniform(-size * 0.27, size * 0.27),
            )
            radius = rng.randint(4, 10)
            if location.distance_to(center) + radius > size * 0.33:
                continue
            pygame.draw.circle(surface, (112, 132, 150), location, radius + 1)
            pygame.draw.circle(surface, (40, 58, 76), location, radius)
            pygame.draw.circle(
                surface, (63, 81, 99), location + (1, 2), radius - 2
            )
            placed += 1
            if placed == cfg.ROCK_CRATERS:
                break
        return surface

    def rock(self, variant: int, radius: float) -> pygame.Surface:
        """Получить кэшированное изображение астероида нужного радиуса."""
        key = (variant % cfg.ROCK_VARIANTS, round(radius))
        if key not in self.scaled_rocks:
            size = round(radius * 2.4)
            self.scaled_rocks[key] = pygame.transform.smoothscale(
                self.rocks[key[0]], (size, size)
            )
        return self.scaled_rocks[key]

    @staticmethod
    def make_background() -> pygame.Surface:
        """Построить неподвижный фон из туманностей, звёзд и редких сеток."""
        rng = random.Random(cfg.ART_SEED)
        surface = pygame.Surface((cfg.WIDTH, cfg.HEIGHT))
        surface.fill(cfg.BG_COLOR)
        cloud = pygame.Surface((cfg.NEBULA_SIZE, cfg.NEBULA_SIZE))
        cloud.fill((0, 0, 0))
        for _ in range(cfg.NEBULA_COUNT):
            x = rng.randrange(cfg.NEBULA_SIZE)
            y = rng.randrange(cfg.NEBULA_SIZE)
            color = rng.choice([(2, 5, 10), (3, 5, 13), (1, 8, 10)])
            spot = pygame.Surface(cloud.get_size())
            pygame.draw.circle(spot, color, (x, y), rng.randint(20, 70))
            cloud.blit(spot, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        cloud = pygame.transform.smoothscale(cloud, (32, 32))
        cloud = pygame.transform.smoothscale(cloud, surface.get_size())
        surface.blit(cloud, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        for _ in range(cfg.STAR_COUNT):
            x, y = rng.randrange(cfg.WIDTH), rng.randrange(cfg.HEIGHT)
            value = rng.randint(55, 155)
            pygame.draw.circle(
                surface, (value, value, min(255, value + 35)), (x, y), 1
            )
            if rng.random() < 0.045:
                pygame.draw.line(
                    surface, (64, 98, 124), (x - 3, y), (x + 3, y)
                )
                pygame.draw.line(
                    surface, (64, 98, 124), (x, y - 3), (x, y + 3)
                )
                surface.set_at((x, y), (201, 231, 242))
        return surface

    def make_foreground(self) -> pygame.Surface:
        """Создать полупрозрачную бесшовную полосу фоновых астероидов."""
        rng = random.Random(cfg.ART_SEED + 100)
        surface = pygame.Surface((cfg.WIDTH, cfg.HEIGHT), pygame.SRCALPHA)
        for index in range(cfg.DECOR_ROCK_COUNT):
            sprite = self.rock(index, rng.randint(12, 31))
            position = pygame.Vector2(
                rng.randrange(cfg.WIDTH), rng.randrange(cfg.HEIGHT)
            )
            wrapped_blit(surface, sprite, position)
        surface.set_alpha(cfg.BACKGROUND_ALPHA)
        return surface

    @staticmethod
    def make_explosion_sheet() -> pygame.Surface:
        """Создать единый атлас 4 × 4: вспышка, кольцо, искры, затухание."""
        tile = cfg.EXPLOSION_TILE_SIZE
        rows = math.ceil(cfg.EXPLOSION_FRAMES / cfg.EXPLOSION_COLUMNS)
        sheet = pygame.Surface(
            (tile * cfg.EXPLOSION_COLUMNS, tile * rows), pygame.SRCALPHA
        )
        rng = random.Random(cfg.ART_SEED)
        sparks = [
            (rng.uniform(0, math.tau), rng.uniform(0.55, 1))
            for _ in range(cfg.EXPLOSION_SPARKS)
        ]
        for index in range(cfg.EXPLOSION_FRAMES):
            frame = pygame.Surface((tile, tile), pygame.SRCALPHA)
            t = index / (cfg.EXPLOSION_FRAMES - 1)
            center = pygame.Vector2(tile / 2, tile / 2)
            radius = max(2, round(tile * (0.08 + 0.35 * t)))
            fade = round(255 * (1 - t))
            pygame.draw.circle(
                frame, (255, 135, 57, fade // 6), center, radius
            )
            pygame.draw.circle(
                frame,
                (255, 195, 115, fade),
                center,
                radius,
                max(1, round(5 * (1 - t))),
            )
            core = max(1, round(tile * 0.21 * (1 - t) ** 2))
            pygame.draw.circle(frame, (255, 114, 53, fade), center, core + 5)
            pygame.draw.circle(frame, (255, 212, 125, fade), center, core)
            pygame.draw.circle(
                frame, (255, 251, 218, fade), center, max(1, core // 2)
            )
            for angle, speed in sparks:
                direction = pygame.Vector2(math.cos(angle), math.sin(angle))
                end = center + direction * radius * speed
                start = end - direction * (2 + 8 * (1 - t))
                pygame.draw.line(frame, (255, 211, 140, fade), start, end, 2)
            sheet.blit(
                frame,
                (
                    index % cfg.EXPLOSION_COLUMNS * tile,
                    index // cfg.EXPLOSION_COLUMNS * tile,
                ),
            )
        return sheet


class Renderer:
    """Рисует модель игры, панель состояния, заставку и паузу."""

    def __init__(self, screen: pygame.Surface) -> None:
        """Загрузить шрифты и создать графику после инициализации pygame."""
        self.screen = screen
        self.art = Art()
        self.fonts = {
            size: pygame.font.SysFont(cfg.FONT_NAMES, size)
            for size in (
                cfg.FONT_SMALL,
                cfg.FONT_BODY,
                cfg.FONT_HUD,
                cfg.FONT_TITLE,
                cfg.FONT_MENU,
            )
        }

    def text(
        self,
        value: str,
        position: tuple[int, int],
        size: int = cfg.FONT_BODY,
        color: tuple[int, int, int] = cfg.TEXT_COLOR,
        center: bool = False,
    ) -> None:
        """Нарисовать сглаженный текст с привязкой к левому краю или центру."""
        image = self.fonts[size].render(value, True, color)
        rect = image.get_rect()
        if center:
            rect.midtop = position
        else:
            rect.topleft = position
        self.screen.blit(image, rect)

    def panel(self, rect: pygame.Rect, accent: bool = False) -> None:
        """Нарисовать полупрозрачную панель с тонкой рамкой."""
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            layer, cfg.PANEL_COLOR, layer.get_rect(), border_radius=18
        )
        border = cfg.ACCENT_COLOR if accent else cfg.LINE_COLOR
        pygame.draw.rect(layer, border, layer.get_rect(), 1, border_radius=18)
        self.screen.blit(layer, rect)

    def draw(self, game: Game) -> None:
        """Нарисовать кадр; физические объекты видны только во время игры."""
        self.screen.blit(self.art.background, (0, 0))
        offset = round(game.background_offset)
        self.screen.blit(self.art.foreground, (-offset, 0))
        self.screen.blit(self.art.foreground, (cfg.WIDTH - offset, 0))
        if game.state.value == "playing":
            self.draw_world(game)
        self.draw_hud(game)
        self.draw_controls()
        if game.state.value != "playing":
            self.draw_menu(game)
        elif game.paused:
            self.draw_pause()

    def draw_world(self, game: Game) -> None:
        """Нарисовать астероиды, ракеты, корабль и тайловые эффекты взрывов."""
        for rock in game.asteroids:
            sprite = pygame.transform.rotozoom(
                self.art.rock(rock.variant, rock.radius), -rock.angle, 1
            )
            wrapped_blit(self.screen, sprite, rock.position)
        for missile in game.missiles:
            sprite = pygame.transform.rotate(self.art.missile, -missile.angle)
            wrapped_blit(self.screen, sprite, missile.position)
        ship = game.ship
        if ship is not None:
            source = (
                self.art.ship_thrust if ship.thrusting else self.art.ship_idle
            )
            sprite = pygame.transform.rotozoom(source, -ship.angle, 1)
            wrapped_blit(self.screen, sprite, ship.position)
            if ship.shield > 0:
                ring = pygame.Surface((90, 90), pygame.SRCALPHA)
                alpha = round(
                    125 + 70 * math.sin(ship.shield * cfg.SHIELD_PULSE_RATE)
                )
                pygame.draw.circle(
                    ring, (*cfg.ACCENT_COLOR, alpha), (45, 45), 36, 1
                )
                wrapped_blit(self.screen, ring, ship.position)
        for effect in game.explosions:
            wrapped_blit(
                self.screen,
                self.art.explosion_frames[effect.frame],
                effect.position,
            )

    def draw_hud(self, game: Game) -> None:
        """Нарисовать счётчики, сохраняемые после окончания игры."""
        margin = cfg.HUD_MARGIN
        left = pygame.Rect(margin, margin, cfg.HUD_WIDTH, cfg.HUD_HEIGHT)
        right = left.copy()
        right.right = cfg.WIDTH - margin
        self.panel(left)
        self.panel(right)
        self.text(
            "ЖИЗНИ",
            (left.x + 18, left.y + 11),
            cfg.FONT_SMALL,
            cfg.MUTED_COLOR,
        )
        self.text(str(game.lives), (left.x + 18, left.y + 31), cfg.FONT_HUD)
        for index in range(cfg.INITIAL_LIVES):
            x = left.x + 74 + index * 36
            color = cfg.ACCENT_COLOR if index < game.lives else cfg.LINE_COLOR
            pygame.draw.polygon(
                self.screen,
                color,
                [
                    (x, left.y + 52),
                    (x + 8, left.y + 36),
                    (x + 16, left.y + 52),
                    (x + 8, left.y + 48),
                ],
                2,
            )
        self.text(
            "СЧЁТ",
            (right.x + 18, right.y + 11),
            cfg.FONT_SMALL,
            cfg.MUTED_COLOR,
        )
        self.text(
            f"{game.score:04d}", (right.x + 18, right.y + 31), cfg.FONT_HUD
        )
        self.text(
            "ORBITAL / ARCADE",
            (cfg.WIDTH // 2, margin + 13),
            cfg.FONT_SMALL,
            cfg.ACCENT_COLOR,
            True,
        )
        self.text(
            "АСТЕРОИДЫ",
            (cfg.WIDTH // 2, margin + 37),
            cfg.FONT_SMALL,
            cfg.MUTED_COLOR,
            True,
        )

    def draw_controls(self) -> None:
        """Показать краткую подсказку управления вне центра игрового поля."""
        self.text(
            "← →  поворот     ↑  двигатель     SPACE  огонь     P  пауза",
            (cfg.WIDTH // 2, cfg.FOOTER_Y),
            cfg.FONT_SMALL,
            cfg.MUTED_COLOR,
            True,
        )

    def draw_menu(self, game: Game) -> None:
        """Нарисовать единственный кликабельный прямоугольник заставки."""
        rect = pygame.Rect(cfg.MENU_RECT)
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        self.panel(rect, hovered)
        cx = rect.centerx
        over = game.state.value == "game_over"
        self.text(
            "ПОЛЁТ ЗАВЕРШЁН" if over else "ДОБРО ПОЖАЛОВАТЬ НА БОРТ",
            (cx, rect.y + 29),
            cfg.FONT_SMALL,
            cfg.ACCENT_COLOR,
            True,
        )
        self.text(
            "ASTEROIDS",
            (cx, rect.y + 57),
            cfg.FONT_TITLE,
            cfg.TEXT_COLOR,
            True,
        )
        self.text(
            f"Ваш счёт: {game.score}"
            if over
            else "Космос ближе, чем кажется.",
            (cx, rect.y + 150),
            cfg.FONT_BODY,
            cfg.MUTED_COLOR,
            True,
        )
        button = pygame.Rect(cx - 190, rect.y + 211, 380, 57)
        pygame.draw.rect(
            self.screen, cfg.ACCENT_COLOR, button, border_radius=10
        )
        self.text(
            "ИГРАТЬ СНОВА" if over else "НАЧАТЬ ПОЛЁТ",
            (cx, button.y + 10),
            cfg.FONT_MENU,
            cfg.BG_COLOR,
            True,
        )
        self.text(
            "Нажмите мышью на эту панель",
            (cx, rect.y + 294),
            cfg.FONT_SMALL,
            cfg.MUTED_COLOR,
            True,
        )

    def draw_pause(self) -> None:
        """Показать паузу поверх сохранённого состояния игрового мира."""
        veil = pygame.Surface((cfg.WIDTH, cfg.HEIGHT), pygame.SRCALPHA)
        veil.fill((3, 8, 18, 170))
        self.screen.blit(veil, (0, 0))
        self.text(
            "ПАУЗА",
            (cfg.WIDTH // 2, cfg.HEIGHT // 2 - 48),
            cfg.FONT_TITLE,
            cfg.TEXT_COLOR,
            True,
        )
        self.text(
            "Нажмите P, чтобы продолжить",
            (cfg.WIDTH // 2, cfg.HEIGHT // 2 + 42),
            cfg.FONT_BODY,
            cfg.ACCENT_COLOR,
            True,
        )
