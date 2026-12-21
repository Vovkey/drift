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

def ahead_offset(ship, near, far, spread = 60):
    if ship.vel.length() > 50:
        heading = ship.vel.as_polar()[1]
    else:
        heading = random.uniform(0, 360)
    angle = heading + random.uniform(-spread, spread)
    return pygame.Vector2(1, 0).rotate(angle) * random.uniform(near, far)

def spawn_pickup(ship):
    offset = ahead_offset(ship, 450, 700, spread=40)
    drift = (-offset).normalize() * random.uniform(10, 30)
    kind = "shield" if random.random() < 0.3 else "energy"
    return Pickup(ship.pos + offset, drift, kind)

def spawn_comet(ship, difficulty):
    offset = ahead_offset(ship, 550, 800, spread=35)
    speed = random.uniform(180, 260) * (1 + 0.4 * difficulty)
    drift = (-offset).normalize().rotate(random.uniform(-15, 15)) * speed
    return Comet(ship.pos + offset, drift, random.uniform(6, 11))

def spawn_wave(ship):
    if ship.vel.length() > 50:
        heading = ship.vel.as_polar()[1]
    else:
        heading = 0
    forward = pygame.Vector2(1, 0).rotate(heading)
    side = pygame.Vector2(0, 1).rotate(heading)
    gap = random.randint(-2, 2)
    rocks = []
    for i in range(-4, 5):
        if i == gap:
            continue
        offset = forward * random.uniform(700, 850) + side * (i * 130 + random.uniform(-25, 25))
        drift = -forward * random.uniform(25, 45)
        rocks.append(Asteroid(ship.pos + offset, drift, random.randint(22, 36)))
    return rocks

def spawn_gate(ship):
    offset = ahead_offset(ship, 600, 900, spread=25)
    angle = offset.as_polar()[1]
    return Gate(ship.pos + offset, angle)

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
        self.shield = False
        self.invuln = 0.0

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

    def brake(self, dt):
        self.vel *= 0.95 ** (dt * 60)

    def refill(self, amount):
        self.energy = min(self.max_energy, self.energy + amount)
        self.recharge_delay = 0
        if self.exhausted and self.energy >= 30:
            self.exhausted = False

    def update(self, dt):
        if self.invuln > 0:
            self.invuln -= dt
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
        if self.shield:
            pygame.draw.circle(screen, (255, 210, 90), self.pos - camera, 26, 2)
        elif self.invuln > 0:
            pygame.draw.circle(screen, (150, 150, 190), self.pos - camera, 26, 1)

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
        self.grazed = False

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

class Comet:
    def __init__(self, pos, vel, radius):
        self.pos = pos
        self.vel = vel
        self.radius = radius
        self.age = 0

    def update(self, dt):
        self.pos += self.vel * dt
        self.age += dt

    def draw(self, screen, camera):
        center = self.pos - camera
        speed = self.vel.length()
        if speed > 0:
            tail_len = min(70, speed * 0.25)
            back = -self.vel / speed
            for i, color in enumerate([(120, 60, 40), (200, 110, 60), (255, 180, 100)]):
                start = center + back * tail_len * (i + 1) / 3
                pygame.draw.line(screen, color, start, center, 4 - i)
        pulse = 0.85 + 0.15 * math.sin(self.age * 14)
        pygame.draw.circle(screen, (255, 225, 170), center, int(self.radius * pulse))
        pygame.draw.circle(screen, (255, 150, 80), center, int(self.radius * pulse), 2)

class Gate:
    def __init__(self, pos, angle):
        self.pos = pos
        self.angle = angle
        self.radius = 70
        self.age = 0
        self.used = False

    def update(self, dt):
        self.pos += pygame.Vector2(1, 0).rotate(self.angle) * 20* dt
        self.age += dt

    def draw(self, screen, camera):
        center = self.pos - camera
        for i in range(3):
            r = self.radius - i * 10
            color = (80 + i * 40, 140 + i * 30, 255 - i * 25)
            pygame.draw.circle(screen, color, center, r, 2)
        spin = self.age * 60
        for i in range(6):
            p = center + pygame.Vector2(1, 0).rotate(spin + i * 60) * self.radius
            pygame.draw.circle(screen, (200, 230, 255), p, 3)

class Pickup:
    def __init__(self, pos, vel, kind="energy"):
        self.pos = pos
        self.vel = vel
        self.radius = 12
        self.age = 0
        self.kind = kind
        self.color = (90, 255, 210) if kind == "energy" else (255, 210, 90)

    def update(self, dt):
        self.pos += self.vel * dt
        self.age += dt

    def draw(self, screen, camera):
        center = self.pos - camera
        pulse = 1 + 0.15 * math.sin(self.age * 6)
        r = self.radius * pulse
        pygame.draw.circle(screen, self.color, center, int(r + 5), 1)
        pygame.draw.circle(screen, self.color, center, int(r), 2)
        if self.kind == "energy":
            diamond = [
                center + pygame.Vector2(0, -r * 0.55),
                center + pygame.Vector2(r * 0.55, 0),
                center + pygame.Vector2(0, r * 0.55),
                center + pygame.Vector2(-r * 0.55, 0),
            ]
            pygame.draw.polygon(screen, self.color, diamond)
        else:
            hexagon = [center + pygame.Vector2(r * 0.55, 0).rotate(60 * i + 30) for i in range(6)]
            pygame.draw.polygon(screen, self.color, hexagon, 2)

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

class Popup:
    def __init__(self, pos, text, color=(255, 220, 90)):
        self.pos = pos.copy()
        self.text = text
        self.color = color
        self.life = 0.8

    def update(self, dt):
        self.pos.y -= 45 * dt
        self.life -= dt

    def draw(self, screen, camera, font):
        t = max(0, self.life / 0.8)
        img = font.render(self.text, True, (
            int(self.color[0] * t),
            int(self.color[1] * t),
            int(self.color[2] * t),
        ))
        screen.blit(img, img.get_rect(center=self.pos - camera))

class Shock:
    def __init__(self, pos, color=(255, 210, 90)):
        self.pos = pos.copy()
        self.color = color
        self.radius = 20
        self.life = 0.45

    def update(self, dt):
        self.radius += 420 * dt
        self.life -= dt

    def draw(self, screen, camera):
        t = max(0, self.life / 0.45)
        color = tuple(int(c * t) for c in self.color)
        pygame.draw.circle(screen, color, self.pos - camera, int(self.radius), 2)

def emit_flam(particles, ship):
    back = pygame.Vector2(-1, 0).rotate(ship.angle)
    for _ in range(2):
        spread = back.rotate(random.uniform(-15, 15))
        vel = ship.vel + spread * random.uniform(150, 250)
        pos = ship.pos + back * 12
        particles.append(Particle(pos, vel, random.uniform(0.25, 0.5), (255, 170, 60), random.randint(2, 4)))

def emit_brake(particles, ship):
    back = pygame.Vector2(-1, 0).rotate(ship.angle)
    for _ in range(2):
        spread = back.rotate(random.uniform(-40, 40))
        vel = ship.vel * 0.4 + spread * random.uniform(80, 160)
        pos = ship.pos + spread * 12
        particles.append(Particle(pos, vel, random.uniform(0.15, 0.3), (150, 190, 255), random.randint(1, 3)))

def explode(particles, pos):
    for _ in range(40):
        vel = pygame.Vector2(1, 0).rotate(random.uniform(0, 360)) * random.uniform(40, 320)
        particles.append(Particle(pos.copy(), vel, random.uniform(0.5, 1.2), (255, 200, 120), random.randint(2, 5)))

def sparkle(particles, pos, color=(90, 255, 210)):
    for _ in range(14):
        vel = pygame.Vector2(1, 0).rotate(random.uniform(0, 360)) * random.uniform(30, 140)
        particles.append(Particle(pos.copy(), vel, random.uniform(0.3, 0.7), color, random.randint(2, 4)))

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

def make_pickup_sound():
    n = int(SAMPLE_RATE * 0.18)
    out = []
    phase = 0
    for i in range(n):
        p = i / n
        freq = 660 + 440 * p
        phase += 2 * math.pi * freq / SAMPLE_RATE
        env = (1 - p) ** 1.5
        out.append(int(math.sin(phase) * env * 32767 * 0.3))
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
        return new_ship, rocks, [], [], 0, 2.0, 1.5, new_ship.pos.copy()
    ship, asteroids, comets, pickups, spawn_timer, comet_timer, pickup_timer, start = reset()
    alive = True
    score = 0
    new_best = False
    particles = []
    popups = []
    gates = []
    gate_timer = 6.0
    shoks = []
    shake = 0
    death_vel = pygame.Vector2(0, 0)

    combo = 0
    combo_timer = 0.0
    bonus = 0
    wave_at = 12000

    boost_sound = make_boost_sound()
    crash_sound = make_crash_sound()
    pickup_sound = make_pickup_sound()
    hum_on = False

    started = False
    paused = False

    running = True
    while running:
        dt = clock.tick(60) / 1000

        if paused:
            dt = 0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif not started:
                    started = True
                    ship, asteroids, comets, pickups, spawn_timer, comet_timer, pickup_timer, start= reset()
                    alive = True
                    popups.clear()
                    gates.clear()
                    gate_timer = 6.0
                    shoks = []
                    score = 0
                    new_best = False
                elif event.key == pygame.K_r:
                    ship, asteroids, comets, pickups, spawn_timer, comet_timer, pickup_timer, start = reset()
                    particles.clear()
                    alive = True
                    score = 0
                    new_best = False
                    shake = 0
                    paused = False
                    combo = 0
                    combo_timer = 0.0
                    bonus = 0
                    wave_at = 12000
                    popups.clear()
                    gates.clear()
                    gate_timer = 6.0
                elif event.key == pygame.K_p and alive:
                    paused = not paused

        if started and alive:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                ship.rotate(-1, dt)
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                ship.rotate(1, dt)
            thrusting = keys[pygame.K_SPACE] and not ship.exhausted
            if keys[pygame.K_SPACE]:
                ship.boost(dt)
                if not ship.exhausted:
                    emit_flam(particles, ship)
            if (keys[pygame.K_DOWN] or keys[pygame.K_s]) and ship.vel.length() > 30:
                ship.brake(dt)
                emit_brake(particles, ship)

            if thrusting and not hum_on:
                boost_sound.play(-1)
                hum_on = True
            elif not thrusting and hum_on:
                boost_sound.fadeout(120)
                hum_on = False
            ship.update(dt)

            distance = ship.pos.distance_to(start)
            score = int(distance / 10) + bonus
            difficulty = min(1, distance / 30000)
            if distance >= wave_at:
                asteroids.extend(spawn_wave(ship))
                wave_at += 12000
                shake = max(shake, 6)

            spawn_timer -= dt
            if spawn_timer <= 0:
                asteroids.append(spawn_asteroid(ship))
                spawn_timer = 1.0 - 0.7 * difficulty

            for a in asteroids:
                a.update(dt)
            asteroids = [a for a in asteroids if a.pos.distance_to(ship.pos) < 1200]

            for a in asteroids:
                if not a.grazed:
                    d = a.pos.distance_to(ship.pos)
                    if a.radius + 10 <= d < a.radius + 42:
                        a.grazed = True
                        combo = min(combo + 1, 8)
                        combo_timer = 2.5
                        bonus += int(50 * (1 + combo * 0.5))
                        popups.append(Popup(a.pos, f"+{int(50 * (1 + combo * 0.5))}"))
                        sparkle(particles, (a.pos + ship.pos) / 2, (230, 230, 255))

            if combo > 0:
                combo_timer -= dt
                if combo_timer <= 0:
                    combo = 0

            pickup_timer -= dt
            if pickup_timer <= 0:
                pickups.append(spawn_pickup(ship))
                pickup_timer = random.uniform(3.5, 6.0)

            if distance > 3000:
                comet_timer -= dt
                if comet_timer <= 0:
                    comets.append(spawn_comet(ship, difficulty))
                    comet_timer = random.uniform(2.4, 4.2) - 1.2 * difficulty

            for c in comets:
                c.update(dt)
            comets = [c for c in comets if c.pos.distance_to(ship.pos) < 1200]

            for p in pickups:
                p.update(dt)
            pickups = [p for p in pickups if p.pos.distance_to(ship.pos) < 1200]

            for p in pickups:
                pull = ship.pos - p.pos
                if 0 < pull.length() < 180:
                    p.vel += pull.normalize() * 900 * dt
                    p.vel *= 0.94 ** (dt * 60)

            for p in pickups:
                if p.pos.distance_to(ship.pos) < p.radius + 12:
                    if p.kind == "shield":
                        ship.shield = True
                        popups.append(Popup(p.pos, "SHIELD", (255, 210, 90)))
                    else:
                        ship.refill(40)
                        popups.append(Popup(p.pos, "+40", (90, 255, 210)))
                    sparkle(particles, p.pos, p.color)
                    pickup_sound.play()
                    pickups.remove(p)
                    break

            gate_timer -= dt
            if gate_timer <= 0 and distance > 1500:
                gates.append(spawn_gate(ship))
                gate_timer = random.uniform(9.0, 15.0)

            for g in gates:
                g.update(dt)
            gates = [g for g in gates if g.pos.distance_to(ship.pos) < 1400]

            for g in gates:
                if not g.used and g.pos.distance_to(ship.pos) < 30:
                    g.used = True
                    bonus += 150
                    ship.refill(25)
                    popups.append(Popup(g.pos, "+150", (140, 200, 255)))
                    sparkle(particles, g.pos, (140, 200, 255))
                    pickup_sound.play()


            hitter = None
            for a in asteroids:
                if a.pos.distance_to(ship.pos) < a.radius + 10:
                    hitter = a
                    break

            if hitter is None:
                for c in comets:
                    if c.pos.distance_to(ship.pos) < c.radius + 8:
                        hitter = c
                        break

            if hitter is not None and ship.invuln <= 0:
                if ship.shield:
                    ship.shield = False
                    popups.append(Popup(ship.pos, "BLOCKED", (255, 210, 90)))
                    ship.invuln = 1.0
                    shoks.append(Shock(ship.pos))

                    for a in asteroids:
                        away = a.pos - ship.pos
                        if a is not hitter and 0 < away.length() < 260:
                            a.vel += away.normalize() * 160

                    if hitter in asteroids:
                        asteroids.remove(hitter)
                        if hitter.radius >= 30:
                            push = hitter.pos - ship.pos
                            if push.length() < 0:
                                push = push.normalize()
                            else:
                                push = pygame.Vector2(1, 0).rotate(ship.angle)
                            for s in (-1, 1):
                                side = push.rotate(55 * s)
                                shard = Asteroid(hitter.pos.copy(), hitter.vel * 0.5 + side * 130, random.randint(12, 18))
                                shard.grazed = True
                                asteroids.append(shard)
                    else:
                        comets.remove(hitter)
                    explode(particles, hitter.pos)
                    sparkle(particles, ship.pos, (255, 210, 90))
                    crash_sound.play()
                    shake = 10
                    ship.vel *= 0.6
                else:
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


        for p in particles:
            p.update(dt)
        particles = [p for p in particles if p.life > 0]
        for p in popups:
            p.update(dt)
        popups = [p for p in popups if p.life > 0]
        for s in shoks:
            s.update(dt)
        shoks = [s for s in shoks if s.life > 0]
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
            for p in pickups:
                p.draw(screen, camera)
            for a in asteroids:
                a.draw(screen, camera)
            for c in comets:
                c.draw(screen, camera)
            for p in particles:
                p.draw(screen, camera)
            for p in popups:
                p.draw(screen, camera, font)
            for s in shoks:
                s.draw(screen, camera)
            for g in gates:
                g.draw(screen, camera)
            if alive:
                ship.draw(screen, camera)
                draw_meter(screen, ship)
            if paused:
                draw_text(screen, big_font, "PAUSED", (WIDTH / 2, HEIGHT / 2 - 40))
                draw_text(screen, font, "press P to resume", (WIDTH / 2, HEIGHT / 2 + 20), (140, 140, 180))

            draw_text(screen, font, f"{score} km", (WIDTH - 90, 30))
            draw_text(screen, font, f"best {best}", (WIDTH - 90, 60), (140, 140, 180))

            if  combo > 0:
                draw_text(screen, font, f"x{1 + combo * 0.5:.1f}", (WIDTH - 90, 90), (255, 220, 90))
                bar_w = int(70 * max(0, combo_timer / 2.5))
                pygame.draw.rect(screen, (40, 40, 60), (WIDTH - 125, 112, 70, 5))
                pygame.draw.rect(screen, (255, 220, 90), (WIDTH - 125, 112, bar_w, 5))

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
