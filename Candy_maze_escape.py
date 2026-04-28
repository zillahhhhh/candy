import pygame
import sys
import math
import random

# ─────────────────────────────────────────────
#  INIT
# ─────────────────────────────────────────────
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 800, 560
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Candy Maze Escape")
clock = pygame.time.Clock()

# ─────────────────────────────────────────────
#  COLORS
# ─────────────────────────────────────────────
WHITE        = (255, 255, 255)
SOFT_WHITE   = (255, 245, 255)
PINK         = (255, 160, 200)
HOT_PINK     = (255,  80, 160)
LAVENDER     = (220, 170, 255)
PURPLE       = (180, 100, 230)
YELLOW       = (255, 240, 120)
GOLD         = (255, 210,  50)
CYAN         = (140, 230, 255)
DARK_PURPLE  = ( 60,  20,  80)
WALL_COLOR   = (210, 140, 190)
WALL_BORDER  = (155,  85, 140)
WALL_SHINE   = (240, 190, 225)

def load_music(path):
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"[Music] Could not load '{path}': {e}")

load_music("cz.mp3")

# ─────────────────────────────────────────────
#  MAZE GRID CONSTANTS
# ─────────────────────────────────────────────
CELL = 40
COLS = 19
ROWS = 13
MAZE_OFFSET_X = (WIDTH  - COLS * CELL) // 2
MAZE_OFFSET_Y = (HEIGHT - ROWS * CELL) // 2 + 16
SPRITE_SIZE = (36, 36)

# ─────────────────────────────────────────────
#  FONTS
# ─────────────────────────────────────────────
try:
    title_font  = pygame.font.SysFont("comicsansms", 62, bold=True)
    guide_font  = pygame.font.SysFont("comicsansms", 17)
    prompt_font = pygame.font.SysFont("comicsansms", 22, bold=True)
    small_font  = pygame.font.SysFont("comicsansms", 14)
    hud_font    = pygame.font.SysFont("comicsansms", 18, bold=True)
    big_font    = pygame.font.SysFont("comicsansms", 36, bold=True)
    sel_font    = pygame.font.SysFont("comicsansms", 28, bold=True)
    sel_sub     = pygame.font.SysFont("comicsansms", 16)
except Exception:
    title_font  = pygame.font.SysFont(None, 62, bold=True)
    guide_font  = pygame.font.SysFont(None, 18)
    prompt_font = pygame.font.SysFont(None, 22, bold=True)
    small_font  = pygame.font.SysFont(None, 14)
    hud_font    = pygame.font.SysFont(None, 18, bold=True)
    big_font    = pygame.font.SysFont(None, 36, bold=True)
    sel_font    = pygame.font.SysFont(None, 28, bold=True)
    sel_sub     = pygame.font.SysFont(None, 16)

# ─────────────────────────────────────────────
#  SPRITE LOADER
# ─────────────────────────────────────────────
def load_sprite(path, size=None):
    try:
        surf = pygame.image.load(path).convert_alpha()
        if size:
            surf = pygame.transform.scale(surf, size)
        return surf
    except Exception as e:
        print(f"[WARN] Could not load sprite {path}: {e}")
        return None

# ── Mallow sprites (original)
_standing_sprite = load_sprite("Standing-Mallow.png", SPRITE_SIZE)
_right_sprite    = load_sprite("right-side-Mallow.png", SPRITE_SIZE)
_left_sprite     = pygame.transform.flip(_right_sprite, True, False) if _right_sprite else None
_handup_sprite   = load_sprite("hand-up.png", SPRITE_SIZE)
_standing_powered = _standing_sprite
_right_powered    = _right_sprite
_left_powered     = _left_sprite
_handup_powered   = _handup_sprite
_hud_sprite = load_sprite("Standing-Mallow.png", (28, 28))

# ─────────────────────────────────────────────
#  NEW CHARACTER: SPRITESHEET WALKER
#  Spritesheet: 64x64 per frame
#  Row 4 = walk down  (8 frames)
#  Row 5 = walk left  (8 frames)
#  Row 6 = walk right (8 frames)
#  Row 7 = walk up    (8 frames)
# ─────────────────────────────────────────────
SHEET_CELL  = 64
WALK_FRAMES = 8
# Direction row indices in spritesheet
WALK_DOWN  = 4
WALK_LEFT  = 5
WALK_RIGHT = 6
WALK_UP    = 7
# Idle rows (arms relaxed, standing still) — group 0, rows 0-3
IDLE_DOWN  = 0   # facing front
IDLE_LEFT  = 1   # facing left
IDLE_RIGHT = 2   # facing right
IDLE_UP    = 3   # facing back/up

_sheet_surface = None
_sheet_frames  = {}   # key: (row, col) -> Surface scaled to SPRITE_SIZE

def _load_sheet():
    global _sheet_surface
    try:
        _sheet_surface = pygame.image.load("character-spritesheet.png").convert_alpha()
        print("[Sheet] Loaded character-spritesheet.png")
    except Exception as e:
        print(f"[WARN] Could not load spritesheet: {e}")
        _sheet_surface = None

def _get_sheet_frame(row, col):
    """Return a SPRITE_SIZE surface for the given spritesheet cell."""
    key = (row, col)
    if key in _sheet_frames:
        return _sheet_frames[key]
    if _sheet_surface is None:
        return None
    x = col * SHEET_CELL
    y = row * SHEET_CELL
    w, h = _sheet_surface.get_size()
    if x + SHEET_CELL > w or y + SHEET_CELL > h:
        return None
    frame = _sheet_surface.subsurface(pygame.Rect(x, y, SHEET_CELL, SHEET_CELL))
    scaled = pygame.transform.scale(frame, SPRITE_SIZE)
    _sheet_frames[key] = scaled
    return scaled

_load_sheet()

# Pre-cache all walk frames
_walk_anim = {}  # direction str -> list of Surfaces
def _cache_walk_anims():
    walk_mapping = {
        "down":  WALK_DOWN,
        "left":  WALK_LEFT,
        "right": WALK_RIGHT,
        "up":    WALK_UP,
    }
    for dname, row in walk_mapping.items():
        frames = []
        for col in range(WALK_FRAMES):
            f = _get_sheet_frame(row, col)
            if f:
                frames.append(f)
        _walk_anim[dname] = frames if frames else None
    # Cache idle frames (rows 0-3, 7 frames each)
    idle_mapping = {
        "idle_down":  IDLE_DOWN,
        "idle_left":  IDLE_LEFT,
        "idle_right": IDLE_RIGHT,
        "idle_up":    IDLE_UP,
    }
    for dname, row in idle_mapping.items():
        frames = []
        for col in range(7):
            f = _get_sheet_frame(row, col)
            if f:
                frames.append(f)
        _walk_anim[dname] = frames if frames else None

_cache_walk_anims()

def _sheet_idle(facing="down"):
    """Return the idle standing frame for the given facing direction."""
    key = f"idle_{facing}"
    frames = _walk_anim.get(key)
    if frames:
        return frames[0]
    frames = _walk_anim.get(facing)
    return frames[0] if frames else None

# ─────────────────────────────────────────────
#  GLOBAL: selected character  ("mallow" | "sheet")
# ─────────────────────────────────────────────
selected_character = "mallow"

# ─────────────────────────────────────────────
#  BACKGROUND LOADER
# ─────────────────────────────────────────────
def load_background(path, size=(WIDTH, HEIGHT)):
    try:
        surf = pygame.image.load(path).convert()
        return pygame.transform.scale(surf, size)
    except Exception:
        pass
    try:
        from PIL import Image
        import io
        img = Image.open(path).convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        surf = pygame.image.load(buf).convert()
        return pygame.transform.scale(surf, size)
    except Exception as e:
        print(f"[WARN] Could not load {path}: {e}")
        return None

def make_pink_gradient(w, h):
    surf = pygame.Surface((w, h))
    for y in range(h):
        t = y / h
        r = 255
        g = int(200*(1-t) + 170*t)
        b = int(220*(1-t) + 230*t)
        pygame.draw.line(surf, (r, g, b), (0, y), (w, y))
    for _ in range(14):
        cx = random.randint(60, w-60)
        cy = random.randint(60, h-60)
        pygame.draw.circle(surf, (255, 235, 245), (cx, cy), random.randint(35, 80))
    return surf

_start_loaded = load_background("Pink_Starting.png")
start_bg = _start_loaded if _start_loaded else make_pink_gradient(WIDTH, HEIGHT)

_level_loaded = load_background("Level-1-bg.png")
level_bg = _level_loaded if _level_loaded else make_pink_gradient(WIDTH, HEIGHT)

# ─────────────────────────────────────────────
#  OVERLAY
# ─────────────────────────────────────────────
overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
overlay.fill((30, 0, 50, 145))

# ─────────────────────────────────────────────
#  SPARKLES
# ─────────────────────────────────────────────
class Sparkle:
    def __init__(self):
        self.reset()
    def reset(self):
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(0, HEIGHT)
        self.size = random.uniform(1.5, 4.0)
        self.life = random.randint(40, 120)
        self.max_life = self.life
        self.color = random.choice([WHITE, YELLOW, PINK, LAVENDER, CYAN])
        self.speed_y = random.uniform(-0.3, -1.0)
    def update(self):
        self.life -= 1
        self.y += self.speed_y
        if self.life <= 0:
            self.reset()
    def draw(self, surf):
        alpha = int(255*(self.life/self.max_life))
        s = max(1, int(self.size))
        tmp = pygame.Surface((s*2+2, s*2+2), pygame.SRCALPHA)
        pygame.draw.circle(tmp, (*self.color[:3], alpha), (s+1, s+1), s)
        surf.blit(tmp, (int(self.x)-s-1, int(self.y)-s-1))

sparkles = [Sparkle() for _ in range(80)]

# ─────────────────────────────────────────────
#  FLOATING CANDIES
# ─────────────────────────────────────────────
class FloatingCandy:
    def __init__(self):
        self.reset(True)
    def reset(self, anywhere=False):
        self.x = random.randint(30, WIDTH-30)
        self.y = random.randint(0, HEIGHT) if anywhere else HEIGHT+20
        self.size = random.randint(8, 16)
        self.speed = random.uniform(0.4, 1.1)
        self.angle = random.uniform(0, math.pi*2)
        self.wobble = random.uniform(0.01, 0.04)
        self.kind = random.choice(["dot","candy","star"])
        self.color = random.choice([PINK, HOT_PINK, LAVENDER, YELLOW, CYAN])
    def update(self):
        self.y -= self.speed
        self.angle += self.wobble
        self.x += math.sin(self.angle)*0.6
        if self.y < -30:
            self.reset()
    def draw(self, surf):
        ix, iy = int(self.x), int(self.y)
        if self.kind == "dot":
            pygame.draw.circle(surf, self.color, (ix, iy), self.size//2)
            pygame.draw.circle(surf, WHITE, (ix, iy), self.size//2, 1)
        elif self.kind == "candy":
            pygame.draw.line(surf, (200,200,200), (ix, iy+self.size), (ix, iy), 2)
            pygame.draw.circle(surf, self.color, (ix, iy), self.size//2+2)
            pygame.draw.circle(surf, WHITE, (ix-2, iy-2), 3)
        else:
            pts = []
            for i in range(10):
                a = math.pi/5*i - math.pi/2
                r = self.size//2 if i%2==0 else self.size//4
                pts.append((ix + r*math.cos(a), iy + r*math.sin(a)))
            pygame.draw.polygon(surf, self.color, pts)

candies_float = [FloatingCandy() for _ in range(22)]

# ─────────────────────────────────────────────
#  TEXT HELPERS
# ─────────────────────────────────────────────
def draw_text_shadow(surf, text, font, color, cx, cy, shadow_color=(0,0,0), offset=2):
    sh = font.render(text, True, shadow_color)
    tx = font.render(text, True, color)
    surf.blit(sh, sh.get_rect(center=(cx+offset, cy+offset)))
    surf.blit(tx, tx.get_rect(center=(cx, cy)))

def draw_text_outline(surf, text, font, color, cx, cy, outline=(0,0,0), thick=2):
    rendered = font.render(text, True, color)
    outline_r = font.render(text, True, outline)
    rect = rendered.get_rect(center=(cx, cy))
    for dx in range(-thick, thick+1):
        for dy in range(-thick, thick+1):
            if dx or dy:
                surf.blit(outline_r, (rect.x+dx, rect.y+dy))
    surf.blit(rendered, rect)

# ─────────────────────────────────────────────
#  START SCREEN GUIDE
# ─────────────────────────────────────────────
guide_items = [
    ("White Dot",  "= Sugar  -  Collect all to unlock the exit door",  WHITE,    SOFT_WHITE),
    ("Candy",      "= Power-Up  -  Lets you freeze a roaming enemy!",  HOT_PINK, LAVENDER),
    ("Enemy",      "= Roaming foe  -  Avoid or freeze with candy",     PURPLE,   LAVENDER),
    ("Exit Door",  "= Next Level  -  Opens when ALL sugar collected",   GOLD,     YELLOW),
]

def draw_icon(surf, kind, cx, cy, color):
    if kind == "White Dot":
        pygame.draw.circle(surf, color, (cx, cy), 8)
        pygame.draw.circle(surf, DARK_PURPLE, (cx, cy), 8, 2)
    elif kind == "Candy":
        pygame.draw.line(surf, (200,180,220), (cx, cy+10), (cx, cy+2), 2)
        pygame.draw.circle(surf, color, (cx, cy-4), 8)
        pygame.draw.circle(surf, WHITE, (cx-3, cy-6), 3)
        pygame.draw.circle(surf, DARK_PURPLE, (cx, cy-4), 8, 1)
    elif kind == "Enemy":
        pts = [(cx-8,cy+8),(cx-8,cy-2),(cx-4,cy-8),(cx,cy-10),
               (cx+4,cy-8),(cx+8,cy-2),(cx+8,cy+8),
               (cx+5,cy+5),(cx+2,cy+8),(cx-2,cy+8),(cx-5,cy+5)]
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.circle(surf, WHITE, (cx-3,cy-2), 3)
        pygame.draw.circle(surf, WHITE, (cx+3,cy-2), 3)
        pygame.draw.circle(surf, DARK_PURPLE, (cx-3,cy-2), 1)
        pygame.draw.circle(surf, DARK_PURPLE, (cx+3,cy-2), 1)
    elif kind == "Exit Door":
        pygame.draw.rect(surf, color, (cx-7, cy-10, 14, 20), border_radius=2)
        pygame.draw.rect(surf, DARK_PURPLE, (cx-7, cy-10, 14, 20), 2, border_radius=2)
        pygame.draw.circle(surf, DARK_PURPLE, (cx+3, cy), 2)

def draw_guide(surf, t):
    py = 240
    draw_text_shadow(surf, "~ HOW TO PLAY ~", guide_font, YELLOW, WIDTH//2, py, shadow_color=DARK_PURPLE, offset=2)
    for i, (label, desc, icolor, dcolor) in enumerate(guide_items):
        row_y = py + 38 + i*36
        cy    = row_y + guide_font.get_height()//2
        lbl_s  = guide_font.render(label, True, icolor)
        desc_s = guide_font.render(desc,  True, dcolor)
        gap    = 8
        icon_w = 22
        total_w = icon_w+4+lbl_s.get_width()+gap+desc_s.get_width()
        sx = WIDTH//2 - total_w//2
        draw_icon(surf, label, sx+icon_w//2, cy, icolor)
        tx = sx+icon_w+4
        surf.blit(guide_font.render(label, True, DARK_PURPLE), (tx+2, row_y+2))
        surf.blit(guide_font.render(desc,  True, DARK_PURPLE), (tx+lbl_s.get_width()+gap+2, row_y+2))
        surf.blit(lbl_s,  (tx, row_y))
        surf.blit(desc_s, (tx+lbl_s.get_width()+gap, row_y))

# ─────────────────────────────────────────────
#  MAZE
# ─────────────────────────────────────────────
RAW_MAZE = [
    "1111111111111111111",
    "1222222222222222221",
    "1211211121112112121",
    "1311211121112112131",
    "1211222222222211221",
    "1211211011012112E21",
    "1211222222222211221",
    "1211211121112112121",
    "1311211121112112131",
    "1222222222222222221",
    "1211211121112112121",
    "122S222222222222221",
    "1111111111111111111",
]

def build_maze():
    grid = []
    player_start = (3, 11)
    exit_pos     = (16, 5)
    for row_i, raw in enumerate(RAW_MAZE):
        row = (raw + " "*COLS)[:COLS]
        grid_row = []
        for col_i, ch in enumerate(row):
            if   ch == '1': grid_row.append(1)
            elif ch == '2': grid_row.append(2)
            elif ch == '3': grid_row.append(3)
            elif ch == 'S':
                player_start = (col_i, row_i)
                grid_row.append(0)
            elif ch == 'E':
                exit_pos = (col_i, row_i)
                grid_row.append(0)
            else:
                grid_row.append(0)
        grid.append(grid_row)
    return grid, player_start, exit_pos

# ─────────────────────────────────────────────
#  DRAW: SHEET CHARACTER (animated walk)
# ─────────────────────────────────────────────
def draw_sheet_character(surf, cx, cy, direction=(0,0), walk_t=0, blink=False, powered=False,
                         last_facing="down"):
    """Draw the spritesheet character with walking animation."""
    dx, dy = direction
    moving = (dx != 0 or dy != 0)

    # Determine facing direction
    if   dx > 0: facing = "right"
    elif dx < 0: facing = "left"
    elif dy < 0: facing = "up"
    elif dy > 0: facing = "down"
    else:        facing = last_facing  # keep last facing when idle

    # Pick animation and frame
    if moving:
        frames = _walk_anim.get(facing)
        if frames:
            # ~8fps walk cycle (walk_t increments each game tick at 60fps)
            frame_idx = (walk_t // 8) % len(frames)
            sprite = frames[frame_idx]
        else:
            sprite = _sheet_idle(facing)
    else:
        # Idle: direction-matched standing frame (rows 0-3)
        sprite = _sheet_idle(facing)

    if sprite is None:
        # Fallback: draw a small coloured square
        pygame.draw.rect(surf, LAVENDER, (cx-16, cy-16, 32, 32), border_radius=4)
        return

    if blink:
        tmp = sprite.copy()
        tmp.set_alpha(160)
        surf.blit(tmp, tmp.get_rect(center=(cx, cy)))
    else:
        surf.blit(sprite, sprite.get_rect(center=(cx, cy)))

    # Power crown
    if powered:
        s = SPRITE_SIZE[0]
        cw   = s * 55 // 100
        ctop = cy - s // 2 - 10
        pts_c = [
            (cx - cw//2, ctop + cw//3), (cx - cw//2, ctop),
            (cx - cw//4, ctop + cw//4), (cx,         ctop - cw//3),
            (cx + cw//4, ctop + cw//4), (cx + cw//2, ctop),
            (cx + cw//2, ctop + cw//3),
        ]
        pygame.draw.polygon(surf, GOLD, pts_c)
        pygame.draw.polygon(surf, DARK_PURPLE, pts_c, 2)
        for gx3 in [cx - cw//4, cx, cx + cw//4]:
            pygame.draw.circle(surf, HOT_PINK, (gx3, ctop + cw//5), max(2, s//16))

# ─────────────────────────────────────────────
#  DRAW: MARSHMALLOW (original)
# ─────────────────────────────────────────────
def draw_marshmallow(surf, cx, cy, size=36, blink=False, powered=False, walk_t=0, direction=(0,0)):
    dx, dy = direction
    moving = (dx != 0 or dy != 0)
    bob = 0
    has_sprites = _standing_sprite or _right_sprite

    if has_sprites:
        if dx > 0:
            body_base = _right_sprite  or _standing_sprite
            body_pwr  = _right_powered or _standing_powered
        elif dx < 0:
            body_base = _left_sprite   or _standing_sprite
            body_pwr  = _left_powered  or _standing_powered
        else:
            body_base = _standing_sprite
            body_pwr  = _standing_powered

        if body_base is None:
            body_base = _standing_sprite or _right_sprite
            body_pwr  = None

        draw_body = (body_pwr if (powered and body_pwr) else body_base)

        if draw_body:
            draw_center = (cx, cy)
            if blink:
                tmp = draw_body.copy()
                tmp.set_alpha(200)
                surf.blit(tmp, tmp.get_rect(center=draw_center))
            else:
                surf.blit(draw_body, draw_body.get_rect(center=draw_center))

            if dy != 0 and moving and _handup_sprite:
                flap_frame = (walk_t // 8) % 2
                hand_spr  = _handup_powered if (powered and _handup_powered) else _handup_sprite
                hand_copy = hand_spr.copy()
                hand_copy.set_alpha(255 if flap_frame == 0 else 80)
                surf.blit(hand_copy, hand_copy.get_rect(center=draw_center))

            if powered:
                cw   = size * 55 // 100
                ctop = cy - size // 2 - 10
                pts_c = [
                    (cx - cw//2, ctop + cw//3), (cx - cw//2, ctop),
                    (cx - cw//4, ctop + cw//4), (cx,         ctop - cw//3),
                    (cx + cw//4, ctop + cw//4), (cx + cw//2, ctop),
                    (cx + cw//2, ctop + cw//3),
                ]
                pygame.draw.polygon(surf, GOLD, pts_c)
                pygame.draw.polygon(surf, DARK_PURPLE, pts_c, 2)
                for gx3 in [cx - cw//4, cx, cx + cw//4]:
                    pygame.draw.circle(surf, HOT_PINK, (gx3, ctop + cw//5), max(2, size//16))
        return

    _draw_marshmallow_procedural(surf, cx, cy, size, blink, powered, walk_t, direction)


def _draw_marshmallow_procedural(surf, cx, cy, size=36, blink=False, powered=False, walk_t=0, direction=(0,0)):
    s = size
    BODY       = (245, 215, 255) if powered else (255, 255, 255)
    BODY_SHADE = (200, 175, 215) if powered else (220, 215, 228)
    OUTLINE    = (80,  45,  20)
    EAR_LIGHT  = (200, 160, 110)
    EAR_MID    = (170, 125,  75)
    EAR_DARK   = (130,  90,  45)
    EYE_IRIS   = (65,  110, 190)
    EYE_PUPIL  = (10,   5,  25)
    BLUSH_C    = (255, 130, 160)
    MOUTH_C    = (80,  45,  20)
    MOUTH_IN   = (215,  85, 125)

    moving = (direction[0] != 0 or direction[1] != 0)
    bob    = 0
    stride = int(4 * math.sin(walk_t * 0.28)) if moving else 0

    bw = int(s * 0.90); bh = int(s * 0.88)
    body_rect = pygame.Rect(cx - bw//2, cy - bh//2, bw, bh)

    if powered:
        gs = pygame.Surface((s*3, s*3), pygame.SRCALPHA)
        pygame.draw.circle(gs, (210, 80, 255, 40), (s*3//2, s*3//2), s)
        surf.blit(gs, (cx - s*3//2, cy - s*3//2))

    lw = max(4, s*16//100); lh = max(5, s*18//100)
    ly = cy + bh//2 - 2
    for lsign, loff in [(-1, stride), (1, -stride)]:
        lx = cx + lsign * bw//4 - lw//2
        pygame.draw.rect(surf, BODY_SHADE, (lx, ly + loff, lw, lh), border_radius=3)
        pygame.draw.rect(surf, OUTLINE,    (lx, ly + loff, lw, lh), 2, border_radius=3)

    ew = max(5, s*16//100); eh = max(7, s*26//100)
    ear_y = cy - eh//3
    elx = cx - bw//2 - ew//2 + 2
    erx = cx + bw//2 - ew//2 - 2
    for ex_x in [elx, erx]:
        pygame.draw.rect(surf, EAR_MID,   (ex_x, ear_y, ew, eh), border_radius=3)
        pygame.draw.rect(surf, EAR_DARK,  (ex_x, ear_y + eh//2, ew, eh//2), border_radius=2)
        pygame.draw.rect(surf, EAR_LIGHT, (ex_x+1, ear_y+1, ew-2, eh//3), border_radius=2)
        pygame.draw.rect(surf, OUTLINE,   (ex_x, ear_y, ew, eh), 2, border_radius=3)

    if direction[1] != 0 and moving:
        flap_frame = (walk_t // 8) % 2
        arm_len  = max(8, s * 32 // 100)
        hand_rad = max(4, s * 14 // 100)
        for side in [-1, 1]:
            angle = (math.pi * 1.3) * (-side) if flap_frame == 0 else (math.pi * 0.85) * (-side)
            ax = cx + side * (s * 35 // 100)
            ay = cy
            ex2 = int(ax + arm_len * math.cos(angle))
            ey2 = int(ay + arm_len * math.sin(angle))
            pygame.draw.line(surf, OUTLINE, (ax, ay), (ex2, ey2), max(2, s//12))
            pygame.draw.line(surf, BODY,    (ax, ay), (ex2, ey2), max(1, s//16))
            pygame.draw.circle(surf, BODY,    (ex2, ey2), hand_rad)
            pygame.draw.circle(surf, OUTLINE, (ex2, ey2), hand_rad, 2)
    else:
        aw = max(6, s*22//100); ah = max(4, s*14//100)
        arm_y2 = cy - ah//4
        for ax2 in [cx - bw//2 - aw + 3, cx + bw//2 - 3]:
            pygame.draw.ellipse(surf, BODY_SHADE, (ax2, arm_y2, aw, ah))
            pygame.draw.ellipse(surf, OUTLINE,    (ax2, arm_y2, aw, ah), 2)

    pygame.draw.ellipse(surf, BODY, body_rect)
    shade_surf = pygame.Surface((bw-6, bh*3//8), pygame.SRCALPHA)
    pygame.draw.ellipse(shade_surf, (*BODY_SHADE, 200), (0, 0, bw-6, bh*3//8))
    surf.blit(shade_surf, (cx - bw//2 + 3, cy + bh//8))
    pygame.draw.ellipse(surf, OUTLINE, body_rect, 2)
    gloss_w = max(6, bw*2//5); gloss_h = max(2, bh//7)
    gs2 = pygame.Surface((gloss_w, gloss_h), pygame.SRCALPHA)
    pygame.draw.ellipse(gs2, (255, 255, 255, 200), (0, 0, gloss_w, gloss_h))
    surf.blit(gs2, (cx - gloss_w//2, cy - bh//2 + 3))

    face_top = cy - bh//2
    face_h   = bh
    eye_r  = max(5, s*22//100); iris_r = max(4, s*16//100)
    pup_r  = max(2, s* 8//100); shi1_r = max(1, s* 6//100)
    eye_y  = face_top + int(face_h * 0.38)
    eye_lx = cx - s*20//100; eye_rx = cx + s*20//100
    pdx = direction[0]; pdy = direction[1]

    if not blink:
        for ex in [eye_lx, eye_rx]:
            pygame.draw.circle(surf, WHITE,     (ex, eye_y), eye_r)
            pygame.draw.circle(surf, OUTLINE,   (ex, eye_y), eye_r, 2)
            pygame.draw.circle(surf, EYE_IRIS,  (ex+pdx, eye_y+pdy), iris_r)
            pygame.draw.circle(surf, EYE_PUPIL, (ex+pdx, eye_y+pdy), pup_r)
            pygame.draw.circle(surf, WHITE,     (ex+pdx+shi1_r, eye_y+pdy-shi1_r), shi1_r)
    else:
        for ex in [eye_lx, eye_rx]:
            pygame.draw.arc(surf, OUTLINE,
                            pygame.Rect(ex-eye_r, eye_y-eye_r//2, eye_r*2, eye_r),
                            0, math.pi, 2)

    blush_y  = eye_y + eye_r + max(1, s//18)
    blush_xL = cx - s*30//100; blush_xR = cx + s*30//100
    bl_len   = max(2, s*9//100); bl_thick = max(1, s*3//100)
    for bx2, bsign in [(blush_xL, 1), (blush_xR, -1)]:
        for di in [-1, 1]:
            ox = di * max(1, s//16) * bsign
            pygame.draw.line(surf, BLUSH_C,
                             (bx2 + ox, blush_y),
                             (bx2 + ox + bsign*2, blush_y + bl_len), bl_thick)

    nose_y = eye_y + eye_r - max(1, s//16)
    nw = max(1, s//16)
    pygame.draw.line(surf, MOUTH_C, (cx - nw, nose_y), (cx, nose_y + nw), max(1, s//20))
    pygame.draw.line(surf, MOUTH_C, (cx + nw, nose_y), (cx, nose_y + nw), max(1, s//20))

    mouth_y = nose_y + nw + max(1, s//12)
    if moving:
        mw = max(3, s*14//100); mh = max(2, s*9//100)
        pygame.draw.ellipse(surf, MOUTH_C,  (cx-mw, mouth_y, mw*2, mh))
        pygame.draw.ellipse(surf, MOUTH_IN, (cx-mw+1, mouth_y+1, mw*2-2, mh-1))
    else:
        sw = max(5, s*18//100); sh = max(3, s*11//100)
        pygame.draw.arc(surf, MOUTH_C,
                        pygame.Rect(cx - sw//2, mouth_y - sh//3, sw, sh),
                        math.pi, 2*math.pi, 2)

    if powered:
        cw   = s*50//100
        ctop = cy - bh//2 - s*20//100
        pts_c = [
            (cx - cw//2, ctop + cw//3), (cx - cw//2, ctop),
            (cx - cw//4, ctop + cw//4), (cx, ctop - cw//3),
            (cx + cw//4, ctop + cw//4), (cx + cw//2, ctop),
            (cx + cw//2, ctop + cw//3),
        ]
        pygame.draw.polygon(surf, GOLD,    pts_c)
        pygame.draw.polygon(surf, OUTLINE, pts_c, 1)
        for gx3 in [cx - cw//4, cx, cx + cw//4]:
            pygame.draw.circle(surf, HOT_PINK, (gx3, ctop + cw//5), max(2, s//12))

# ─────────────────────────────────────────────
#  DRAW: ALIEN ENEMY
# ─────────────────────────────────────────────
ENEMY_PALETTES = [
    ((180,  60, 220), (100,  10, 150)),
    ((220,  70,  70), (150,  10,  10)),
    ((50,  160, 220), ( 10,  80, 160)),
]

def draw_alien(surf, cx, cy, size=18, frozen=False, t=0, palette_idx=0):
    if frozen:
        body_col  = (180, 235, 255)
        body_edge = (60, 140, 200)
    else:
        bc2, be2 = ENEMY_PALETTES[palette_idx % len(ENEMY_PALETTES)]
        pulse = int(18*math.sin(t*0.12))
        body_col  = (min(255,max(0,bc2[0]+pulse)), bc2[1], min(255,max(0,bc2[2]+pulse)))
        body_edge = be2

    pts = []
    for i in range(13):
        ang = math.pi + i*math.pi/12
        pts.append((cx + int(size*math.cos(ang)), cy + int(size*math.sin(ang))))
    skirt_y = cy + size
    for i in range(11):
        bx = cx - size + i*size*2//10
        wave = int(4*math.sin(t*0.15 + i*1.2))
        by = skirt_y + wave + (4 if i%2==0 else 0)
        pts.append((bx, by))
    pygame.draw.polygon(surf, body_col, pts)
    pygame.draw.polygon(surf, body_edge, pts, 2)

    atx = cx + int(5*math.sin(t*0.08)); aty = cy - size - 9
    pygame.draw.line(surf, body_edge, (cx, cy-size), (atx, aty), 2)
    col_ant = YELLOW if not frozen else CYAN
    pygame.draw.circle(surf, col_ant,   (atx, aty), 3)
    pygame.draw.circle(surf, body_edge, (atx, aty), 3, 1)

    ey2 = cy - size//4
    el  = cx - size//3; er = cx + size//3
    ew  = size//2;      eh = size//3
    for exx in [el, er]:
        pygame.draw.ellipse(surf, WHITE,     (exx-ew//2, ey2-eh//2, ew, eh))
        pygame.draw.ellipse(surf, body_edge, (exx-ew//2, ey2-eh//2, ew, eh), 1)
    poff = int(2*math.sin(t*0.07)); pr = max(2, size//9)
    for exx in [el, er]:
        pygame.draw.circle(surf, (10,0,40), (exx+poff, ey2), pr)
        pygame.draw.circle(surf, WHITE,     (exx+poff+1, ey2-1), max(1,size//16))

    mx0 = cx - size//3; mx1 = cx + size//3; mpts_y = cy + size//4
    for i in range(6):
        x0 = mx0 + i*(mx1-mx0)//6; x1 = mx0 + (i+1)*(mx1-mx0)//6
        y0 = mpts_y + (3 if i%2==0 else -3); y1 = mpts_y + (-3 if i%2==0 else 3)
        pygame.draw.line(surf, body_edge, (x0,y0),(x1,y1), 2)

    if frozen:
        for i in range(6):
            ang = i*math.pi/3
            ex3 = cx + int((size+6)*math.cos(ang)); ey3 = cy + int((size+6)*math.sin(ang))
            pygame.draw.line(surf, CYAN, (cx,cy), (ex3,ey3), 2)
            pygame.draw.circle(surf, WHITE, (ex3,ey3), 2)
        ice_s = pygame.Surface((size*2+4,size*2+4), pygame.SRCALPHA)
        pygame.draw.circle(ice_s, (180,240,255,60),(size+2,size+2),size)
        surf.blit(ice_s, (cx-size-2, cy-size-2))

# ─────────────────────────────────────────────
#  DRAW: WALL / SUGAR / CANDY / EXIT
# ─────────────────────────────────────────────
def draw_wall(surf, gx, gy):
    x = MAZE_OFFSET_X + gx*CELL; y = MAZE_OFFSET_Y + gy*CELL
    pygame.draw.rect(surf, WALL_COLOR, (x,y,CELL,CELL), border_radius=7)
    pygame.draw.line(surf, WALL_SHINE, (x+4,y+4),(x+CELL-5,y+4), 2)
    pygame.draw.line(surf, WALL_SHINE, (x+4,y+4),(x+4,y+CELL-5), 2)
    pygame.draw.rect(surf, WALL_BORDER, (x,y,CELL,CELL), 3, border_radius=7)
    pygame.draw.rect(surf, WALL_BORDER, (x+5,y+5,CELL-10,CELL-10), 1, border_radius=4)

def draw_sugar(surf, gx, gy, t):
    cx = MAZE_OFFSET_X + gx*CELL + CELL//2; cy = MAZE_OFFSET_Y + gy*CELL + CELL//2
    pulse = 6 + int(2*math.sin(t*0.1 + gx*0.7 + gy*0.5))
    gs = pygame.Surface((pulse*4+4, pulse*4+4), pygame.SRCALPHA)
    pygame.draw.circle(gs, (255,255,255,50), (pulse*2+2,pulse*2+2), pulse*2)
    surf.blit(gs, (cx-pulse*2-2, cy-pulse*2-2))
    pygame.draw.circle(surf, WHITE,    (cx,cy), pulse)
    pygame.draw.circle(surf, LAVENDER, (cx,cy), pulse, 2)
    pygame.draw.circle(surf, WHITE,    (cx-pulse//3, cy-pulse//3), max(2, pulse//3))

def draw_candy_pickup(surf, gx, gy, t):
    cx = MAZE_OFFSET_X + gx*CELL + CELL//2; cy = MAZE_OFFSET_Y + gy*CELL + CELL//2
    bob = int(3*math.sin(t*0.08)); cy += bob
    ga = int(55 + 35*math.sin(t*0.1))
    gs = pygame.Surface((48,48), pygame.SRCALPHA)
    pygame.draw.circle(gs, (*HOT_PINK, ga), (24,24), 20)
    surf.blit(gs, (cx-24, cy-24))
    pygame.draw.line(surf, (210,185,230), (cx,cy+16),(cx,cy+3), 3)
    ball_r = 12
    pygame.draw.circle(surf, HOT_PINK, (cx,cy-3), ball_r)
    ang = t*0.07
    for i in range(3):
        sa = ang + i*2*math.pi/3
        sx1 = cx + int(ball_r*0.35*math.cos(sa)); sy1 = cy-3 + int(ball_r*0.35*math.sin(sa))
        sx2 = cx + int(ball_r*0.9*math.cos(sa+0.65)); sy2 = cy-3 + int(ball_r*0.9*math.sin(sa+0.65))
        pygame.draw.line(surf, YELLOW, (sx1,sy1),(sx2,sy2), 2)
    pygame.draw.circle(surf, DARK_PURPLE, (cx,cy-3), ball_r, 2)
    pygame.draw.circle(surf, WHITE, (cx-3,cy-6), 3)
    for i in range(4):
        sa = t*0.05 + i*math.pi/2
        stx = cx + int(18*math.cos(sa)); sty = cy-3 + int(18*math.sin(sa))
        pygame.draw.circle(surf, YELLOW, (stx,sty), 3)

def draw_star(surf, cx, cy, r_outer, r_inner, color, outline_color=None):
    pts = []
    for i in range(10):
        angle = math.pi / 5 * i - math.pi / 2
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    pygame.draw.polygon(surf, color, pts)
    if outline_color:
        pygame.draw.polygon(surf, outline_color, pts, 2)

def draw_exit(surf, gx, gy, unlocked, t):
    x = MAZE_OFFSET_X + gx*CELL; y = MAZE_OFFSET_Y + gy*CELL
    col = GOLD if unlocked else (160,120,140)
    cx = x + CELL // 2; cy = y + CELL // 2

    if unlocked:
        ga = int(100 + 80 * math.sin(t * 0.1))
        gs = pygame.Surface((CELL+16, CELL+16), pygame.SRCALPHA)
        pygame.draw.rect(gs, (*GOLD, ga), (0, 0, CELL+16, CELL+16), border_radius=8)
        surf.blit(gs, (x-8, y-8))

    pygame.draw.rect(surf, col, (x+3, y+3, CELL-6, CELL-6), border_radius=6)
    pygame.draw.rect(surf, DARK_PURPLE, (x+3, y+3, CELL-6, CELL-6), 2, border_radius=6)

    if unlocked:
        draw_star(surf, cx, cy, r_outer=10, r_inner=4,
                  color=YELLOW, outline_color=DARK_PURPLE)
    else:
        pygame.draw.line(surf, DARK_PURPLE, (cx-6, cy-6), (cx+6, cy+6), 3)
        pygame.draw.line(surf, DARK_PURPLE, (cx+6, cy-6), (cx-6, cy+6), 3)
        pygame.draw.circle(surf, DARK_PURPLE, (x+CELL-10, cy), 3)

# ─────────────────────────────────────────────
#  HUD
# ─────────────────────────────────────────────
def draw_hud(surf, score, sugar_left, total_sugar, powered, power_timer, lives):
    pygame.draw.rect(surf, (40,8,60), (0,0,WIDTH,36))
    draw_text_shadow(surf, f"Score: {score}", hud_font, YELLOW, 80, 18, DARK_PURPLE, 1)
    draw_text_shadow(surf, f"Sugar: {total_sugar-sugar_left}/{total_sugar}", hud_font, WHITE, 270, 18, DARK_PURPLE, 1)
    if powered:
        bw2 = int((power_timer/300)*150)
        pygame.draw.rect(surf, (80,0,120),(400,10,150,16), border_radius=4)
        pygame.draw.rect(surf, HOT_PINK,  (400,10,bw2,16), border_radius=4)
        draw_text_shadow(surf, "POWER!", hud_font, HOT_PINK, 570, 18, DARK_PURPLE, 1)
    for i in range(lives):
        lx = WIDTH - 34 - i*34
        if selected_character == "mallow":
            if _hud_sprite:
                surf.blit(_hud_sprite, _hud_sprite.get_rect(center=(lx, 18)))
            else:
                draw_marshmallow(surf, lx, 18, size=15)
        else:
            idle = _sheet_idle("down")
            if idle:
                hud_icon = pygame.transform.scale(idle, (28, 28))
                surf.blit(hud_icon, hud_icon.get_rect(center=(lx, 18)))
            else:
                pygame.draw.circle(surf, LAVENDER, (lx, 18), 10)

# ─────────────────────────────────────────────
#  PLAYER
# ─────────────────────────────────────────────
class Player:
    def __init__(self, gx, gy):
        self.px = float(gx); self.py = float(gy)
        self.gx = gx;        self.gy = gy
        self.speed    = 4.0
        self.dir      = (0, 0)
        self.next_dir = (0, 0)
        self.powered     = False
        self.power_timer = 0
        self.lives  = 3
        self.score  = 0
        self.blink_t = 0
        self.blink   = False
        self.walk_t     = 0
        self.last_facing = "down"  # track last movement direction for idle sprite

    def set_dir(self, d):
        self.next_dir = d

    def can_move(self, grid, nx, ny):
        return 0 <= nx < COLS and 0 <= ny < ROWS and grid[ny][nx] != 1

    def update(self, grid, dt):
        self.blink_t += 1
        if self.blink_t > 120:
            self.blink = not self.blink
            self.blink_t = 0

        if self.powered:
            self.power_timer -= 1
            if self.power_timer <= 0:
                self.powered = False

        spd = self.speed * dt / 1000.0

        ndx, ndy = self.next_dir
        if ndx or ndy:
            tnx = int(round(self.px)) + ndx
            tny = int(round(self.py)) + ndy
            if self.can_move(grid, tnx, tny):
                self.dir = self.next_dir

        dx, dy = self.dir
        if dx or dy:
            self.walk_t += 1
            # Update last facing so idle shows correct direction sprite
            if   dx > 0: self.last_facing = "right"
            elif dx < 0: self.last_facing = "left"
            elif dy < 0: self.last_facing = "up"
            elif dy > 0: self.last_facing = "down"
            nx2 = self.px + dx * spd
            ny2 = self.py + dy * spd
            gnx = int(round(nx2)); gny = int(round(ny2))
            if self.can_move(grid, gnx, gny):
                self.px = nx2; self.py = ny2
                self.gx = gnx; self.gy = gny
            else:
                self.px = round(self.px); self.py = round(self.py)
                self.gx = int(self.px);   self.gy = int(self.py)
                self.dir = (0, 0)

    def collect(self, grid):
        gx2, gy2 = int(round(self.px)), int(round(self.py))
        c = grid[gy2][gx2]
        if c == 2:
            grid[gy2][gx2] = 0; self.score += 10; return "sugar"
        if c == 3:
            grid[gy2][gx2] = 0; self.score += 50
            self.powered = True; self.power_timer = 300; return "candy"
        return None

    def pixel_pos(self):
        snap_x = int(round(self.px))
        snap_y = int(round(self.py))
        return (MAZE_OFFSET_X + snap_x * CELL + CELL // 2,
                MAZE_OFFSET_Y + snap_y * CELL + CELL // 2)

    def draw(self, surf):
        cx, cy = self.pixel_pos()
        if selected_character == "sheet":
            draw_sheet_character(surf, cx, cy,
                                 direction=self.dir,
                                 walk_t=self.walk_t,
                                 blink=self.blink,
                                 powered=self.powered,
                                 last_facing=self.last_facing)
        else:
            draw_marshmallow(surf, cx, cy, size=SPRITE_SIZE[0], blink=self.blink,
                             powered=self.powered, walk_t=self.walk_t,
                             direction=self.dir)

# ─────────────────────────────────────────────
#  ENEMY
# ─────────────────────────────────────────────
class Enemy:
    DIRS = [(1,0),(-1,0),(0,1),(0,-1)]

    def __init__(self, gx, gy, idx=0):
        self.gx = float(gx); self.gy = float(gy)
        self.dir  = random.choice(self.DIRS)
        self.speed = 1.9 + idx*0.25
        self.idx   = idx
        self.frozen = False; self.freeze_timer = 0

    def update(self, grid, player, dt):
        if self.frozen:
            self.freeze_timer -= 1
            if self.freeze_timer <= 0: self.frozen = False
            return
        spd = self.speed * dt / 1000.0
        dx, dy = self.dir
        nx2 = self.gx + dx*spd; ny2 = self.gy + dy*spd
        gnx = int(round(nx2)); gny = int(round(ny2))
        if 0 <= gnx < COLS and 0 <= gny < ROWS and grid[gny][gnx] != 1:
            self.gx = nx2; self.gy = ny2
        else:
            self.gx = round(self.gx); self.gy = round(self.gy)
            possible = []
            for d in self.DIRS:
                ex2 = int(round(self.gx))+d[0]; ey2 = int(round(self.gy))+d[1]
                if 0<=ex2<COLS and 0<=ey2<ROWS and grid[ey2][ex2]!=1 and d!=(-dx,-dy):
                    possible.append(d)
            if not possible: possible = [(-dx,-dy)]
            if random.random() < 0.55:
                pdx = player.gx - int(round(self.gx)); pdy = player.gy - int(round(self.gy))
                self.dir = max(possible, key=lambda d: d[0]*pdx+d[1]*pdy)
            else:
                self.dir = random.choice(possible)

    def freeze(self): self.frozen=True; self.freeze_timer=260

    def pixel_pos(self):
        snap_x = int(round(self.gx))
        snap_y = int(round(self.gy))
        return (MAZE_OFFSET_X + snap_x * CELL + CELL // 2,
                MAZE_OFFSET_Y + snap_y * CELL + CELL // 2)

    def draw(self, surf, t):
        cx, cy = self.pixel_pos()
        draw_alien(surf, cx, cy, size=18, frozen=self.frozen, t=t, palette_idx=self.idx)

# ─────────────────────────────────────────────
#  CHARACTER SELECT SCREEN
# ─────────────────────────────────────────────
def run_character_select():
    """Returns 'mallow' or 'sheet'."""
    global selected_character
    tick = 0
    preview_walk_t = 0
    # Animation state for preview
    preview_dirs = [(1,0), (0,1), (-1,0), (0,-1)]
    dir_idx = 0
    dir_timer = 0

    # Card layout
    card_w, card_h = 220, 260
    gap = 60
    total_w = card_w * 2 + gap
    card1_x = WIDTH // 2 - total_w // 2
    card2_x = card1_x + card_w + gap
    card_y = HEIGHT // 2 - card_h // 2 + 20

    cursor = 0  # 0 = mallow, 1 = sheet

    while True:
        dt = clock.tick(60)
        tick += 1
        preview_walk_t += 1
        dir_timer += 1
        if dir_timer > 40:
            dir_timer = 0
            dir_idx = (dir_idx + 1) % len(preview_dirs)

        cur_dir = preview_dirs[dir_idx]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    cursor = 0
                if event.key in (pygame.K_RIGHT, pygame.K_d):
                    cursor = 1
                if event.key == pygame.K_RETURN:
                    selected_character = "mallow" if cursor == 0 else "sheet"
                    return selected_character
                if event.key == pygame.K_ESCAPE:
                    return None  # go back to start screen

        # Draw background
        screen.blit(start_bg, (0, 0))
        screen.blit(overlay, (0, 0))

        for sp in sparkles:
            sp.update()
            sp.draw(screen)

        # Title
        bounce = math.sin(tick * 0.05) * 4
        draw_text_outline(screen, "Choose Your Character", sel_font, YELLOW,
                          WIDTH // 2, int(60 + bounce), DARK_PURPLE, 3)
        draw_text_shadow(screen, "LEFT / RIGHT to switch   |   ENTER to confirm",
                         sel_sub, LAVENDER, WIDTH // 2, 100, DARK_PURPLE, 1)

        cards = [
            {"x": card1_x, "label": "Mallow",  "id": "mallow", "idx": 0},
            {"x": card2_x, "label": "New Hero", "id": "sheet",  "idx": 1},
        ]

        for card in cards:
            cx_card = card["x"]
            is_sel  = (cursor == card["idx"])

            # Card glow if selected
            if is_sel:
                glow = pygame.Surface((card_w + 20, card_h + 20), pygame.SRCALPHA)
                ga = int(80 + 60 * math.sin(tick * 0.1))
                pygame.draw.rect(glow, (*HOT_PINK, ga),
                                 (0, 0, card_w + 20, card_h + 20), border_radius=18)
                screen.blit(glow, (cx_card - 10, card_y - 10))

            # Card body
            card_col  = (80, 20, 110) if is_sel else (40, 8, 60)
            border_col = HOT_PINK if is_sel else LAVENDER
            pygame.draw.rect(screen, card_col,
                             (cx_card, card_y, card_w, card_h), border_radius=14)
            pygame.draw.rect(screen, border_col,
                             (cx_card, card_y, card_w, card_h), 3, border_radius=14)

            # Character preview (animated)
            preview_cx = cx_card + card_w // 2
            preview_cy = card_y + card_h // 2 - 20

            # Draw larger preview
            if card["id"] == "mallow":
                draw_marshmallow(screen, preview_cx, preview_cy,
                                 size=72, walk_t=preview_walk_t,
                                 direction=cur_dir)
            else:
                # Scale up sheet char for preview
                dx2, dy2 = cur_dir
                if   dx2 > 0: akey = "right"
                elif dx2 < 0: akey = "left"
                elif dy2 < 0: akey = "up"
                else:         akey = "down"
                frames = _walk_anim.get(akey)
                if frames:
                    fidx = (preview_walk_t // 8) % len(frames)
                    sprite = frames[fidx]
                    big = pygame.transform.scale(sprite, (72, 72))
                    screen.blit(big, big.get_rect(center=(preview_cx, preview_cy)))
                else:
                    pygame.draw.circle(screen, LAVENDER, (preview_cx, preview_cy), 36)

            # Name label
            name_surf = sel_font.render(card["label"], True,
                                        YELLOW if is_sel else SOFT_WHITE)
            screen.blit(name_surf,
                        name_surf.get_rect(center=(cx_card + card_w // 2,
                                                   card_y + card_h - 36)))

            # Selected badge
            if is_sel:
                badge = prompt_font.render("SELECTED", True, HOT_PINK)
                screen.blit(badge,
                            badge.get_rect(center=(cx_card + card_w // 2,
                                                   card_y + card_h - 10)))

        # Arrow indicators
        if cursor == 1:
            draw_text_shadow(screen, "< Back", sel_sub, LAVENDER,
                             cards[0]["x"] + card_w // 2, card_y + card_h + 30, DARK_PURPLE, 1)
        if cursor == 0:
            draw_text_shadow(screen, "Next >", sel_sub, LAVENDER,
                             cards[1]["x"] + card_w // 2, card_y + card_h + 30, DARK_PURPLE, 1)

        draw_text_shadow(screen, "ESC = Back to Menu", small_font, (180, 140, 210),
                         WIDTH // 2, HEIGHT - 20, DARK_PURPLE, 1)

        pygame.display.flip()

# ─────────────────────────────────────────────
#  LEVEL 1
# ─────────────────────────────────────────────
def run_level1(carry_lives=3, carry_score=0):
    grid, player_start, exit_pos = build_maze()
    total_sugar = sum(row.count(2) for row in grid)

    player = Player(player_start[0], player_start[1])
    player.lives = carry_lives; player.score = carry_score

    candidate_spawns = [
        (1, 1), (COLS-2, 1), (1, ROWS-2), (COLS-2, ROWS-2),
        (COLS//2, 1), (1, ROWS//2), (COLS-2, ROWS//2)
    ]
    def dist2(a,b): return (a[0]-b[0])**2+(a[1]-b[1])**2

    used = []; enemies = []
    for idx in range(3):
        best = None; best_d = -1
        for c in candidate_spawns:
            if c in used: continue
            gx2,gy2 = c
            if not(0<=gx2<COLS and 0<=gy2<ROWS): continue
            if grid[gy2][gx2]==1: continue
            d = dist2(c, player_start)
            for u in used: d = min(d, dist2(c,u))
            if d > best_d: best_d=d; best=c
        if best:
            used.append(best)
            enemies.append(Enemy(best[0], best[1], idx))

    tick = 0; game_state = "playing"; flash_particles = []

    def count_sugar(): return sum(row.count(2) for row in grid)

    while True:
        dt = clock.tick(60); tick += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: return "quit"
                if game_state == "playing":
                    if event.key in (pygame.K_LEFT,  pygame.K_a): player.set_dir((-1,0))
                    if event.key in (pygame.K_RIGHT, pygame.K_d): player.set_dir(( 1,0))
                    if event.key in (pygame.K_UP,    pygame.K_w): player.set_dir(( 0,-1))
                    if event.key in (pygame.K_DOWN,  pygame.K_s): player.set_dir(( 0, 1))
                elif game_state in ("dead","win"):
                    if event.key == pygame.K_RETURN:
                        if game_state == "win":    return "win"
                        elif player.lives > 0:     return run_level1(player.lives, player.score)
                        else:                      return "gameover"

        if game_state == "playing":
            player.update(grid, dt)
            col2 = player.collect(grid)
            if col2 == "candy":
                px2,py2 = player.pixel_pos()
                for _ in range(24):
                    flash_particles.append({'x':px2,'y':py2,
                        'vx':random.uniform(-4,4),'vy':random.uniform(-4,4),
                        'life':50,'color':random.choice([HOT_PINK,YELLOW,LAVENDER,WHITE,CYAN])})

            for e in enemies: e.update(grid, player, dt)

            px2,py2 = player.pixel_pos()
            for e in enemies:
                ex3,ey3 = e.pixel_pos()
                if math.hypot(px2-ex3,py2-ey3) < CELL * 0.6:
                    if player.powered and not e.frozen:
                        e.freeze(); player.score+=200
                        for _ in range(18):
                            flash_particles.append({'x':ex3,'y':ey3,
                                'vx':random.uniform(-5,5),'vy':random.uniform(-5,5),
                                'life':40,'color':random.choice([CYAN,WHITE,LAVENDER,YELLOW])})
                    elif not e.frozen:
                        player.lives -= 1; game_state="dead"

            sl = count_sugar()
            epx2 = MAZE_OFFSET_X+exit_pos[0]*CELL+CELL//2
            epy2 = MAZE_OFFSET_Y+exit_pos[1]*CELL+CELL//2
            if sl==0 and math.hypot(px2-epx2,py2-epy2)<CELL:
                game_state="win"

        for p in flash_particles[:]:
            p['x']+=p['vx']; p['y']+=p['vy']; p['life']-=1
            if p['life']<=0: flash_particles.remove(p)

        # ── DRAW ──
        screen.blit(level_bg, (0,0))
        mo = pygame.Surface((COLS*CELL,ROWS*CELL), pygame.SRCALPHA)
        mo.fill((255,240,250,100))
        screen.blit(mo, (MAZE_OFFSET_X, MAZE_OFFSET_Y))

        sl = count_sugar(); exit_unlocked = sl==0

        for gy2 in range(ROWS):
            for gx2 in range(COLS):
                c = grid[gy2][gx2]
                if c==2: draw_sugar(screen, gx2, gy2, tick)
                elif c==3: draw_candy_pickup(screen, gx2, gy2, tick)
        draw_exit(screen, exit_pos[0], exit_pos[1], exit_unlocked, tick)

        for gy2 in range(ROWS):
            for gx2 in range(COLS):
                if grid[gy2][gx2] == 1:
                    draw_wall(screen, gx2, gy2)

        for e in enemies: e.draw(screen, tick)
        player.draw(screen)

        for p in flash_particles:
            alpha2 = int(255*p['life']/50); r2 = max(1, int(5*p['life']/50))
            tmp = pygame.Surface((r2*2+2,r2*2+2), pygame.SRCALPHA)
            pygame.draw.circle(tmp, (*p['color'][:3],alpha2),(r2+1,r2+1),r2)
            screen.blit(tmp,(int(p['x'])-r2-1,int(p['y'])-r2-1))

        draw_hud(screen, player.score, sl, total_sugar, player.powered, player.power_timer, player.lives)
        ctrl = small_font.render("WASD / Arrows  |  ESC = back", True, (200,170,230))
        screen.blit(ctrl, (10, HEIGHT-22))
        draw_text_shadow(screen, "LEVEL 1", small_font, LAVENDER, WIDTH//2, HEIGHT-14, DARK_PURPLE, 1)

        if game_state=="dead":
            ov2 = pygame.Surface((WIDTH,HEIGHT), pygame.SRCALPHA)
            ov2.fill((80,0,40,165)); screen.blit(ov2,(0,0))
            msg = "Oh no! You got caught!" if player.lives>0 else "Game Over!"
            draw_text_outline(screen, msg, big_font, HOT_PINK, WIDTH//2, HEIGHT//2-24, DARK_PURPLE, 3)
            sub = (f"Lives: {player.lives}   Press ENTER to retry" if player.lives>0
                   else "Press ENTER to restart")
            draw_text_shadow(screen, sub, prompt_font, YELLOW, WIDTH//2, HEIGHT//2+28, DARK_PURPLE, 2)

        elif game_state=="win":
            ov2 = pygame.Surface((WIDTH,HEIGHT), pygame.SRCALPHA)
            ov2.fill((20,0,60,165)); screen.blit(ov2,(0,0))
            draw_text_outline(screen, "You escaped!", big_font, GOLD, WIDTH//2, HEIGHT//2-24, DARK_PURPLE, 3)
            draw_star(screen, WIDTH//2 + 140, HEIGHT//2-24, r_outer=18, r_inner=7,
                      color=GOLD, outline_color=DARK_PURPLE)
            draw_text_shadow(screen, f"Score: {player.score}   Press ENTER", prompt_font, YELLOW, WIDTH//2, HEIGHT//2+28, DARK_PURPLE, 2)

        pygame.display.flip()

# ─────────────────────────────────────────────
#  START SCREEN
# ─────────────────────────────────────────────
def run_start_screen():
    tick=0; blink_t=0; show_prompt=True
    while True:
        dt = clock.tick(60); tick+=1; blink_t+=1
        for event in pygame.event.get():
            if event.type==pygame.QUIT: pygame.quit(); sys.exit()
            if event.type==pygame.KEYDOWN:
                if event.key==pygame.K_RETURN: return "select"
                if event.key==pygame.K_ESCAPE: pygame.quit(); sys.exit()
        for sp in sparkles:      sp.update()
        for cd in candies_float: cd.update()
        if blink_t>=40: show_prompt=not show_prompt; blink_t=0

        screen.blit(start_bg,(0,0)); screen.blit(overlay,(0,0))
        for cd in candies_float: cd.draw(screen)
        for sp in sparkles:      sp.draw(screen)

        bounce = math.sin(tick*0.04)*5
        cc = [HOT_PINK,LAVENDER,YELLOW,CYAN,PINK,WHITE][(tick//12)%6]
        draw_text_outline(screen,"Candy Maze Escape",title_font,cc,WIDTH//2,int(100+bounce),DARK_PURPLE,3)
        sub2 = small_font.render("~ A Sweet Adventure ~",True,LAVENDER)
        screen.blit(sub2, sub2.get_rect(center=(WIDTH//2,152)))
        draw_guide(screen,tick)
        if show_prompt:
            pc = YELLOW if (tick//20)%2==0 else GOLD
            draw_text_shadow(screen,">>  Press  ENTER  to  Start  <<",
                             prompt_font,pc,WIDTH//2,HEIGHT-38,DARK_PURPLE,2)
        screen.blit(small_font.render("ESC to Quit",True,(200,170,230)),(10,HEIGHT-24))
        pygame.display.flip()

# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
def main():
    global selected_character
    scene = run_start_screen()
    while True:
        if scene == "select":
            result = run_character_select()
            if result is None:
                scene = run_start_screen()
            else:
                selected_character = result
                scene = "level1"
        elif scene == "level1":
            result = run_level1()
            if result in ("win", "gameover"):
                scene = run_start_screen()
            else:
                break
        else:
            break
    pygame.quit()

if __name__ == "__main__":
    main()