"""The Last Supper - letter animation (pygame + numpy, text characters only).

Every cell is a tiny character whose colour and density are sampled from the
painting. The scene resolves outward from the central figure, then lives:
candlelight flicker, a pulsing halo, drifting sky in the windows, dust in the light.
Esc or Q quits.
"""

import math
import os
import random

import numpy as np
import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "last_supper.png")

COLS, ROWS = 330, 141
CELL_W, CELL_H = 4, 7
FONT_PX = 7
WIDTH, HEIGHT = COLS * CELL_W, ROWS * CELL_H
FPS = 30
ASPECT = CELL_H / CELL_W

# dark -> bright (black background: more ink reads brighter)
RAMP = " `'.,:;~-=+*<>ivcnuwoeaSZXUPOG$%&8AKHD#RBQNWM@"
NR = len(RAMP)

BG = (6, 5, 8)
WARM = np.array([1.00, 0.84, 0.56], dtype=np.float32)
FLASH = np.array([1.00, 0.95, 0.86], dtype=np.float32)

# key positions as fractions of the frame
JX, JY = 0.500, 0.265          # central figure's head
WINDOWS = [(0.248, 0.330), (0.425, 0.575), (0.668, 0.752)]
WIN_Y = (0.13, 0.37)
TABLE_Y = (0.53, 0.75)


def box_blur(a, r):
    out = a.copy()
    for axis in (0, 1):
        acc = np.zeros_like(out)
        for d in range(-r, r + 1):
            acc += np.roll(out, d, axis=axis)
        out = acc / (2 * r + 1)
    return out


def load_scene():
    img = pygame.image.load(IMG).convert()
    small = pygame.transform.smoothscale(img, (COLS, ROWS))
    rgb = pygame.surfarray.array3d(small).swapaxes(0, 1).astype(np.float32) / 255.0
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    sharp = np.clip(lum + 0.75 * (lum - box_blur(lum, 2)), 0.0, 1.0)   # crisp detail
    lum_c = sharp ** 0.78
    gray = lum[..., None]
    col = np.clip(gray + (rgb - gray) * 1.28, 0.0, 1.0)               # richer colour
    col = np.clip(col * 1.42 + 0.03, 0.0, 1.0)                          # glyphs are thin: lift
    return lum_c.astype(np.float32), col.astype(np.float32)


class Mote:
    def __init__(self):
        self.reset(True)

    def reset(self, first=False):
        wx0, wx1 = WINDOWS[1]
        self.x = random.uniform(wx0 - 0.06, wx1 + 0.06) * COLS
        self.y = random.uniform(WIN_Y[0], TABLE_Y[1]) * ROWS if first else WIN_Y[0] * ROWS
        self.vx = random.uniform(-0.05, 0.05)
        self.vy = random.uniform(0.04, 0.13)
        self.ph = random.uniform(0, math.tau)
        self.b = random.uniform(0.25, 0.6)

    def step(self, t):
        self.x += self.vx + math.sin(t * 0.7 + self.ph) * 0.06
        self.y += self.vy
        if self.y > TABLE_Y[0] * ROWS:
            self.reset()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("The Last Supper - letter animation")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("menlo,dejavusansmono,consolas,monospace", FONT_PX, bold=True)
    glyphs = [font.render(c, True, (255, 255, 255)) for c in RAMP]

    lum, col = load_scene()

    YY, XX = np.mgrid[0:ROWS, 0:COLS].astype(np.float32)
    fx, fy = XX / COLS, YY / ROWS

    # reveal: radiates out from the central figure, ragged edge
    rng = np.random.default_rng(3)
    dist = np.hypot((XX - JX * COLS), (YY - JY * ROWS) * ASPECT) / (COLS * 0.62)
    reveal_t = 0.4 + dist * 6.0 + rng.random((ROWS, COLS), dtype=np.float32) * 0.9

    # halo around the head
    hd = np.hypot(XX - JX * COLS, (YY - JY * ROWS) * ASPECT) / (COLS * 0.055)
    halo = np.exp(-hd * hd).astype(np.float32)
    halo_ring = np.exp(-((hd - 1.15) ** 2) / 0.05).astype(np.float32)

    # windows
    win = np.zeros((ROWS, COLS), dtype=np.float32)
    for x0, x1 in WINDOWS:
        win[(fx >= x0) & (fx <= x1) & (fy >= WIN_Y[0]) & (fy <= WIN_Y[1])] = 1.0
    sky = win * (fy < (WIN_Y[0] + (WIN_Y[1] - WIN_Y[0]) * 0.45))

    # table lit by candlelight
    tmid = (TABLE_Y[0] + TABLE_Y[1]) / 2
    table = np.exp(-((fy - tmid) / 0.09) ** 2).astype(np.float32)

    motes = [Mote() for _ in range(140)]
    posx = [x * CELL_W for x in range(COLS)]
    posy = [y * CELL_H for y in range(ROWS)]

    glyph_layer = pygame.Surface((WIDTH, HEIGHT))
    t = 0.0
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        t += dt
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False

        flicker = 1.0 + 0.035 * math.sin(t * 7.3) + 0.022 * math.sin(t * 12.9 + 1.0) \
            + 0.018 * math.sin(t * 3.1 + 2.0)
        pulse = 0.30 + 0.10 * math.sin(t * 1.6)

        clouds = 0.10 * np.sin(XX * 0.16 + t * 0.55) * np.sin(YY * 0.34 - t * 0.35) \
            + 0.06 * np.sin(XX * 0.05 - t * 0.25 + YY * 0.11)
        b = lum * flicker
        b += halo * pulse * 0.55 + halo_ring * pulse * 0.35
        b += table * 0.07 * (flicker - 0.95) * 8.0
        b += sky * clouds

        dust = np.zeros((ROWS, COLS), dtype=np.float32)
        for m in motes:
            m.step(t)
            xi, yi = int(m.x), int(m.y)
            if 0 <= xi < COLS and 0 <= yi < ROWS:
                dust[yi, xi] += m.b * (0.6 + 0.4 * math.sin(t * 2.0 + m.ph))
        b += dust
        b = np.clip(b, 0.0, 1.0)

        idx = (b * (NR - 1)).astype(np.int16)
        shimmer = rng.random((ROWS, COLS), dtype=np.float32) < 0.015
        idx = np.where(shimmer, np.clip(idx + rng.integers(-2, 3, (ROWS, COLS)), 0, NR - 1), idx)

        age = t - reveal_t
        hidden = age < 0.0
        fresh = (age >= 0.0) & (age < 0.35)
        idx = np.where(fresh, rng.integers(NR - 12, NR, (ROWS, COLS)), idx)
        idx[hidden] = 0

        c = col * flicker
        c += halo[..., None] * (pulse * 0.6) * WARM
        c += (table * 0.05)[..., None] * WARM
        c += (sky * clouds * 0.6)[..., None] * np.array([0.55, 0.7, 1.0], dtype=np.float32)
        c += dust[..., None] * WARM
        k = np.where(fresh, 1.0 - age / 0.35, 0.0)[..., None]
        c = c * (1.0 - k) + FLASH * k
        c = np.clip(c * 255.0, 0, 255).astype(np.uint8)

        ys, xs = np.nonzero(idx > 0)
        seq = [(glyphs[g], (posx[x], posy[y]))
               for g, x, y in zip(idx[ys, xs].tolist(), xs.tolist(), ys.tolist())]
        glyph_layer.fill((0, 0, 0))
        glyph_layer.blits(seq, doreturn=False)

        color_surf = pygame.surfarray.make_surface(c.swapaxes(0, 1))
        color_surf = pygame.transform.scale(color_surf, (WIDTH, HEIGHT))
        glyph_layer.blit(color_surf, (0, 0), special_flags=pygame.BLEND_MULT)

        screen.fill(BG)
        screen.blit(glyph_layer, (0, 0), special_flags=pygame.BLEND_ADD)

        small = pygame.transform.smoothscale(screen, (WIDTH // 7, HEIGHT // 7))
        small = pygame.transform.smoothscale(small, (WIDTH // 14, HEIGHT // 14))
        glow = pygame.transform.smoothscale(small, (WIDTH, HEIGHT))
        glow.set_alpha(96)
        screen.blit(glow, (0, 0), special_flags=pygame.BLEND_ADD)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
