import array
import json
import math
import random

import pygame

WIDTH, HEIGHT = 960, 640

def draw_meter(screen, ship):
    x, y, w, h = 20, 20, 200, 14
    pygame.draw.rect(screen, (40, 40, 60), (x, y, w, h))
    fill = w * ship.energy / ship.max_energy
    color = (220, 70, 70) if ship.exhausted else (90, 200, 255)
    pygame.draw.rect(screen, color, (x, y, fill, h))

def spawn_asteroid(ship, near=600, far=800):
    if ship.vel.length() > 50:
        heading = ship.vel.as_polar()[1]
    else:
        heading = random.uniform(0, 360)
    angle = heading + random.uniform(-60, 60)
    offset = pygame.Vector2(1, 0).rotate(angle) * random.uniform(near, far)
    drift = (-offset).normalize().rotate(random.uniform(-25, 25)) * random.uniform(30, 90)
    return Asteroid(ship.pos + offset, drift, random.randint(14, 40))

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

    def draw(self, screen, camera, vel):
        for x, y, parallax, size, bright in self.stars:
            sx = (x - camera.x * parallax) % WIDTH
            sy = (y - camera.y * parallax) % HEIGHT
            color = (bright, bright, bright)

            tail = vel * parallax * 0.04
            if tail.length() > 3:
                pygame.draw.line(screen, color, (sx, sy), (sx + tail.x, sy + tail.y), size)
            else:
                screen.fill(color, (sx, sy, size, size))

class Asteroid:
    def __init__(self, pos, vel, radius):
        self.pos = pos
        self.vel = vel
        self.radius = radius
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-40, 40)

        count = random.randint(8, 12)
        self.shape = []
        for i in range(count):
            a = 360 / count * i
            r = radius * random.uniform(0.7, 1.15)
            self.shape.append(pygame.Vector2(r, 0).rotate(a))

    def update(self, dt):
        self.pos += self.vel * dt
        self.angle += self.spin * dt

    def draw(self, screen, camera):
        points = [self.pos - camera + p.rotate(self.angle) for p in self.shape]
        pygame.draw.polygon(screen, (140, 130, 120), points, 3)


class Particle:
    def __init__(self, pos, vel, life, color, size):
        self.pos = pos
        self.vel = vel
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size

    def update(self, dt):
        self.pos += self.vel * dt
        self.life -= dt

    def draw(self, screen, camera):
        t = max(0, self.life / self.max_life)
        color = tuple(int(c * t) for c in self.color)
        radius = max(1, int(self.size * t))
        pygame.draw.circle(screen, color, self.pos - camera, radius)

def emit_flam(particles, ship):
    back = pygame.Vector2(-1, 0).rotate(ship.angle)
    for _ in range(2):
        spread = back.rotate(random.uniform(-15, 15))
        vel = ship.vel + spread * random.uniform(150, 250)
        pos = ship.pos + back * 12
        particles.append(Particle(pos, vel, random.uniform(0.25, 0.5), (255, 170, 60), random.randint(2, 4)))

def explode(particles, pos):
    for _ in range(40):
        vel = pygame.Vector2(1, 0).rotate(random.uniform(0, 360)) * random.uniform(40, 320)
        particles.append(Particle(pos.copy(), vel, random.uniform(0.5, 1.2), (255, 200, 120), random.randint(2, 5)))
SAVE_FILE = "drift_save.json"

def load_best():
    try:
        with open(SAVE_FILE) as f:
            return json.load(f)["best"]
    except (OSError, ValueError, KeyError):
        return 0

def save_best(best):
    with open(SAVE_FILE, "w") as f:
        json.dump({"best": best}, f)

def draw_text(screen, font, text, center, color=(230, 230, 255)):
    img = font.render(text, True, color)
    screen.blit(img, img.get_rect(center=center))


SAMPLE_RATE = 44100

def make_sound(samples):
    return pygame.mixer.Sound(buffer=array.array("h", samples))

def make_boost_sound():
    out = []
    for i in range(SAMPLE_RATE // 2):
        t = i / SAMPLE_RATE
        tone = math.sin(2 * math.pi * 70 * t) * 0.5
        hiss = random.uniform(-1, 1) * 0.25
        out.append(int((tone + hiss) * 32767 * 0.4))
    return make_sound(out)

def make_crash_sound():
    n = int(SAMPLE_RATE * 0.7)
    out = []
    smooth = 0
    for i in range(n):
        env = (1 - i / n) ** 2
        smooth = smooth * 0.9 + random.uniform(-1, 1) * 0.1
        out.append(max(-32767, min(32767, int(smooth * env * 32767 * 3))))
    return make_sound(out)


def main():
    pygame.mixer.pre_init(44100, -16, 1)

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Drift")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 36)
    big_font = pygame.font.SysFont(None, 80)

    stars = Starfield()
    best = load_best()

    def reset():
        new_ship = Ship(WIDTH / 2, HEIGHT / 2)
        rocks = [spawn_asteroid(new_ship, 300, 500) for _ in range(6)]
        return new_ship, rocks, 0, new_ship.pos.copy()

    ship, asteroids, spawn_timer, start = reset()
    alive = True
    score = 0
    new_best = False
    particles = []
    shake = 0
    death_vel = pygame.Vector2(0, 0)

    boost_sound = make_boost_sound()
    crash_sound = make_crash_sound()
    hum_on = False

    started = False

    running = True
    while running:
        dt = clock.tick(60) / 1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif not started:
                    started = True
                    ship, asteroids, spawn_timer, start = reset()
                    alive = True
                    score = 0
                    new_best = False
                elif event.key == pygame.K_r:
                    ship, asteroids, spawn_timer, start = reset()
                    particles.clear()
                    alive = True
                    score = 0
                    new_best = False
                    shake = 0

        if started and alive:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT]:
                ship.rotate(-1, dt)
            if keys[pygame.K_RIGHT]:
                ship.rotate(1, dt)
            thrusting = keys[pygame.K_SPACE] and not ship.exhausted
            if keys[pygame.K_SPACE]:
                ship.boost(dt)
                if not ship.exhausted:
                    emit_flam(particles, ship)

            if thrusting and not hum_on:
                boost_sound.play(-1)
                hum_on = True
            elif not thrusting and hum_on:
                boost_sound.fadeout(120)
                hum_on = False
            ship.update(dt)

            distance = ship.pos.distance_to(start)
            score = int(distance / 10)
            difficulty = min(1, distance / 30000)
            spawn_timer -= dt
            if spawn_timer <= 0:
                asteroids.append(spawn_asteroid(ship))
                spawn_timer = 1.0 - 0.7 * difficulty

            for a in asteroids:
                a.update(dt)
            asteroids = [a for a in asteroids if a.pos.distance_to(ship.pos) < 1200]

            for a in asteroids:
                if a.pos.distance_to(ship.pos) < a.radius + 10:
                    alive = False
                    explode(particles, ship.pos)
                    crash_sound.play()
                    boost_sound.stop()
                    hum_on = False
                    shake = 18
                    death_vel = ship.vel.copy()
                    if score > best:
                        best = score
                        new_best = True
                        save_best(best)
                    break

        for p in particles:
            p.update(dt)
        particles = [p for p in particles if p.life > 0]
        shake = max(0, shake - 40 * dt)
        offset = pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)) * shake
        camera = ship.pos - pygame.Vector2(WIDTH / 2, HEIGHT / 2) + offset

        screen.fill((8, 8, 20))

        if not started:
            title_cam = pygame.Vector2(pygame.time.get_ticks() * 0.03, 0)
            stars.draw(screen, title_cam, pygame.Vector2(120, 0))
            draw_text(screen, big_font, "DRIFT", (WIDTH / 2, HEIGHT / 2 - 40))
            draw_text(screen, font, "press any key", (WIDTH / 2, HEIGHT / 2 + 30), (140, 140, 180))
            draw_text(screen, font, f"best {best} km", (WIDTH / 2, HEIGHT / 2 + 70), (140, 140, 180))
        else:
            if not alive:
                death_vel *= 0.92 ** (dt * 60)
            stars.draw(screen, camera, ship.vel if alive else death_vel)
            for a in asteroids:
                a.draw(screen, camera)
            for p in particles:
                p.draw(screen, camera)
            if alive:
                ship.draw(screen, camera)
                draw_meter(screen, ship)

            draw_text(screen, font, f"{score} km", (WIDTH - 90, 30))
            draw_text(screen, font, f"best {best}", (WIDTH - 90, 60), (140, 140, 180))

            if not alive:
                draw_text(screen, big_font, "GAME OVER", (WIDTH / 2, HEIGHT / 2 - 40))
                draw_text(screen, font, f"{score} km", (WIDTH / 2, HEIGHT / 2 + 20))
                if new_best:
                    draw_text(screen, font, "new best!", (WIDTH / 2, HEIGHT / 2 + 55), (255, 220, 90))
                draw_text(screen, font, "press R to retry", (WIDTH / 2, HEIGHT / 2 + 100), (140, 140, 180))

        pygame.display.flip()

    pygame.quit()



if __name__ == "__main__":
    main()
