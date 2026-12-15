import pygame

WIDTH, HEIGHT = 960, 640


class Ship:
    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(0, 0)
        self.angle = 0

    def rotate(self, direction, dt):
        self.angle += direction * 180 * dt

    def boost(self, dt):
        push = pygame.Vector2(1, 0).rotate(self.angle)
        self.vel += push * 400 * dt

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= 0.999 ** (dt * 60)

    def draw(self, screen):
        points = [pygame.Vector2(18, 0), pygame.Vector2(-12, -10), pygame.Vector2(-12, 10)]
        points = [self.pos + p.rotate(self.angle) for p in points]
        pygame.draw.polygon(screen, (230, 230, 255), points)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Drift")
    clock = pygame.time.Clock()

    ship = Ship(WIDTH / 2, HEIGHT / 2)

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

        screen.fill((8, 8, 20))
        ship.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
