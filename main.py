import pygame
import random

WIDTH, HEIGHT = 960, 640

def draw_meter(screen, ship):
    x, y, w, h = 20, 20, 200, 14
    pygame.draw.rect(screen, (40, 40, 60), (x, y, w, h))
    fill = w * ship.energy / ship.max_energy
    color = (220, 70, 70) if ship.exhausted else (90, 200, 255)
    pygame.draw.rect(screen, color, (x, y, fill, h))


class Ship:
    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(0, 0)
        self.angle = 0
        self.max_energy = 100
        self.energy = self.max_energy
        self.exhausted = False
        self.recharge_delay = 0
        self.ang_vel = 0

    def rotate(self, direction, dt):
        self.ang_vel += direction * 300 * dt
        self.ang_vel = max(-270, min(270, self.ang_vel))

    def boost(self, dt):
        if self.exhausted:
            return
        push = pygame.Vector2(1, 0).rotate(self.angle)
        self.vel += push * 400 * dt

        self.energy -= 40 * dt
        self.recharge_delay = 0.8
        if self.energy <= 0:
            self.energy = 0
            self.exhausted = True

    def update(self, dt):
        self.angle += self.ang_vel * dt
        self.ang_vel *= 0.997 ** (dt * 60)

        self.pos += self.vel * dt

        if self.recharge_delay > 0:
            self.recharge_delay -= dt
        else:
            self.energy = min(self.max_energy, self.energy + 15 * dt)
            if self.exhausted and self.energy >= 30:
                self.exhausted = False

        self.vel *= 0.999 ** (dt * 60)

    def draw(self, screen, camera):
        points = [pygame.Vector2(18, 0), pygame.Vector2(-12, -10), pygame.Vector2(-12, 10)]
        points = [self.pos - camera + p.rotate(self.angle) for p in points]
        pygame.draw.polygon(screen, (230, 230, 255), points)

class Starfield:
    def __init__(self):
        self.stars = []
        for _ in range(180):
            parallax = random.choice([0.2, 0.4, 0.7])
            self.stars.append((
                random.uniform(0, WIDTH),
                random.uniform(0, HEIGHT),
                parallax,
                1 if parallax < 0.5 else 2,
                int(80 + 175 * parallax),
            ))

    def draw(self, screen, camera):
        for x, y, parallax, size, bright in self.stars:
            sx = (x - camera.x * parallax) % WIDTH
            sy = (y - camera.y * parallax) % HEIGHT
            screen.fill((bright, bright, bright), (sx, sy, size, size))

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Drift")
    clock = pygame.time.Clock()

    ship = Ship(WIDTH / 2, HEIGHT / 2)
    stars = Starfield()

    running = True
    while running:
        dt = clock.tick(60) / 1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            ship.rotate(-1, dt)
        if keys[pygame.K_RIGHT]:
            ship.rotate(1, dt)
        if keys[pygame.K_SPACE]:
            ship.boost(dt)

        ship.update(dt)

        camera = ship.pos - pygame.Vector2(WIDTH / 2, HEIGHT / 2)

        screen.fill((8, 8, 20))
        stars.draw(screen, camera)
        ship.draw(screen, camera)
        draw_meter(screen, ship)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
