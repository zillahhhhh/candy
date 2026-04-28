import pygame
import sys
import math
import random

pygame.init()

# ── constants ──────────────────────────────────────────────────────────────────
TILE = 40
COLS, ROWS = 19, 15
W, H = COLS * TILE, ROWS * TILE + 60          # +60 for HUD
FPS  = 60

# colours
C_BG        = (255, 182, 215)   # cotton-candy pink bg
C_WALL      = (180,  60, 120)   # deep magenta walls
C_WALL_TOP  = (220,  90, 150)
C_FLOOR     = (255, 220, 240)
C_FLOOR2    = (255, 200, 230)
C_CROWN     = (255, 215,   0)
C_PINK_LT   = (255, 150, 200)
C_PINK_DK   = (210,  80, 140)
C_WHITE     = (255, 255, 255)
C_BLACK     = (  0,   0,   0)
C_YELLOW    = (255, 220,  50)
C_KEY       = (255, 215,  0)
C_DOOR_CL   = (255, 120, 180)   # door closed
C_DOOR_OP   = ( 80, 200, 80)    # door open
C_BLOCK     = (150, 200, 255)
C_ZOMBIE    = (160, 210, 120)
C_ZOM2      = ( 80, 150,  60)
C_EYE       = ( 50, 200,  50)   # glowing green eyes
C_HUD       = ( 90,  20,  60)
C_CANDY_R   = (255,  80, 100)
C_CANDY_B   = ( 80, 180, 255)
C_CANDY_G   = (120, 220, 100)

# Face skin color - light brown
C_SKIN      = (255, 230, 210)
C_SKIN_DARK = (235, 200, 180)

# tile IDs
FLOOR  = 0
WALL   = 1
KEY    = 2
DOOR   = 3
CANDY  = 4          # collectible treat (bonus score)

# ── level maps  (19 × 15) ──────────────────────────────────────────────────────
def parse_map(raw):
    legend = {'W': WALL, '_': FLOOR, 'K': KEY, 'D': DOOR, 'C': CANDY}
    return [[legend[ch] for ch in row] for row in raw]

LEVELS = [
    parse_map([
        "WWWWWWWWWWWWWWWWWWW",
        "W___C_W___W___C___W",
        "W_WWW_W_W_W_WWW_W_W",
        "W_____K___D_______W",
        "W_WWW_W_W_W_W_WWW_W",
        "W___C_W___W___C___W",
        "WWWWW_WWWWWWW_WWWWW",
        "W___C___W_C_W___C_W",
        "W_WWW_W___W_W_WWW_W",
        "W_____WWW_W_W_____W",
        "W_WWW___W___W_WWW_W",
        "W___C_W_C_W_W___C_W",
        "WWWWW_WWWWW_WWWWWWW",
        "W_________________W",
        "WWWWWWWWWWWWWWWWWWW",
    ]),
    parse_map([
        "WWWWWWWWWWWWWWWWWWW",
        "W_________________W",
        "W_WWWWW_WWWWWWW_W_W",
        "W_W___W_C___C_W_W_W",
        "W_W_W_WWWWW_W_W_W_W",
        "W_W_W_____K_W_W_W_W",
        "W_W_WWWWWWW_W_W_W_W",
        "W_W_C___C_W_D_W_W_W",
        "W_W_WWWWW_WWWWW_W_W",
        "W_W___C___________W",
        "W_WWWWWWWWWWWWWWW_W",
        "W_C___C___C___C___W",
        "W_WWWWWWWWWWWWWWW_W",
        "W_________________W",
        "WWWWWWWWWWWWWWWWWWW",
    ]),
    parse_map([
        "WWWWWWWWWWWWWWWWWWW",
        "W_W_C_W___W_C_W___W",
        "W_W_WWWWW_WWWWW_W_W",
        "W___C_______C___W_W",
        "WWWWW_WWWWW_WWWWW_W",
        "W_____W_C_W_______W",
        "W_WWW_W___W_WWWWW_W",
        "W_W_K_WWWWW___C_W_W",
        "W_W_WWWWWWWWWWWW_W_W",
        "W_C___C___C___C___W",
        "W_WWWWWWW_WWWWWWW_W",
        "W___W___D___W___W_W",
        "W_W_W_WWWWW_W_W_W_W",
        "W___C_______C___C_W",
        "WWWWWWWWWWWWWWWWWWW",
    ]),
]

ENEMY_COUNTS = [3, 5, 7]
PLAYER_START = [(1, 1), (1, 1), (1, 1)]

# ── helper ────────────────────────────────────────────────────────────────────
def draw_block(surf, color, rect, highlight=None, shadow=None):
    pygame.draw.rect(surf, color, rect)
    if highlight:
        pygame.draw.line(surf, highlight, rect.topleft, rect.topright, 2)
        pygame.draw.line(surf, highlight, rect.topleft, rect.bottomleft, 2)
    if shadow:
        pygame.draw.line(surf, shadow, rect.bottomleft, rect.bottomright, 2)
        pygame.draw.line(surf, shadow, rect.topright, rect.bottomright, 2)

def draw_princess(surf, x, y, facing, anim_frame, blocking=False):
    cx, cy = x + TILE // 2, y + TILE // 2
    blink = (anim_frame // 30) % 5 == 0
    walk_swing = math.sin(anim_frame * 0.2) * 4
    off = int(walk_swing)

    # === GOWN (softer + rounder) ===
    pygame.draw.ellipse(surf, (255, 170, 220), (cx - 18, cy - 4, 36, 24))
    pygame.draw.ellipse(surf, (255, 200, 235), (cx - 12, cy - 4, 24, 24))



    # === BODY (rounder for cute look) ===
    pygame.draw.ellipse(surf, (255, 140, 195), (cx - 8, cy - 16, 16, 16))

    # === ARMS ===
    pygame.draw.line(surf, C_SKIN, (cx - 6, cy - 10), (cx - 13, cy - 2 + off), 4)
    pygame.draw.line(surf, C_SKIN, (cx + 6, cy - 10), (cx + 13, cy - 2 - off), 4)
    pygame.draw.circle(surf, C_SKIN, (cx - 13, cy - 2 + off), 3)
    pygame.draw.circle(surf, C_SKIN, (cx + 13, cy - 2 - off), 3)

    # === NECK ===
    pygame.draw.rect(surf, C_SKIN, (cx - 3, cy - 22, 6, 6))

    # === HEAD (bigger = cuter) ===
    pygame.draw.ellipse(surf, C_SKIN, (cx - 13, cy - 40, 26, 24))
    pygame.draw.ellipse(surf, C_SKIN_DARK, (cx - 13, cy - 40, 26, 24), 2)

    # === HAIR (short + glossy) ===
    pygame.draw.ellipse(surf, (220, 80, 140), (cx - 14, cy - 45, 28, 18))
    pygame.draw.rect(surf, (220, 80, 140), (cx - 14, cy - 38, 6, 10))
    pygame.draw.rect(surf, (220, 80, 140), (cx + 8, cy - 38, 6, 10))

    # bangs
    pygame.draw.ellipse(surf, (220, 80, 140), (cx - 10, cy - 40, 20, 10))

    # glossy highlight ✨
    pygame.draw.ellipse(surf, (255, 170, 210), (cx - 6, cy - 42, 8, 4))

    # outline
    pygame.draw.ellipse(surf, (170, 40, 100), (cx - 14, cy - 45, 28, 18), 2)

    # === CROWN (slightly bigger = cuter) ===
    crown_y = cy - 48
    pygame.draw.rect(surf, (255, 200, 20), (cx - 10, crown_y, 20, 6))
    for spx in [cx - 8, cx - 3, cx + 2, cx + 7]:
        pygame.draw.polygon(surf, C_CROWN, [
            (spx, crown_y),
            (spx + 3, crown_y),
            (spx + 1, crown_y - 7),
        ])
    pygame.draw.circle(surf, (255, 80, 80), (cx, crown_y + 2), 2)

    # === FACE ===
    # eyebrows
    pygame.draw.line(surf, (100, 60, 30), (cx - 6, cy - 32), (cx - 2, cy - 33), 2)
    pygame.draw.line(surf, (100, 60, 30), (cx + 2, cy - 33), (cx + 6, cy - 32), 2)

    if not blink:
        # BIG CHIBI EYES 👀
        pygame.draw.ellipse(surf, C_WHITE, (cx - 8, cy - 31, 8, 7))
        pygame.draw.ellipse(surf, C_WHITE, (cx + 0, cy - 31, 8, 7))

        pygame.draw.circle(surf, (120, 70, 30), (cx - 4, cy - 28), 3)
        pygame.draw.circle(surf, (120, 70, 30), (cx + 4, cy - 28), 3)

        pygame.draw.circle(surf, C_BLACK, (cx - 4, cy - 28), 2)
        pygame.draw.circle(surf, C_BLACK, (cx + 4, cy - 28), 2)

        # sparkles ✨
        pygame.draw.circle(surf, C_WHITE, (cx - 3, cy - 29), 2)
        pygame.draw.circle(surf, C_WHITE, (cx + 5, cy - 29), 2)

    else:
        pygame.draw.arc(surf, (60, 30, 10), (cx - 8, cy - 30, 8, 5), 0, math.pi, 2)
        pygame.draw.arc(surf, (60, 30, 10), (cx + 0, cy - 30, 8, 5), 0, math.pi, 2)

    # blush 😊
    chk = pygame.Surface((10, 6), pygame.SRCALPHA)
    pygame.draw.ellipse(chk, (255, 120, 140, 140), (0, 0, 10, 6))
    surf.blit(chk, (cx - 11, cy - 26))
    surf.blit(chk, (cx + 1, cy - 26))

    # tiny cute smile
    pygame.draw.arc(surf, (180, 90, 90),
                    (cx - 3, cy - 23, 6, 4), math.pi, 2 * math.pi, 2)

    # nose
    pygame.draw.circle(surf, C_SKIN_DARK, (cx, cy - 26), 1)

    # ears
    pygame.draw.circle(surf, C_SKIN, (cx - 13, cy - 28), 3)
    pygame.draw.circle(surf, C_SKIN, (cx + 13, cy - 28), 3)

    # === BLOCK SHIELD ===
    if blocking:
        s = pygame.Surface((TILE + 16, TILE + 16), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (150, 220, 255, 90), s.get_rect())
        surf.blit(s, (x - 8, y - 8))
        pygame.draw.ellipse(surf, (100, 200, 255), (x - 4, y - 4, TILE + 8, TILE + 8), 3)
        for ang in range(0, 360, 60):
            rad = math.radians(ang + anim_frame * 3)
            sx = int(cx + math.cos(rad) * 24)
            sy = int(cy + math.sin(rad) * 24)
            pygame.draw.circle(surf, (180, 240, 255), (sx, sy), 2)

# ── Candy Zombie sprite ────────────────────────────────────────────────────────
def draw_zombie(surf, x, y, anim_frame, ztype):
    cx, cy = x + TILE//2, y + TILE//2
    bob = int(math.sin(anim_frame * 0.15) * 2)
    cy += bob

    palettes = [
        ((160, 210, 120), (80, 150, 60),  C_EYE),
        ((210, 130, 200), (140, 60, 130), (255, 80, 80)),
        ((150, 150, 200), (80, 80, 160),  (255, 200, 50)),
        ((210, 180, 100), (140, 110, 40), (0, 220, 200)),
    ]
    body_c, dark_c, eye_c = palettes[ztype % 4]

    body_pts = [
        (cx, cy - 15),
        (cx + 11, cy - 8),
        (cx + 13, cy + 8),
        (cx + 6, cy + 16),
        (cx - 6, cy + 16),
        (cx - 13, cy + 8),
        (cx - 11, cy - 8),
    ]
    pygame.draw.polygon(surf, body_c, body_pts)
    pygame.draw.polygon(surf, dark_c, body_pts, 2)

    pygame.draw.circle(surf, body_c, (cx, cy - 18), 10)
    pygame.draw.circle(surf, dark_c, (cx, cy - 18), 10, 2)

    candy_cols = [C_CANDY_R, C_CANDY_B, C_CANDY_G, C_YELLOW]
    for i, (ox, oy) in enumerate([(-5, -22), (4, -24), (2, -14)]):
        cc = candy_cols[(ztype + i) % 4]
        pygame.draw.circle(surf, cc, (cx + ox, cy + oy), 3)
        pygame.draw.circle(surf, C_WHITE, (cx + ox - 1, cy + oy - 1), 1)

    for ex in [cx - 4, cx + 4]:
        pygame.draw.circle(surf, eye_c, (ex, cy - 19), 4)
        pygame.draw.circle(surf, C_BLACK, (ex, cy - 19), 2)
        s = pygame.Surface((14, 14), pygame.SRCALPHA)
        glow_color = (*eye_c, 80)
        pygame.draw.circle(s, glow_color, (7, 7), 7)
        surf.blit(s, (ex - 7, cy - 26))

    drool_len = int(abs(math.sin(anim_frame * 0.1)) * 5) + 2
    pygame.draw.line(surf, (body_c[0]//2, body_c[1], body_c[2]//2),
                     (cx + 3, cy - 12), (cx + 3, cy - 12 + drool_len), 2)

    reach = int(math.sin(anim_frame * 0.12) * 5)
    pygame.draw.line(surf, body_c, (cx - 11, cy - 4), (cx - 16 - reach, cy + 4), 3)
    pygame.draw.line(surf, body_c, (cx + 11, cy - 4), (cx + 16 + reach, cy + 4), 3)
    for sign, bx in [(-1, cx - 16 - reach), (1, cx + 16 + reach)]:
        for dy in [-3, 0, 3]:
            pygame.draw.line(surf, dark_c, (bx, cy + 4), (bx + sign * 4, cy + 4 + dy), 1)

    leg_swing = int(math.sin(anim_frame * 0.12) * 4)
    pygame.draw.line(surf, dark_c, (cx - 5, cy + 14), (cx - 7 + leg_swing, cy + 22), 4)
    pygame.draw.line(surf, dark_c, (cx + 5, cy + 14), (cx + 7 - leg_swing, cy + 22), 4)


# ── Key sprite ────────────────────────────────────────────────────────────────
def draw_key(surf, x, y, anim_frame):
    cx, cy = x + TILE//2, y + TILE//2
    bob = int(math.sin(anim_frame * 0.08) * 3)
    s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    pygame.draw.circle(s, (255, 220, 0, 60), (TILE//2, TILE//2), 14)
    surf.blit(s, (x, y))
    pygame.draw.line(surf, C_KEY, (cx - 8, cy + bob), (cx + 8, cy + bob), 4)
    pygame.draw.circle(surf, C_KEY, (cx + 8, cy + bob), 6, 3)
    for tx in [cx - 4, cx - 1]:
        pygame.draw.line(surf, C_KEY, (tx, cy + bob), (tx, cy + 4 + bob), 3)

# ── Door sprite ───────────────────────────────────────────────────────────────
def draw_door(surf, x, y, unlocked):
    col  = C_DOOR_OP if unlocked else C_DOOR_CL
    dark = (0, 140, 0) if unlocked else (180, 60, 110)
    pygame.draw.rect(surf, col, (x + 4, y + 2, TILE - 8, TILE - 2))
    pygame.draw.rect(surf, dark, (x + 4, y + 2, TILE - 8, TILE - 2), 2)
    for i in range(3):
        pygame.draw.line(surf, dark, (x + 8, y + 6 + i * 9), (x + TILE - 8, y + 6 + i * 9), 1)
    kc = C_CROWN if not unlocked else (200, 240, 200)
    pygame.draw.circle(surf, kc, (x + TILE - 11, y + TILE//2), 3)
    pygame.draw.arc(surf, dark, (x + 4, y - 6, TILE - 8, 16), 0, math.pi, 3)

# ── Candy collectible ─────────────────────────────────────────────────────────
def draw_candy(surf, x, y, anim_frame, ctype):
    cx, cy = x + TILE//2, y + TILE//2
    bob = int(math.sin(anim_frame * 0.1 + ctype) * 2)
    cy += bob
    colors = [C_CANDY_R, C_CANDY_B, C_CANDY_G]
    c = colors[ctype % 3]
    pygame.draw.circle(surf, c, (cx, cy - 3), 6)
    pygame.draw.circle(surf, C_WHITE, (cx - 2, cy - 5), 2)
    pygame.draw.line(surf, (180, 130, 80), (cx, cy + 3), (cx, cy + 9), 2)

# ── Floating text particles ───────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, text, color):
        self.x, self.y = x, y
        self.text  = text
        self.color = color
        self.life  = 60
        self.font  = pygame.font.SysFont("Arial", 14, bold=True)

    def update(self):
        self.y  -= 1
        self.life -= 1

    def draw(self, surf):
        alpha = max(0, min(255, self.life * 4))
        s = self.font.render(self.text, True, self.color)
        s.set_alpha(alpha)
        surf.blit(s, (self.x, self.y))

# ── Title screen sparkles ─────────────────────────────────────────────────────
class TitleSparkle:
    def __init__(self):
        self.reset()

    def reset(self):
        self.x = random.randint(0, W)
        self.y = random.randint(0, H)
        self.size = random.uniform(2, 6)
        self.alpha = 0
        self.life = random.randint(30, 90)
        self.max_life = self.life
        self.color = random.choice([
            (255, 220, 80), (255, 150, 200), (180, 240, 255),
            (255, 255, 255), (255, 100, 180), (200, 150, 255)
        ])
        self.shape = random.choice(['star', 'circle'])

    def update(self):
        self.life -= 1
        progress = self.life / self.max_life
        if progress > 0.5:
            self.alpha = int(255 * (1 - progress) * 2)
        else:
            self.alpha = int(255 * progress * 2)
        if self.life <= 0:
            self.reset()

    def draw(self, surf):
        s = pygame.Surface((20, 20), pygame.SRCALPHA)
        c = (*self.color, self.alpha)
        if self.shape == 'circle':
            pygame.draw.circle(s, c, (10, 10), int(self.size))
        else:
            sz = int(self.size)
            for angle in [0, 90, 180, 270]:
                rad = math.radians(angle)
                ex = int(10 + math.cos(rad) * sz * 2)
                ey = int(10 + math.sin(rad) * sz * 2)
                pygame.draw.line(s, c, (10, 10), (ex, ey), max(1, sz // 2))
        surf.blit(s, (self.x - 10, self.y - 10))

# ── Game state ────────────────────────────────────────────────────────────────
class Game:
    def __init__(self):
        self.screen  = pygame.display.set_mode((W, H))
        pygame.display.set_caption("🍭 Candy Land Escape")
        self.clock   = pygame.time.Clock()
        self.font_xl = pygame.font.SysFont("Georgia", 46, bold=True)
        self.font_lg = pygame.font.SysFont("Arial", 28, bold=True)
        self.font_md = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_sm = pygame.font.SysFont("Arial", 13)
        self.font_xs = pygame.font.SysFont("Arial", 12)

        self.sparkles = [TitleSparkle() for _ in range(50)]
        self.title_anim = 0

        self.reset()

    def reset(self):
        self.level     = 0
        self.score     = 0
        self.lives     = 3
        self.state     = "playing"
        self.particles = []
        self.load_level()

    def load_level(self):
        self.grid      = [row[:] for row in LEVELS[self.level]]
        self.anim      = 0
        self.has_key   = False
        self.door_open = False
        self.move_timer = 0
        self.blocking  = False
        self.block_cd  = 0
        self.invuln    = 0

        self.door_pos = None
        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] == DOOR:
                    self.door_pos = (c, r)

        px, py = PLAYER_START[self.level]
        self.player = [px, py]
        self.facing = (1, 0)

        count = ENEMY_COUNTS[self.level]
        self.enemies = []
        attempts = 0
        while len(self.enemies) < count and attempts < 1000:
            attempts += 1
            ec = random.randint(1, COLS - 2)
            er = random.randint(1, ROWS - 2)
            if self.grid[er][ec] == FLOOR and (ec, er) != tuple(self.player):
                dist = abs(ec - px) + abs(er - py)
                if dist > 6:
                    self.enemies.append({
                        'pos': [ec, er],
                        'dir': random.choice([(1,0),(-1,0),(0,1),(0,-1)]),
                        'move_t': 0,
                        'type': random.randint(0, 3),
                        'stunned': 0,
                    })

        self.candies = {}
        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] == CANDY:
                    self.candies[(c, r)] = random.randint(0, 2)
                    self.grid[r][c] = FLOOR

    def draw_grid(self):
        for r in range(ROWS):
            for c in range(COLS):
                rx, ry = c * TILE, r * TILE
                t = self.grid[r][c]
                if t == WALL:
                    draw_block(self.screen, C_WALL,
                               pygame.Rect(rx, ry, TILE, TILE),
                               C_WALL_TOP, (120, 20, 70))
                    pygame.draw.line(self.screen, (200, 50, 110),
                                     (rx, ry), (rx + TILE, ry + TILE), 1)
                else:
                    col = C_FLOOR if (r + c) % 2 == 0 else C_FLOOR2
                    pygame.draw.rect(self.screen, col, (rx, ry, TILE, TILE))

                if t == KEY:
                    draw_key(self.screen, rx, ry, self.anim)
                elif t == DOOR:
                    draw_door(self.screen, rx, ry, self.door_open)

        for (cc, cr), ct in self.candies.items():
            draw_candy(self.screen, cc * TILE, cr * TILE, self.anim, ct)

    def draw_hud(self):
        hud_y = ROWS * TILE
        pygame.draw.rect(self.screen, C_HUD, (0, hud_y, W, 60))
        pygame.draw.line(self.screen, C_PINK_DK, (0, hud_y), (W, hud_y), 3)

        self.screen.blit(self.font_md.render("♥ " * self.lives, True, (255, 80, 120)), (10, hud_y + 8))
        kc = C_CROWN if self.has_key else (100, 60, 80)
        self.screen.blit(self.font_md.render("🗝 KEY", True, kc), (10, hud_y + 30))
        lv_txt = self.font_lg.render(f"LEVEL {self.level + 1}", True, C_PINK_LT)
        self.screen.blit(lv_txt, (W//2 - lv_txt.get_width()//2, hud_y + 10))
        sc_txt = self.font_md.render(f"SCORE: {self.score}", True, C_YELLOW)
        self.screen.blit(sc_txt, (W - sc_txt.get_width() - 10, hud_y + 8))
        if self.block_cd > 0:
            pct = self.block_cd / 90
            pygame.draw.rect(self.screen, (60, 40, 80), (W - 110, hud_y + 32, 100, 14))
            pygame.draw.rect(self.screen, (100, 180, 255),
                             (W - 110, hud_y + 32, int(100 * (1 - pct)), 14))
            self.screen.blit(self.font_sm.render("BLOCK CD", True, C_WHITE), (W - 110, hud_y + 32))
        else:
            self.screen.blit(self.font_sm.render("[SPACE] BLOCK", True, (180, 255, 220)),
                             (W - 115, hud_y + 34))

    def handle_input(self, keys):
        self.move_timer += 1
        speed = 8
        if self.move_timer >= speed:
            dx, dy = 0, 0
            if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx = -1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx =  1
            if keys[pygame.K_UP]    or keys[pygame.K_w]: dy = -1
            if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy =  1
            if dx or dy:
                nx = self.player[0] + dx
                ny = self.player[1] + dy
                self.facing = (dx if dx else self.facing[0],
                               dy if dy else self.facing[1])
                if 0 <= nx < COLS and 0 <= ny < ROWS:
                    t = self.grid[ny][nx]
                    if t != WALL and not (t == DOOR and not self.door_open):
                        self.player = [nx, ny]
                        self.move_timer = 0
                        if t == KEY:
                            self.has_key   = True
                            self.door_open = True
                            self.grid[ny][nx] = FLOOR
                            self.score += 50
                            self.particles.append(
                                Particle(nx*TILE, ny*TILE, "+50 KEY!", C_CROWN))
                        if (nx, ny) in self.candies:
                            del self.candies[(nx, ny)]
                            self.score += 10
                            self.particles.append(
                                Particle(nx*TILE, ny*TILE, "+10", C_CANDY_R))
                        if t == DOOR and self.door_open:
                            self.score += 100
                            self.next_level()

        self.block_cd = max(0, self.block_cd - 1)
        if keys[pygame.K_SPACE] and self.block_cd == 0:
            self.blocking  = True
            self.block_cd  = 90
        else:
            self.blocking = False

    def update_enemies(self):
        for e in self.enemies:
            if e['stunned'] > 0:
                e['stunned'] -= 1
                continue
            e['move_t'] += 1
            speed = 20
            if e['move_t'] < speed:
                continue
            e['move_t'] = 0

            px, py = self.player
            ex, ey = e['pos']
            if random.random() < 0.6:
                options = []
                for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                    nx, ny = ex+dx, ey+dy
                    if (0 <= nx < COLS and 0 <= ny < ROWS
                            and self.grid[ny][nx] != WALL):
                        dist = abs(nx-px) + abs(ny-py)
                        options.append((dist, dx, dy))
                if options:
                    options.sort()
                    _, dx, dy = options[0]
                    e['dir'] = (dx, dy)
            else:
                dirs = [(1,0),(-1,0),(0,1),(0,-1)]
                random.shuffle(dirs)
                for dx, dy in dirs:
                    nx, ny = ex+dx, ey+dy
                    if (0 <= nx < COLS and 0 <= ny < ROWS
                            and self.grid[ny][nx] != WALL):
                        e['dir'] = (dx, dy)
                        break

            nx = ex + e['dir'][0]
            ny = ey + e['dir'][1]
            if (0 <= nx < COLS and 0 <= ny < ROWS
                    and self.grid[ny][nx] != WALL):
                e['pos'] = [nx, ny]

    def check_collision(self):
        if self.invuln > 0:
            self.invuln -= 1
            return
        px, py = self.player
        for e in self.enemies:
            ex, ey = e['pos']
            if ex == px and ey == py:
                if self.blocking:
                    e['stunned'] = 60
                    bx = ex - e['dir'][0]
                    by = ey - e['dir'][1]
                    if (0 <= bx < COLS and 0 <= by < ROWS
                            and self.grid[by][bx] != WALL):
                        e['pos'] = [bx, by]
                    self.score += 20
                    self.particles.append(Particle(px*TILE, py*TILE, "+20 BLOCKED!", C_BLOCK))
                else:
                    self.lives -= 1
                    self.invuln = 90
                    if self.lives <= 0:
                        self.state = "dead"
                    else:
                        self.player = list(PLAYER_START[self.level])
                        self.particles.append(Particle(px*TILE, py*TILE, "OUCH!", C_CANDY_R))

    def next_level(self):
        self.level += 1
        if self.level >= len(LEVELS):
            self.state = "win"
        else:
            self.load_level()

    def draw_overlay(self, title, subtitle, color):
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((0, 0, 0, 160))
        self.screen.blit(s, (0, 0))
        t1 = self.font_lg.render(title, True, color)
        t2 = self.font_md.render(subtitle, True, C_WHITE)
        t3 = self.font_sm.render("Press R to restart | Q to quit", True, (200, 200, 200))
        self.screen.blit(t1, (W//2 - t1.get_width()//2, H//2 - 60))
        self.screen.blit(t2, (W//2 - t2.get_width()//2, H//2))
        self.screen.blit(t3, (W//2 - t3.get_width()//2, H//2 + 40))

    # ── TITLE SCREEN ──────────────────────────────────────────────────────────
    def draw_title(self):
        self.title_anim += 1
        t = self.title_anim

        # Background gradient
        for i in range(H):
            ratio = i / H
            r = int(255 - ratio * 30)
            g = int(150 + ratio * 20)
            b = int(200 + ratio * 30)
            pygame.draw.line(self.screen, (r, g, b), (0, i), (W, i))

        # Candy stripe pattern
        stripe_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        for i in range(-W, W + H, 50):
            pygame.draw.line(stripe_surf, (255, 180, 220, 60),
                             (i, 0), (i + H, H), 22)
        self.screen.blit(stripe_surf, (0, 0))

        # Floating candy decorations
        candy_emojis_data = [
            (80,  60,  0.08, 0),
            (680, 80,  0.06, 1),
            (140, 450, 0.09, 2),
            (620, 420, 0.07, 0),
            (50,  300, 0.05, 1),
            (710, 300, 0.08, 2),
        ]
        for cx_, cy_, speed, ctype in candy_emojis_data:
            bob = math.sin(t * speed) * 8
            colors = [C_CANDY_R, C_CANDY_B, C_CANDY_G]
            c = colors[ctype % 3]
            pygame.draw.circle(self.screen, c, (int(cx_), int(cy_ + bob)), 12)
            pygame.draw.circle(self.screen, C_WHITE, (int(cx_) - 4, int(cy_ + bob) - 4), 4)
            pygame.draw.line(self.screen, (160, 110, 60),
                             (int(cx_), int(cy_ + bob) + 12),
                             (int(cx_), int(cy_ + bob) + 28), 3)

        # Sparkles
        for sp in self.sparkles:
            sp.update()
            sp.draw(self.screen)

        # Decorative hearts
        heart_positions = [(30, 30), (W-50, 30), (30, H-50), (W-50, H-50),
                           (W//2 - 150, 80), (W//2 + 150, 80)]
        for hx, hy in heart_positions:
            bob = math.sin(t * 0.05 + hx) * 4
            hy_b = hy + int(bob)
            heart_col = (255, 80, 130)
            pygame.draw.circle(self.screen, heart_col, (hx - 4, hy_b), 7)
            pygame.draw.circle(self.screen, heart_col, (hx + 4, hy_b), 7)
            pygame.draw.polygon(self.screen, heart_col, [
                (hx - 10, hy_b + 4), (hx + 10, hy_b + 4), (hx, hy_b + 16)
            ])

        # Star decorations
        star_positions = [(W//2 - 220, 160), (W//2 + 220, 160),
                          (W//2 - 280, 300), (W//2 + 280, 300)]
        for sx, sy in star_positions:
            pulse = 0.8 + math.sin(t * 0.07 + sx) * 0.2
            star_size = int(10 * pulse)
            star_col = (255, 230, 50)
            for angle in range(0, 360, 72):
                rad = math.radians(angle)
                ex_ = int(sx + math.cos(rad) * star_size)
                ey_ = int(sy + math.sin(rad) * star_size)
                pygame.draw.line(self.screen, star_col, (sx, sy), (ex_, ey_), 2)
            pygame.draw.circle(self.screen, star_col, (sx, sy), 4)

        # Main title box
        title_box_w, title_box_h = 560, 80
        title_box_x = W // 2 - title_box_w // 2
        title_box_y = 105

        for glow in range(4, 0, -1):
            glow_s = pygame.Surface((title_box_w + glow*8, title_box_h + glow*8), pygame.SRCALPHA)
            pygame.draw.rect(glow_s, (255, 150, 200, 30),
                             glow_s.get_rect(), border_radius=20)
            self.screen.blit(glow_s, (title_box_x - glow*4, title_box_y - glow*4))

        title_bg = pygame.Surface((title_box_w, title_box_h), pygame.SRCALPHA)
        pygame.draw.rect(title_bg, (255, 80, 150, 200),
                         title_bg.get_rect(), border_radius=18)
        self.screen.blit(title_bg, (title_box_x, title_box_y))
        pygame.draw.rect(self.screen, (255, 180, 220),
                         (title_box_x, title_box_y, title_box_w, title_box_h),
                         3, border_radius=18)

        title_text = "CANDY LAND ESCAPE"
        font_title = pygame.font.SysFont("Georgia", 38, bold=True)
        shadow = font_title.render(title_text, True, (120, 20, 70))
        self.screen.blit(shadow, (W//2 - shadow.get_width()//2 + 3, title_box_y + 22))
        main_t = font_title.render(title_text, True, C_WHITE)
        self.screen.blit(main_t, (W//2 - main_t.get_width()//2, title_box_y + 20))

        emoji_font = pygame.font.SysFont("Segoe UI Emoji", 32)
        lollipop = emoji_font.render("🍭", True, C_WHITE)
        self.screen.blit(lollipop, (title_box_x + 8, title_box_y + 18))
        self.screen.blit(lollipop, (title_box_x + title_box_w - 48, title_box_y + 18))

        # Princess preview on title screen
        preview_x = W // 2 - 20
        preview_y = 205
        draw_princess(self.screen, preview_x, preview_y, (1, 0), t, False)

        # Speech bubble
        bubble_x, bubble_y = preview_x + 45, preview_y - 20
        bubble_w, bubble_h = 160, 36
        bubble_surf = pygame.Surface((bubble_w, bubble_h), pygame.SRCALPHA)
        pygame.draw.rect(bubble_surf, (255, 255, 255, 230),
                         bubble_surf.get_rect(), border_radius=12)
        pygame.draw.rect(bubble_surf, (255, 150, 200, 200),
                         bubble_surf.get_rect(), 2, border_radius=12)
        self.screen.blit(bubble_surf, (bubble_x, bubble_y))
        pygame.draw.polygon(self.screen, (255, 255, 255),
                            [(bubble_x, bubble_y + 18),
                             (bubble_x - 10, bubble_y + 22),
                             (bubble_x, bubble_y + 26)])
        bubble_txt = self.font_xs.render("Let's escape! 🍬", True, (140, 40, 100))
        self.screen.blit(bubble_txt, (bubble_x + 8, bubble_y + 10))

        # Instruction cards
        card_y = 310
        cards = [
            ("🎮 MOVE", "Arrow Keys / WASD"),
            ("🛡️ BLOCK", "Spacebar"),
            ("🗝️ GOAL", "Key → Door → Next!"),
        ]
        card_w = 185
        total_w = card_w * len(cards) + 20 * (len(cards) - 1)
        card_start_x = W // 2 - total_w // 2

        for i, (title_c, desc) in enumerate(cards):
            cx_ = card_start_x + i * (card_w + 20)
            card_surf = pygame.Surface((card_w, 70), pygame.SRCALPHA)
            pygame.draw.rect(card_surf, (255, 255, 255, 180),
                             card_surf.get_rect(), border_radius=12)
            pygame.draw.rect(card_surf, (255, 130, 190, 200),
                             card_surf.get_rect(), 2, border_radius=12)
            self.screen.blit(card_surf, (cx_, card_y))

            t1s = self.font_md.render(title_c, True, (140, 30, 100))
            t2s = self.font_sm.render(desc, True, (80, 30, 60))
            self.screen.blit(t1s, (cx_ + card_w//2 - t1s.get_width()//2, card_y + 8))
            self.screen.blit(t2s, (cx_ + card_w//2 - t2s.get_width()//2, card_y + 38))

        # Score cards
        score_cards = [
            ("🍬 Candy", "+10 pts"),
            ("🗝️ Key", "+50 pts"),
            ("🚪 Level", "+100 pts"),
            ("🛡️ Block", "+20 pts"),
        ]
        score_y = 405
        sc_w = 130
        sc_total = sc_w * len(score_cards) + 12 * (len(score_cards) - 1)
        sc_start = W // 2 - sc_total // 2

        for i, (icon_t, pts_t) in enumerate(score_cards):
            scx = sc_start + i * (sc_w + 12)
            sc_surf = pygame.Surface((sc_w, 48), pygame.SRCALPHA)
            pygame.draw.rect(sc_surf, (255, 220, 240, 160),
                             sc_surf.get_rect(), border_radius=10)
            self.screen.blit(sc_surf, (scx, score_y))
            it = self.font_sm.render(icon_t, True, (180, 40, 120))
            pt = self.font_sm.render(pts_t, True, (120, 20, 80))
            self.screen.blit(it, (scx + sc_w//2 - it.get_width()//2, score_y + 5))
            self.screen.blit(pt, (scx + sc_w//2 - pt.get_width()//2, score_y + 26))

        # Pulsing ENTER button
        pulse = 0.85 + math.sin(t * 0.08) * 0.15
        btn_w, btn_h = int(300 * pulse), int(54 * pulse)
        btn_x = W // 2 - btn_w // 2
        btn_y = 480

        shadow_surf = pygame.Surface((btn_w + 6, btn_h + 6), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surf, (120, 20, 80, 120),
                         shadow_surf.get_rect(), border_radius=16)
        self.screen.blit(shadow_surf, (btn_x - 3, btn_y + 3))

        btn_surf = pygame.Surface((btn_w, btn_h), pygame.SRCALPHA)
        pygame.draw.rect(btn_surf, (220, 60, 130, 240),
                         btn_surf.get_rect(), border_radius=16)
        pygame.draw.rect(btn_surf, (255, 150, 200, 120),
                         (0, 0, btn_w, btn_h // 2), border_radius=14)
        pygame.draw.rect(btn_surf, (255, 200, 230, 200),
                         btn_surf.get_rect(), 2, border_radius=16)
        self.screen.blit(btn_surf, (btn_x, btn_y))

        btn_font = pygame.font.SysFont("Georgia", int(22 * pulse), bold=True)
        btn_txt = btn_font.render("✨  Press ENTER to Play!  ✨", True, C_WHITE)
        self.screen.blit(btn_txt, (W//2 - btn_txt.get_width()//2,
                                   btn_y + btn_h//2 - btn_txt.get_height()//2))

        # Bottom tagline
        tag = self.font_sm.render("🌸  Help Princess escape the Candy Zombie dungeon!  🌸",
                                   True, (180, 60, 120))
        self.screen.blit(tag, (W//2 - tag.get_width()//2, 548))

    # ── main loop ─────────────────────────────────────────────────────────────
    def run(self):
        self.state = "title"
        while True:
            self.anim += 1
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_q:
                        pygame.quit(); sys.exit()
                    if event.key == pygame.K_r:
                        self.reset()
                    if event.key == pygame.K_RETURN and self.state == "title":
                        self.reset()
                        self.state = "playing"

            if self.state == "title":
                self.draw_title()
            elif self.state == "playing":
                keys = pygame.key.get_pressed()
                self.handle_input(keys)
                self.update_enemies()
                self.check_collision()

                self.screen.fill(C_BG)
                self.draw_grid()

                if self.invuln == 0 or (self.invuln // 6) % 2 == 0:
                    px, py = self.player
                    draw_princess(self.screen, px*TILE, py*TILE,
                                  self.facing, self.anim, self.blocking)

                for e in self.enemies:
                    ex, ey = e['pos']
                    draw_zombie(self.screen, ex*TILE, ey*TILE,
                                self.anim + e['type']*20, e['type'])
                    if e['stunned'] > 0:
                        s = self.font_sm.render("⭐", True, C_YELLOW)
                        self.screen.blit(s, (ex*TILE + 8, ey*TILE - 10))

                for p in self.particles[:]:
                    p.update()
                    p.draw(self.screen)
                    if p.life <= 0:
                        self.particles.remove(p)

                self.draw_hud()

            elif self.state == "dead":
                self.screen.fill((40, 10, 30))
                self.draw_overlay("💀 GAME OVER 💀",
                                  f"Final Score: {self.score}", (255, 80, 100))

            elif self.state == "win":
                self.screen.fill((20, 60, 30))
                self.draw_overlay("🏆 YOU ESCAPED! 🏆",
                                  f"Final Score: {self.score}", C_YELLOW)

            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()  