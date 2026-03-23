import pygame
import sys
import random

# --- Constants ---
WIDTH, HEIGHT = 800, 600
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
CYAN = (0, 255, 255)
YELLOW = (255, 255, 0)

ORANGE = (255, 165, 0)
NUKE_SPEED = 5

PLAYER_SPEED = 5
BULLET_SPEED = 7
ENEMY_BULLET_SPEED = 4
ENEMY_DROP = 20
ENEMY_COLS = 10
ENEMY_ROWS = 4

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Invaders")
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 24)
big_font = pygame.font.SysFont("consolas", 48)


class Player:
    def __init__(self):
        self.width, self.height = 50, 30
        self.x = WIDTH // 2 - self.width // 2
        self.y = HEIGHT - 60
        self.lives = 3
        self.cooldown = 0

    def draw(self):
        # Ship body
        pygame.draw.rect(screen, GREEN, (self.x, self.y, self.width, self.height))
        # Ship nose
        pygame.draw.polygon(screen, GREEN, [
            (self.x + self.width // 2, self.y - 10),
            (self.x + 10, self.y),
            (self.x + self.width - 10, self.y),
        ])

    def update(self, keys):
        if keys[pygame.K_LEFT] and self.x > 0:
            self.x -= PLAYER_SPEED
        if keys[pygame.K_RIGHT] and self.x < WIDTH - self.width:
            self.x += PLAYER_SPEED
        if self.cooldown > 0:
            self.cooldown -= 1

    def shoot(self):
        if self.cooldown == 0:
            self.cooldown = 15
            return Bullet(self.x + self.width // 2 - 2, self.y - 10, -BULLET_SPEED, CYAN)
        return None

    def rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)


class Bullet:
    def __init__(self, x, y, speed, color):
        self.x, self.y = x, y
        self.speed = speed
        self.color = color
        self.width, self.height = 4, 12

    def update(self):
        self.y += self.speed

    def draw(self):
        pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height))

    def off_screen(self):
        return self.y < -self.height or self.y > HEIGHT

    def rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)


class Enemy:
    def __init__(self, x, y):
        self.width, self.height = 40, 30
        self.x, self.y = x, y

    def draw(self):
        # Body
        pygame.draw.rect(screen, RED, (self.x + 5, self.y + 8, self.width - 10, self.height - 8))
        # Eyes
        pygame.draw.rect(screen, WHITE, (self.x + 10, self.y + 12, 6, 6))
        pygame.draw.rect(screen, WHITE, (self.x + 24, self.y + 12, 6, 6))
        # Antennae
        pygame.draw.line(screen, RED, (self.x + 10, self.y + 8), (self.x + 5, self.y), 2)
        pygame.draw.line(screen, RED, (self.x + 30, self.y + 8), (self.x + 35, self.y), 2)

    def rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)


class Nuke:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.phase = "launch"  # launch -> explode -> done
        self.radius = 0
        self.max_radius = max(WIDTH, HEIGHT)
        self.explode_speed = 12
        self.color = ORANGE

    def update(self):
        if self.phase == "launch":
            self.y -= NUKE_SPEED
            if self.y <= HEIGHT // 3:
                self.phase = "explode"
        elif self.phase == "explode":
            self.radius += self.explode_speed
            if self.radius >= self.max_radius:
                self.phase = "done"

    def draw(self):
        if self.phase == "launch":
            # Draw the nuke projectile
            pygame.draw.rect(screen, ORANGE, (self.x - 4, self.y, 8, 16))
            pygame.draw.polygon(screen, RED, [
                (self.x, self.y - 6),
                (self.x - 4, self.y),
                (self.x + 4, self.y),
            ])
            # Trail
            for i in range(3):
                alpha_color = (255, 100 + i * 40, 0)
                pygame.draw.circle(screen, alpha_color, (self.x, self.y + 20 + i * 8), 4 - i)
        elif self.phase == "explode":
            # Expanding rings
            for i in range(3):
                r = max(0, self.radius - i * 20)
                if r > 0:
                    colors = [WHITE, YELLOW, ORANGE]
                    pygame.draw.circle(screen, colors[i], (self.x, int(self.y)), r, 4)
            # Flash effect in early explosion
            if self.radius < 80:
                flash = pygame.Surface((WIDTH, HEIGHT))
                flash.fill(WHITE)
                flash.set_alpha(max(0, 200 - self.radius * 3))
                screen.blit(flash, (0, 0))

    def is_done(self):
        return self.phase == "done"

    def is_exploding(self):
        return self.phase == "explode"


class FireWipe:
    """Rising fire columns that consume the screen from bottom to top."""
    def __init__(self):
        self.timer = 0
        self.duration = 120  # frames (~2 seconds)
        self.done = False
        # Create flame columns with slight random height offsets
        self.columns = []
        col_width = 10
        for x in range(0, WIDTH, col_width):
            offset = random.randint(0, 30)
            self.columns.append({"x": x, "w": col_width, "offset": offset})

    def update(self):
        self.timer += 1
        if self.timer >= self.duration + 30:  # extra frames for full burn
            self.done = True

    def draw(self):
        progress = min(self.timer / self.duration, 1.0)
        fire_top = HEIGHT - int(progress * (HEIGHT + 60))

        for col in self.columns:
            col_top = fire_top + col["offset"]
            col_h = HEIGHT - col_top
            if col_h <= 0:
                continue

            # Draw flame layers per column (red base, orange mid, yellow tip)
            # Red base
            pygame.draw.rect(screen, RED, (col["x"], col_top + 20, col["w"], max(0, col_h - 20)))
            # Orange middle
            pygame.draw.rect(screen, ORANGE, (col["x"], col_top + 10, col["w"], min(40, max(0, col_h - 10))))
            # Yellow tip
            pygame.draw.rect(screen, YELLOW, (col["x"], col_top, col["w"], min(20, col_h)))

            # Flickering particles at the tips
            if random.random() < 0.4:
                px = col["x"] + random.randint(0, col["w"])
                py = col_top + random.randint(-15, 5)
                size = random.randint(2, 5)
                color = random.choice([YELLOW, ORANGE, WHITE])
                pygame.draw.circle(screen, color, (px, py), size)

        # Once fire covers the screen, fill solid red-orange then fade to black
        if progress >= 1.0:
            fade_progress = min((self.timer - self.duration) / 30, 1.0)
            overlay = pygame.Surface((WIDTH, HEIGHT))
            r = int(255 * (1 - fade_progress))
            g = int(80 * (1 - fade_progress))
            overlay.fill((r, g, 0))
            overlay.set_alpha(int(255 * (1 - fade_progress * 0.5)))
            screen.blit(overlay, (0, 0))

    def is_done(self):
        return self.done


class Game:
    def __init__(self):
        self.player = Player()
        self.bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.score = 0
        self.enemy_dir = 1  # 1 = right, -1 = left
        self.enemy_speed = 1
        self.game_over = False
        self.win = False
        self.nuke = None
        self.nukes_left = 1
        self.fire_wipe = None
        self.show_win_screen = False
        self.spawn_enemies()

    def spawn_enemies(self):
        self.enemies = []
        for row in range(ENEMY_ROWS):
            for col in range(ENEMY_COLS):
                x = 60 + col * 65
                y = 40 + row * 50
                self.enemies.append(Enemy(x, y))

    def update(self):
        # Update fire wipe even when game is paused
        if self.fire_wipe:
            self.fire_wipe.update()
            if self.fire_wipe.is_done():
                self.fire_wipe = None
                self.game_over = True
                self.win = True
                self.show_win_screen = True
            return

        if self.game_over:
            return

        keys = pygame.key.get_pressed()
        self.player.update(keys)

        if keys[pygame.K_SPACE]:
            bullet = self.player.shoot()
            if bullet:
                self.bullets.append(bullet)

        if keys[pygame.K_n] and self.nuke is None and self.nukes_left > 0:
            self.nukes_left -= 1
            self.nuke = Nuke(self.player.x + self.player.width // 2, self.player.y)

        # Update nuke
        if self.nuke:
            self.nuke.update()
            if self.nuke.is_exploding():
                # Wipe all enemies and enemy bullets
                self.score += len(self.enemies) * 10
                self.enemies.clear()
                self.enemy_bullets.clear()
            if self.nuke.is_done():
                self.nuke = None

        # Update player bullets
        for b in self.bullets:
            b.update()
        self.bullets = [b for b in self.bullets if not b.off_screen()]

        # Update enemy bullets
        for b in self.enemy_bullets:
            b.update()
        self.enemy_bullets = [b for b in self.enemy_bullets if not b.off_screen()]

        # Move enemies
        move_down = False
        for e in self.enemies:
            e.x += self.enemy_speed * self.enemy_dir
        for e in self.enemies:
            if e.x + e.width >= WIDTH or e.x <= 0:
                move_down = True
                break
        if move_down:
            self.enemy_dir *= -1
            for e in self.enemies:
                e.y += ENEMY_DROP

        # Enemy shooting
        if self.enemies and random.random() < 0.02:
            shooter = random.choice(self.enemies)
            self.enemy_bullets.append(
                Bullet(shooter.x + shooter.width // 2 - 2, shooter.y + shooter.height, ENEMY_BULLET_SPEED, YELLOW)
            )

        # Bullet-enemy collisions
        new_enemies = []
        for e in self.enemies:
            hit = False
            for b in self.bullets:
                if b.rect().colliderect(e.rect()):
                    hit = True
                    self.score += 10
                    self.bullets.remove(b)
                    break
            if not hit:
                new_enemies.append(e)
        self.enemies = new_enemies

        # Enemy bullet-player collisions
        for b in self.enemy_bullets:
            if b.rect().colliderect(self.player.rect()):
                self.player.lives -= 1
                self.enemy_bullets.remove(b)
                if self.player.lives <= 0:
                    self.game_over = True
                break

        # Enemies reach bottom
        for e in self.enemies:
            if e.y + e.height >= self.player.y:
                self.game_over = True
                break

        # Win condition — trigger fire wipe
        if not self.enemies and not self.win and self.fire_wipe is None:
            self.fire_wipe = FireWipe()

    def draw(self):
        screen.fill(BLACK)

        # Draw stars
        random.seed(42)
        for _ in range(80):
            sx = random.randint(0, WIDTH)
            sy = random.randint(0, HEIGHT)
            screen.set_at((sx, sy), WHITE)
        random.seed()

        self.player.draw()
        for b in self.bullets:
            b.draw()
        for b in self.enemy_bullets:
            b.draw()
        for e in self.enemies:
            e.draw()

        # Draw nuke
        if self.nuke:
            self.nuke.draw()

        # Draw fire wipe
        if self.fire_wipe:
            self.fire_wipe.draw()

        # HUD
        score_text = font.render(f"Score: {self.score}", True, WHITE)
        lives_text = font.render(f"Lives: {self.player.lives}", True, WHITE)
        nuke_text = font.render(f"Nukes: {self.nukes_left}", True, ORANGE)
        screen.blit(score_text, (10, HEIGHT - 30))
        screen.blit(nuke_text, (WIDTH // 2 - nuke_text.get_width() // 2, HEIGHT - 30))
        screen.blit(lives_text, (WIDTH - 150, HEIGHT - 30))

        if self.game_over:
            if self.show_win_screen:
                msg = "YOU WIN!"
                color = GREEN
            else:
                msg = "GAME OVER"
                color = RED
            text = big_font.render(msg, True, color)
            screen.blit(text, (WIDTH // 2 - text.get_width() // 2, HEIGHT // 2 - 40))
            restart_text = font.render("Press R to restart or Q to quit", True, WHITE)
            screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2 + 20))

        pygame.display.flip()


def main():
    game = Game()

    while True:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if game.game_over:
                    if event.key == pygame.K_r:
                        game = Game()
                    elif event.key == pygame.K_q:
                        pygame.quit()
                        sys.exit()

        game.update()
        game.draw()


if __name__ == "__main__":
    main()
