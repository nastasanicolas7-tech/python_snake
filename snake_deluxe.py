"""
SNAKE DELUXE
Versione potenziata del classico Snake in pygame, in un singolo file.

Novita rispetto all'originale:
- Movimento fluido (interpolazione tra le celle) e coda di input reattiva
- Menu animato con demo del serpente, scelta modalita (CLASSICA / WRAP)
  e difficolta (FACILE / MEDIO / DIFFICILE)
- Combo moltiplicatore, mele dorate a tempo, power-up (lentezza, fantasma,
  doppi punti, rimpicciolisci) e livelli con ostacoli
- Particelle, popups punteggio, screen shake, flash, vignettatura
- Audio e musica generati proceduralmente (nessun file esterno), tasto M
- Record e statistiche salvati in snake_deluxe_save.json

Comandi:
- Frecce / WASD: movimento
- INVIO: conferma / rigioca
- P o ESC: pausa (ESC torna al menu da pausa/game over)
- R: rigioca subito
- M: audio on/off
- Q: menu principale (da pausa)

Esecuzione:  python snake_deluxe.py
Dipendenza:  pygame (pip install pygame)
"""
from __future__ import annotations

import array
import colorsys
import json
import math
import os
import random
from dataclasses import dataclass

import pygame

CELL = 24
GRID_W, GRID_H = 30, 20
WIDTH = GRID_W * CELL
PLAY_H = GRID_H * CELL
HUD_H = 48
HEIGHT = PLAY_H + HUD_H
FPS_CAP = 120
MAX_DT = 0.05

MENU, PLAY, PAUSE, GAMEOVER = "menu", "play", "pause", "gameover"

BG_COLOR = (12, 16, 24)
HUD_COLOR = (18, 24, 34)
OBSTACLE_COLOR = (86, 98, 122)
TEXT_DIM = (150, 165, 190)

BASE_INTERVAL = {"FACILE": 0.15, "MEDIO": 0.115, "DIFFICILE": 0.085}
MIN_INTERVAL = 0.045
LEVEL_SPEEDUP = 0.93
COMBO_WINDOW = 5.0
COMBO_MAX = 5
GOLDEN_CHANCE = 0.12
GOLDEN_TTL = 8.0
POWERUP_TTL = 9.0
POWERUP_EVERY = (12.0, 20.0)
EFFECT_TIME = {"slow": 6.0, "ghost": 6.0, "x2": 8.0}
SLOW_FACTOR = 1.9
MAX_OBSTACLES = 14

APPLE_POINTS = 10
GOLDEN_POINTS = 50

POWERUP_INFO = {
    "slow": ("S", (80, 220, 255), "TEMPO LENTO"),
    "ghost": ("G", (190, 120, 255), "FANTASMA"),
    "x2": ("2x", (255, 210, 60), "DOPPI PUNTI"),
    "shrink": ("-", (120, 255, 140), "RIMPICCIOLISCI"),
}

DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
KEY_DIRS = {
    pygame.K_UP: (0, -1),
    pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1),
    pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0),
    pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0),
    pygame.K_d: (1, 0),
}

ALL_CELLS = [(x, y) for x in range(GRID_W) for y in range(GRID_H)]


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def opposite(direction):
    return (-direction[0], -direction[1])


def wrapped_dist(a, b):
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    return min(dx, GRID_W - dx) + min(dy, GRID_H - dy)


def rainbow(hue, sat=0.75, val=1.0):
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(hue % 1.0, sat, val))


@dataclass
class Food:
    pos: tuple
    golden: bool = False
    ttl: float = 0.0


@dataclass
class PowerUp:
    pos: tuple
    kind: str
    ttl: float


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: tuple


@dataclass
class Popup:
    x: float
    y: float
    text: str
    life: float
    max_life: float
    color: tuple
    big: bool = False


def save_path():
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snake_deluxe_save.json")
        with open(path, "a", encoding="utf-8"):
            pass
        return path
    except OSError:
        return os.path.join(os.path.expanduser("~"), ".snake_deluxe_save.json")


class SaveData:
    def __init__(self):
        self.path = save_path()
        self.best = 0
        self.games = 0
        self.apples = 0
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.best = int(data.get("best", 0))
            self.games = int(data.get("games", 0))
            self.apples = int(data.get("apples", 0))
        except (OSError, ValueError, AttributeError):
            pass

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump({"best": self.best, "games": self.games, "apples": self.apples}, fh)
        except OSError:
            pass


SR = 22050


def _tone(buf, start, dur, freq, wave="sine", amp=0.4, glide=None):
    total = int(dur * SR)
    i0 = int(start * SR)
    phase = 0.0
    attack = max(1, int(0.008 * SR))
    release = max(1, int(0.04 * SR))
    for i in range(total):
        idx = i0 + i
        if idx >= len(buf):
            break
        t = i / total if total else 0.0
        f = freq + (glide - freq) * t if glide else freq
        phase += 2.0 * math.pi * f / SR
        if wave == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave == "saw":
            s = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
        elif wave == "noise":
            s = random.uniform(-1.0, 1.0)
        else:
            s = math.sin(phase)
        env = min(1.0, i / attack, (total - i) / release)
        v = int(clamp(s * amp * env, -1.0, 1.0) * 32767)
        buf[idx] = clamp(buf[idx] + v, -32768, 32767)


class SoundBank:
    def __init__(self):
        self.enabled = True
        self.ok = False
        self.sounds = {}
        self.music = None
        self.music_channel = None
        try:
            pygame.mixer.pre_init(SR, -16, 1, 512)
            pygame.mixer.init(SR, -16, 1, 512)
            self.ok = True
        except Exception:
            self.ok = False
        if self.ok:
            self._build_sfx()
            self._build_music()

    def _build_sfx(self):
        raw = array.array("h", [0] * int(0.12 * SR))
        _tone(raw, 0.0, 0.1, 500, "square", 0.5, glide=950)
        eat = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(0.28 * SR))
        _tone(raw, 0.0, 0.08, 880, "sine", 0.45)
        _tone(raw, 0.08, 0.08, 1175, "sine", 0.45)
        _tone(raw, 0.16, 0.12, 1568, "sine", 0.45)
        golden = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(0.32 * SR))
        _tone(raw, 0.0, 0.3, 250, "saw", 0.4, glide=1400)
        power = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(0.8 * SR))
        _tone(raw, 0.0, 0.7, 320, "saw", 0.5, glide=50)
        _tone(raw, 0.0, 0.25, 0, "noise", 0.18)
        die = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(0.45 * SR))
        _tone(raw, 0.0, 0.1, 523, "square", 0.35)
        _tone(raw, 0.1, 0.1, 659, "square", 0.35)
        _tone(raw, 0.2, 0.22, 784, "square", 0.35)
        level = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(0.9 * SR))
        _tone(raw, 0.0, 0.18, 392, "square", 0.4)
        _tone(raw, 0.18, 0.18, 330, "square", 0.4)
        _tone(raw, 0.36, 0.18, 262, "square", 0.4)
        _tone(raw, 0.54, 0.32, 196, "square", 0.4)
        over = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(1.0 * SR))
        for k, note in enumerate([523, 659, 784, 1046]):
            _tone(raw, k * 0.13, 0.12, note, "square", 0.4)
        _tone(raw, 0.52, 0.4, 1046, "sine", 0.35)
        win = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(0.06 * SR))
        _tone(raw, 0.0, 0.045, 620, "sine", 0.3)
        ui_move = pygame.mixer.Sound(buffer=raw.tobytes())

        raw = array.array("h", [0] * int(0.12 * SR))
        _tone(raw, 0.0, 0.1, 700, "square", 0.4, glide=1300)
        ui_select = pygame.mixer.Sound(buffer=raw.tobytes())

        self.sounds = {
            "eat": eat,
            "golden": golden,
            "power": power,
            "die": die,
            "level": level,
            "over": over,
            "win": win,
            "ui_move": ui_move,
            "ui_select": ui_select,
        }

    def _build_music(self):
        bpm = 130.0
        beat = 60.0 / bpm
        bars = 4
        total = beat * 4 * bars
        buf = array.array("h", [0] * int(total * SR))
        bass = [110.0, 0, 110.0, 146.8, 110.0, 0, 110.0, 130.8,
                110.0, 0, 110.0, 146.8, 98.0, 0, 130.8, 123.5]
        for step, freq in enumerate(bass):
            if freq > 0:
                _tone(buf, step * beat / 2.0, 0.22, freq, "square", 0.16)
        for step in range(16):
            _tone(buf, (step + 0.5) * beat / 2.0, 0.03, 0, "noise", 0.05)
        chords = [(220.0, 261.6, 329.6), (220.0, 261.6, 329.6),
                  (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
        for bar, chord in enumerate(chords):
            for freq in chord:
                _tone(buf, bar * beat * 4, beat * 3.6, freq, "sine", 0.045)
        self.music = pygame.mixer.Sound(buffer=buf.tobytes())

    def play(self, name):
        if self.ok and self.enabled and name in self.sounds:
            self.sounds[name].play()

    def set_music(self, on):
        if not self.ok or self.music is None:
            return
        if on and self.enabled:
            if self.music_channel is None:
                self.music_channel = pygame.mixer.Channel(0)
            if not self.music_channel.get_busy():
                self.music_channel.play(self.music, loops=-1)
            self.music_channel.set_volume(0.3)
        elif self.music_channel is not None:
            self.music_channel.stop()


class Game:
    def __init__(self):
        pygame.init()
        self.sounds = SoundBank()
        pygame.display.set_caption("Snake Deluxe")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.world = pygame.Surface((WIDTH, PLAY_H))
        self.clock = pygame.time.Clock()
        self.fonts = {
            "title": pygame.font.SysFont("dejavusans,verdana,arial", 60, bold=True),
            "big": pygame.font.SysFont("dejavusans,verdana,arial", 42, bold=True),
            "med": pygame.font.SysFont("dejavusans,verdana,arial", 30, bold=True),
            "hud": pygame.font.SysFont("dejavusans,verdana,arial", 24, bold=True),
            "small": pygame.font.SysFont("dejavusans,verdana,arial", 21),
            "tiny": pygame.font.SysFont("dejavusans,verdana,arial", 16),
        }
        self.save = SaveData()
        self.mode = "CLASSICA"
        self.difficulty = "MEDIO"
        self.menu_items = [
            ("MODALITA", ["CLASSICA", "WRAP"]),
            ("DIFFICOLTA", ["FACILE", "MEDIO", "DIFFICILE"]),
            ("AUDIO", ["ON", "OFF"]),
            ("GIOCA", None),
            ("ESCI", None),
        ]
        self.menu_index = 0
        self.state = MENU
        self.time = 0.0
        self.running = True
        self.bg = self._build_background()
        self.vignette = self._build_vignette()
        self.particles = []
        self.popups = []
        self.ambient = self._build_ambient()
        self.shake = 0.0
        self.flash = (255, 255, 255)
        self.flash_strength = 0.0
        self.reset_demo()
        self.snake = []
        self.obstacles = []
        self.food = None
        self.powerup = None
        self.reset_playfield()

    def _build_background(self):
        bg = pygame.Surface((WIDTH, PLAY_H))
        bg.fill(BG_COLOR)
        for x in range(GRID_W):
            for y in range(GRID_H):
                if (x + y) % 2 == 0:
                    bg.fill((17, 22, 32), (x * CELL, y * CELL, CELL, CELL))
        for gx in range(GRID_W + 1):
            bg.fill((28, 36, 50), (gx * CELL - 1, 0, 1, PLAY_H))
        for gy in range(GRID_H + 1):
            bg.fill((28, 36, 50), (0, gy * CELL - 1, WIDTH, 1))
        return bg

    def _build_vignette(self):
        edge = 90
        vig = pygame.Surface((WIDTH, PLAY_H), pygame.SRCALPHA)
        for i in range(edge):
            alpha = int(110 * (1 - i / edge) ** 2.2)
            pygame.draw.line(vig, (0, 0, 0, alpha), (i, 0), (i, PLAY_H - 1))
            pygame.draw.line(vig, (0, 0, 0, alpha), (WIDTH - 1 - i, 0), (WIDTH - 1 - i, PLAY_H - 1))
            pygame.draw.line(vig, (0, 0, 0, alpha), (0, i), (WIDTH - 1, i))
            pygame.draw.line(vig, (0, 0, 0, alpha), (0, PLAY_H - 1 - i), (WIDTH - 1, PLAY_H - 1 - i))
        return vig

    def _build_ambient(self):
        return [
            Particle(
                random.uniform(0, WIDTH),
                random.uniform(0, PLAY_H),
                random.uniform(-6, 6),
                random.uniform(-18, -6),
                random.uniform(4, 9),
                9.0,
                random.uniform(1.0, 2.6),
                (90, 120, 170),
            )
            for _ in range(36)
        ]

    def reset_demo(self):
        self.demo_snake = [(10, 10), (9, 10), (8, 10)]
        self.demo_dir = (1, 0)
        self.demo_timer = 0.0
        self.demo_food = random.choice([c for c in ALL_CELLS if c not in self.demo_snake])

    def demo_step(self):
        head = self.demo_snake[0]
        options = []
        for d in DIRS:
            if d == opposite(self.demo_dir):
                continue
            nxt = ((head[0] + d[0]) % GRID_W, (head[1] + d[1]) % GRID_H)
            if nxt in self.demo_snake[:-1]:
                continue
            options.append((wrapped_dist(nxt, self.demo_food), d, nxt))
        if not options:
            self.reset_demo()
            return
        options.sort(key=lambda item: (item[0], random.random()))
        _, d, nxt = options[0]
        self.demo_dir = d
        self.demo_snake.insert(0, nxt)
        if nxt == self.demo_food:
            self.demo_food = random.choice([c for c in ALL_CELLS if c not in self.demo_snake])
            if len(self.demo_snake) >= 18:
                self.demo_snake.pop()
        else:
            self.demo_snake.pop()

    def reset_playfield(self):
        mid = GRID_H // 2
        self.snake = [(8, mid), (7, mid), (6, mid)]
        self.prev_snake = self.snake[:]
        self.direction = (1, 0)
        self.pending_dirs = []
        self.move_interval = BASE_INTERVAL[self.difficulty]
        self.move_timer = 0.0
        self.step_t = 0.0
        self.grow_pending = 0
        self.score = 0
        self.shown_score = 0.0
        self.apples = 0
        self.level = 1
        self.combo = 0
        self.last_eat = -100.0
        self.obstacles = []
        self.effects = {"slow": 0.0, "ghost": 0.0, "x2": 0.0}
        self.powerup = None
        self.powerup_timer = random.uniform(*POWERUP_EVERY)
        self.dying = False
        self.dying_timer = 0.0
        self.victory = False
        self.new_record = False
        self.food = self.spawn_food(allow_golden=True)

    def free_cells(self):
        occupied = set(self.snake) | set(self.obstacles)
        if self.food is not None:
            occupied.add(self.food.pos)
        if self.powerup is not None:
            occupied.add(self.powerup.pos)
        return [c for c in ALL_CELLS if c not in occupied]

    def spawn_food(self, allow_golden=True):
        cells = self.free_cells()
        if not cells:
            return None
        golden = allow_golden and random.random() < GOLDEN_CHANCE
        ttl = GOLDEN_TTL if golden else 0.0
        return Food(random.choice(cells), golden, ttl)

    def spawn_powerup(self):
        cells = self.free_cells()
        if not cells:
            return
        self.powerup = PowerUp(random.choice(cells), random.choice(list(POWERUP_INFO)), POWERUP_TTL)

    def spawn_obstacles(self, count):
        head = self.snake[0]
        cells = [c for c in self.free_cells()
                 if abs(c[0] - head[0]) + abs(c[1] - head[1]) >= 4]
        random.shuffle(cells)
        for pos in cells[:count]:
            if len(self.obstacles) >= MAX_OBSTACLES:
                break
            self.obstacles.append(pos)

    def start_game(self):
        self.reset_playfield()
        self.particles = []
        self.popups = []
        self.shake = 0.0
        self.flash_strength = 0.0
        self.state = PLAY
        self.sounds.set_music(True)

    def to_menu(self):
        self.state = MENU
        self.reset_demo()
        self.sounds.set_music(True)

    def queue_direction(self, d):
        last = self.pending_dirs[-1] if self.pending_dirs else self.direction
        if d != last and d != opposite(last) and len(self.pending_dirs) < 3:
            self.pending_dirs.append(d)

    def add_particles(self, px, py, color, count=14, speed=160.0, size=3.5, life=0.6):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            v = random.uniform(speed * 0.3, speed)
            self.particles.append(Particle(
                px, py,
                math.cos(angle) * v, math.sin(angle) * v,
                random.uniform(life * 0.5, life), life,
                random.uniform(size * 0.5, size), color,
            ))
        if len(self.particles) > 500:
            del self.particles[:len(self.particles) - 500]

    def add_popup(self, px, py, text, color, big=False):
        self.popups.append(Popup(px, py, text, 1.1, 1.1, color, big))

    def trigger_flash(self, color, strength):
        self.flash = color
        self.flash_strength = max(self.flash_strength, strength)

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            if self.score > self.save.best:
                self.save.best = self.score
            self.running = False
            self.save.save()
            return
        if event.type != pygame.KEYDOWN:
            return
        key = event.key
        if key == pygame.K_m:
            self.sounds.enabled = not self.sounds.enabled
            self.sounds.set_music(self.sounds.enabled and self.state in (MENU, PLAY))
            return
        if self.state == MENU:
            self.handle_menu_event(key)
        elif self.state == PLAY:
            if key in KEY_DIRS and not self.dying:
                self.queue_direction(KEY_DIRS[key])
            elif key in (pygame.K_p, pygame.K_ESCAPE):
                self.state = PAUSE
                self.sounds.play("ui_move")
            elif key == pygame.K_r:
                self.start_game()
        elif self.state == PAUSE:
            if key in (pygame.K_p, pygame.K_RETURN):
                self.state = PLAY
                self.sounds.play("ui_select")
            elif key == pygame.K_q or key == pygame.K_ESCAPE:
                self.to_menu()
        elif self.state == GAMEOVER:
            if key in (pygame.K_RETURN, pygame.K_r):
                self.start_game()
            elif key == pygame.K_ESCAPE or key == pygame.K_m:
                self.to_menu()

    def handle_menu_event(self, key):
        if key in (pygame.K_UP, pygame.K_w):
            self.menu_index = (self.menu_index - 1) % len(self.menu_items)
            self.sounds.play("ui_move")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.menu_index = (self.menu_index + 1) % len(self.menu_items)
            self.sounds.play("ui_move")
        elif key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d, pygame.K_RETURN):
            label, values = self.menu_items[self.menu_index]
            delta = 1
            if key in (pygame.K_LEFT, pygame.K_a):
                delta = -1
            if values:
                if label == "AUDIO":
                    self.sounds.enabled = not self.sounds.enabled
                else:
                    key = {"MODALITA": "mode", "DIFFICOLTA": "difficulty"}[label]
                    idx = values.index(getattr(self, key))
                    setattr(self, key, values[(idx + delta) % len(values)])
                    if label == "DIFFICOLTA":
                        self.move_interval = BASE_INTERVAL[self.difficulty]
                self.sounds.play("ui_move")
            elif label == "GIOCA":
                self.sounds.play("ui_select")
                self.start_game()
            elif label == "ESCI":
                self.save.save()
                self.running = False

    def menu_value(self, label, values):
        if label == "AUDIO":
            return "ON" if self.sounds.enabled else "OFF"
        if label == "MODALITA":
            return self.mode
        if label == "DIFFICOLTA":
            return self.difficulty
        return values[0] if values else ""

    def update(self, dt):
        self.time += dt
        self.shake = max(0.0, self.shake - dt * 26.0)
        self.flash_strength = max(0.0, self.flash_strength - dt * 2.4)
        self.update_particles(dt)
        self.update_popups(dt)
        if self.state == MENU:
            self.update_ambient(dt)
            self.demo_timer += dt
            while self.demo_timer >= 0.085:
                self.demo_timer -= 0.085
                self.demo_step()
        elif self.state == PLAY:
            self.update_play(dt)
        elif self.state == GAMEOVER:
            self.update_ambient(dt)
        self.shown_score = lerp(self.shown_score, self.score, min(1.0, dt * 12.0))

    def update_ambient(self, dt):
        for p in self.ambient:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt
            if p.life <= 0 or p.y < -4:
                p.x = random.uniform(0, WIDTH)
                p.y = PLAY_H + 4
                p.life = p.max_life

    def update_particles(self, dt):
        alive = []
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= 0.96
            p.vy *= 0.96
            p.life -= dt
            if p.life > 0:
                alive.append(p)
        self.particles = alive

    def update_popups(self, dt):
        alive = []
        for popup in self.popups:
            popup.y -= 26.0 * dt
            popup.life -= dt
            if popup.life > 0:
                alive.append(popup)
        self.popups = alive

    def update_play(self, dt):
        if self.dying:
            self.dying_timer -= dt
            if self.dying_timer <= 0:
                self.state = GAMEOVER
                self.sounds.play("win" if self.victory else "over")
            return
        for kind in self.effects:
            if self.effects[kind] > 0:
                self.effects[kind] = max(0.0, self.effects[kind] - dt)
        if self.food is not None and self.food.golden:
            self.food.ttl -= dt
            if self.food.ttl <= 0:
                self.food = Food(self.food.pos, False, 0.0)
        if self.powerup is not None:
            self.powerup.ttl -= dt
            if self.powerup.ttl <= 0:
                self.powerup = None
        else:
            self.powerup_timer -= dt
            if self.powerup_timer <= 0:
                self.spawn_powerup()
                self.powerup_timer = random.uniform(*POWERUP_EVERY)
        slow = SLOW_FACTOR if self.effects["slow"] > 0 else 1.0
        interval = self.move_interval * slow
        self.move_timer += dt
        self.step_t = clamp(self.move_timer / interval, 0.0, 1.0)
        while self.move_timer >= interval:
            self.move_timer -= interval
            self.step()
            if self.dying or self.state != PLAY:
                break
            slow = SLOW_FACTOR if self.effects["slow"] > 0 else 1.0
            interval = self.move_interval * slow
            self.step_t = clamp(self.move_timer / interval, 0.0, 1.0)

    def step(self):
        if self.pending_dirs:
            self.direction = self.pending_dirs.pop(0)
        head = self.snake[0]
        nx = head[0] + self.direction[0]
        ny = head[1] + self.direction[1]
        ghost = self.effects["ghost"] > 0
        if ghost or self.mode == "WRAP":
            nx %= GRID_W
            ny %= GRID_H
            wall_hit = False
        else:
            wall_hit = not (0 <= nx < GRID_W and 0 <= ny < GRID_H)
        if wall_hit:
            self.kill()
            return
        new_head = (nx, ny)
        body = self.snake[:-1] if self.grow_pending == 0 else self.snake
        if not ghost and (new_head in body or new_head in self.obstacles):
            self.kill()
            return
        self.prev_snake = self.snake[:]
        self.snake.insert(0, new_head)
        if self.food is not None and new_head == self.food.pos:
            self.handle_eat()
        if self.powerup is not None and new_head == self.powerup.pos:
            self.handle_powerup()
        if self.victory:
            return
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()
        needed = GRID_W * GRID_H - len(self.obstacles)
        if len(self.snake) >= needed:
            self.win()

    def handle_eat(self):
        food = self.food
        self.apples += 1
        self.save.apples += 1
        base = GOLDEN_POINTS if food.golden else APPLE_POINTS
        self.combo = self.combo + 1 if self.time - self.last_eat <= COMBO_WINDOW else 1
        self.last_eat = self.time
        mult = min(self.combo, COMBO_MAX)
        points = base * mult * (2 if self.effects["x2"] > 0 else 1)
        self.score += points
        self.grow_pending += 2 if food.golden else 1
        px = (food.pos[0] + 0.5) * CELL
        py = (food.pos[1] + 0.5) * CELL
        color = (255, 215, 70) if food.golden else (240, 80, 90)
        self.add_particles(px, py, color, count=18 if food.golden else 12,
                           speed=190 if food.golden else 150)
        self.add_popup(px, py, f"+{points}", color)
        if mult > 1:
            self.add_popup(px, py - 16, f"COMBO x{mult}", (255, 150, 60))
        self.sounds.play("golden" if food.golden else "eat")
        self.trigger_flash(color, 0.28 if food.golden else 0.16)
        new_level = self.apples // 5 + 1
        if new_level > self.level:
            self.level = new_level
            self.move_interval = max(MIN_INTERVAL, self.move_interval * LEVEL_SPEEDUP)
            self.add_popup(WIDTH / 2, PLAY_H / 2 - 60, f"LIVELLO {self.level}", (120, 220, 255), big=True)
            self.sounds.play("level")
            self.trigger_flash((120, 220, 255), 0.2)
            if self.difficulty != "FACILE":
                self.spawn_obstacles(2)
        if food.golden:
            self.food = self.spawn_food(allow_golden=False)
        else:
            self.food = self.spawn_food(allow_golden=True)
        if self.food is None:
            self.win()

    def handle_powerup(self):
        kind = self.powerup.kind
        letter, color, label = POWERUP_INFO[kind]
        px = (self.powerup.pos[0] + 0.5) * CELL
        py = (self.powerup.pos[1] + 0.5) * CELL
        if kind == "shrink":
            if len(self.snake) > 3:
                cut = min(3, len(self.snake) - 3)
                for seg in self.snake[-cut:]:
                    self.add_particles((seg[0] + 0.5) * CELL, (seg[1] + 0.5) * CELL, color, count=5, speed=90)
                del self.snake[-cut:]
        else:
            self.effects[kind] = EFFECT_TIME[kind]
        self.add_particles(px, py, color, count=16, speed=170)
        self.add_popup(px, py - 14, label, color, big=True)
        self.sounds.play("power")
        self.trigger_flash(color, 0.25)
        self.powerup = None
        self.powerup_timer = random.uniform(*POWERUP_EVERY)

    def kill(self):
        self.dying = True
        self.dying_timer = 1.0
        self.shake = 14.0
        self.trigger_flash((255, 60, 60), 0.5)
        self.sounds.play("die")
        for i, seg in enumerate(self.snake):
            self.add_particles((seg[0] + 0.5) * CELL, (seg[1] + 0.5) * CELL,
                               rainbow(0.33 + i * 0.02), count=6, speed=130, life=0.9)
        if self.score > self.save.best:
            self.save.best = self.score
            self.new_record = True
        self.save.games += 1
        self.save.save()

    def win(self):
        self.victory = True
        if self.score > self.save.best:
            self.save.best = self.score
            self.new_record = True
        self.save.games += 1
        self.save.save()
        for i in range(60):
            self.add_particles(random.uniform(0, WIDTH), random.uniform(0, PLAY_H),
                               rainbow(random.random()), count=2, speed=220, life=1.2)
        self.state = GAMEOVER
        self.sounds.play("win")

    def render_positions(self):
        prev = self.prev_snake
        out = []
        for i, cur in enumerate(self.snake):
            p = prev[i] if i < len(prev) else prev[-1]
            if abs(cur[0] - p[0]) > 1 or abs(cur[1] - p[1]) > 1:
                out.append((float(cur[0]), float(cur[1])))
            else:
                out.append((lerp(p[0], cur[0], self.step_t), lerp(p[1], cur[1], self.step_t)))
        return out

    def snake_color(self, i, total):
        if self.combo >= 4 and self.state == PLAY:
            color = rainbow(self.time * 0.35 + i * 0.03)
        else:
            color = lerp_color((150, 255, 170), (18, 130, 85), i / max(1, total - 1))
        if self.effects["ghost"] > 0:
            color = lerp_color(color, (190, 120, 255), 0.55)
        if self.effects["slow"] > 0:
            color = lerp_color(color, (80, 220, 255), 0.3)
        if self.effects["x2"] > 0:
            color = lerp_color(color, (255, 210, 60), 0.3)
        return color

    def draw_snake(self, positions, alpha_fade=0.0):
        fade_bg = BG_COLOR if alpha_fade > 0 else None
        total = len(positions)
        for i in range(total - 1, 0, -1):
            gx, gy = positions[i]
            color = self.snake_color(i, total)
            if fade_bg is not None:
                color = lerp_color(color, fade_bg, alpha_fade)
            rect = pygame.Rect(0, 0, CELL - 2, CELL - 2)
            rect.center = ((gx + 0.5) * CELL, (gy + 0.5) * CELL)
            pygame.draw.rect(self.world, color, rect, border_radius=8)
        gx, gy = positions[0]
        color = self.snake_color(0, total)
        if fade_bg is not None:
            color = lerp_color(color, fade_bg, alpha_fade)
        rect = pygame.Rect(0, 0, CELL, CELL)
        rect.center = ((gx + 0.5) * CELL, (gy + 0.5) * CELL)
        pygame.draw.rect(self.world, color, rect, border_radius=9)
        dx, dy = self.direction
        px, py = -dy, dx
        cx, cy = rect.center
        for sign in (1, -1):
            ex = cx + dx * 4 + px * sign * 5
            ey = cy + dy * 4 + py * sign * 5
            pygame.draw.circle(self.world, (240, 250, 255), (ex, ey), 4)
            pygame.draw.circle(self.world, (15, 20, 30), (ex + dx * 1.6, ey + dy * 1.6), 2)

    def draw_food(self, food):
        px = (food.pos[0] + 0.5) * CELL
        py = (food.pos[1] + 0.5) * CELL
        if food.golden:
            if food.ttl < 2.0 and int(food.ttl * 6) % 2 == 0:
                return
            pulse = 1.0 + 0.14 * math.sin(self.time * 9.0)
            radius = CELL * 0.4 * pulse
            pygame.draw.circle(self.world, (255, 215, 70), (px, py), radius)
            pygame.draw.circle(self.world, (255, 250, 200), (px - radius * 0.3, py - radius * 0.3), radius * 0.28)
            ring = CELL * 0.55 + 3.0 * math.sin(self.time * 5.0)
            pygame.draw.circle(self.world, (255, 215, 70), (px, py), ring, 2)
        else:
            pulse = 1.0 + 0.07 * math.sin(self.time * 6.0)
            radius = CELL * 0.36 * pulse
            pygame.draw.circle(self.world, (235, 70, 85), (px, py), radius)
            pygame.draw.circle(self.world, (255, 160, 165), (px - radius * 0.32, py - radius * 0.32), radius * 0.3)
            pygame.draw.rect(self.world, (90, 190, 90), (px - 2, py - radius - 5, 4, 6), border_radius=2)

    def draw_powerup(self, powerup):
        letter, color, _ = POWERUP_INFO[powerup.kind]
        px = (powerup.pos[0] + 0.5) * CELL
        py = (powerup.pos[1] + 0.5) * CELL
        if powerup.ttl < 2.5 and int(powerup.ttl * 6) % 2 == 0:
            return
        rect = pygame.Rect(0, 0, CELL - 6, CELL - 6)
        rect.center = (px, py)
        pygame.draw.rect(self.world, color, rect, border_radius=7)
        pygame.draw.rect(self.world, (255, 255, 255), rect, 1, border_radius=7)
        ring = CELL * 0.72 + 2.5 * math.sin(self.time * 5.0)
        pygame.draw.circle(self.world, color, (px, py), ring, 1)
        text = self.fonts["tiny"].render(letter, True, (20, 24, 32))
        self.world.blit(text, text.get_rect(center=(px, py)))

    def draw_particles(self):
        for p in self.particles:
            t = clamp(p.life / p.max_life, 0.0, 1.0)
            color = lerp_color(BG_COLOR, p.color, t)
            radius = max(1, int(p.size * t))
            pygame.draw.circle(self.world, color, (p.x, p.y), radius)

    def draw_popups(self):
        for popup in self.popups:
            t = clamp(popup.life / popup.max_life, 0.0, 1.0)
            font = self.fonts["med"] if popup.big else self.fonts["small"]
            surf = font.render(popup.text, True, popup.color)
            surf.set_alpha(int(255 * min(1.0, t * 1.6)))
            self.world.blit(surf, surf.get_rect(center=(popup.x, popup.y)))

    def draw_world(self):
        self.world.blit(self.bg, (0, 0))
        for pos in self.obstacles:
            rect = pygame.Rect(pos[0] * CELL + 1, pos[1] * CELL + 1, CELL - 2, CELL - 2)
            pygame.draw.rect(self.world, OBSTACLE_COLOR, rect, border_radius=5)
            pygame.draw.rect(self.world, (120, 134, 160), rect, 1, border_radius=5)
        if self.food is not None:
            self.draw_food(self.food)
        if self.powerup is not None:
            self.draw_powerup(self.powerup)
        if self.dying:
            self.draw_snake(self.render_positions(), alpha_fade=clamp(1.0 - self.dying_timer, 0.0, 1.0))
        else:
            self.draw_snake(self.render_positions())
        self.draw_particles()
        self.draw_popups()
        self.world.blit(self.vignette, (0, 0))
        if self.flash_strength > 0:
            overlay = pygame.Surface((WIDTH, PLAY_H))
            overlay.fill(self.flash)
            overlay.set_alpha(int(150 * self.flash_strength))
            self.world.blit(overlay, (0, 0))

    def draw_hud(self):
        pygame.draw.rect(self.screen, HUD_COLOR, (0, 0, WIDTH, HUD_H))
        pygame.draw.rect(self.screen, (60, 72, 95), (0, HUD_H - 2, WIDTH, 2))
        f = self.fonts["hud"]
        self.screen.blit(f.render(f"PUNTI {int(round(self.shown_score))}", True, (235, 240, 250)), (14, 12))
        record_color = (255, 215, 70) if self.score > 0 and self.score >= self.save.best else TEXT_DIM
        self.screen.blit(f.render(f"RECORD {self.save.best}", True, record_color), (190, 12))
        self.screen.blit(f.render(f"LIV {self.level}", True, (120, 220, 255)), (360, 12))
        combo_active = self.combo > 1 and self.time - self.last_eat <= COMBO_WINDOW
        if combo_active:
            mult = min(self.combo, COMBO_MAX)
            pulse = 1.0 + 0.12 * math.sin(self.time * 10.0)
            text = self.fonts["hud"].render(f"COMBO x{mult}", True, (255, 150, 60))
            text = pygame.transform.smoothscale(text, (int(text.get_width() * pulse), int(text.get_height() * pulse)))
            self.screen.blit(text, (450, 12 - (text.get_height() - 24) // 2))
        x = WIDTH - 20
        for kind, remaining in self.effects.items():
            if remaining <= 0:
                continue
            letter, color, _ = POWERUP_INFO[kind]
            bar_w, bar_h = 64, 12
            rect = pygame.Rect(x - bar_w, 12, bar_w, bar_h)
            pygame.draw.rect(self.screen, (30, 38, 52), rect, border_radius=6)
            pygame.draw.rect(self.screen, color, (rect.x, rect.y, int(bar_w * remaining / EFFECT_TIME[kind]), bar_h), border_radius=6)
            pygame.draw.rect(self.screen, color, rect, 1, border_radius=6)
            label = self.fonts["tiny"].render(letter, True, color)
            self.screen.blit(label, label.get_rect(midbottom=(rect.centerx, rect.y - 2)))
            x -= bar_w + 12

    def draw_menu(self):
        self.draw_demo_world()
        overlay = pygame.Surface((WIDTH, PLAY_H), pygame.SRCALPHA)
        overlay.fill((8, 10, 16, 120))
        self.world.blit(overlay, (0, 0))
        self.draw_particles()
        title = "SNAKE DELUXE"
        total_w = 0
        char_surfs = []
        for idx, ch in enumerate(title):
            hue = self.time * 0.25 + idx * 0.06
            bob = math.sin(self.time * 2.2 + idx * 0.55) * 4
            surf = self.fonts["title"].render(ch, True, rainbow(hue))
            char_surfs.append((surf, bob))
            total_w += surf.get_width()
        x = (WIDTH - total_w) / 2
        for surf, bob in char_surfs:
            self.world.blit(surf, (x, 52 + bob))
            x += surf.get_width()
        subtitle = self.fonts["small"].render("la versione potenziata del classico Snake", True, TEXT_DIM)
        self.world.blit(subtitle, subtitle.get_rect(center=(WIDTH / 2, 130)))

        start_y = 200
        for idx, (label, values) in enumerate(self.menu_items):
            selected = idx == self.menu_index
            value = self.menu_value(label, values)
            y = start_y + idx * 42
            color = (255, 230, 120) if selected else TEXT_DIM
            text = f"{label}:  {value}" if values else label
            surf = self.fonts["med"].render(text, True, color)
            offset = 10 if selected else 0
            if selected:
                arrow = self.fonts["med"].render(">", True, (255, 230, 120))
                self.world.blit(arrow, (WIDTH / 2 - surf.get_width() / 2 - 34 + math.sin(self.time * 6) * 3, y))
            self.world.blit(surf, (WIDTH / 2 - surf.get_width() / 2 + offset, y))
        best = self.fonts["small"].render(f"Record: {self.save.best}   Partite: {self.save.games}   Mele totali: {self.save.apples}", True, TEXT_DIM)
        self.world.blit(best, best.get_rect(center=(WIDTH / 2, start_y + len(self.menu_items) * 42 + 24)))
        help_text = self.fonts["tiny"].render("FRECCE/WASD muovi  |  INVIO seleziona  |  <- -> cambia opzione  |  P pausa  |  M audio", True, (110, 125, 150))
        self.world.blit(help_text, help_text.get_rect(center=(WIDTH / 2, PLAY_H - 26)))

    def draw_demo_world(self):
        self.world.blit(self.bg, (0, 0))
        for i, (gx, gy) in enumerate(self.demo_snake):
            color = lerp_color((150, 255, 170), (18, 130, 85), i / max(1, len(self.demo_snake) - 1))
            rect = pygame.Rect(0, 0, CELL - 2, CELL - 2)
            rect.center = ((gx + 0.5) * CELL, (gy + 0.5) * CELL)
            pygame.draw.rect(self.world, color, rect, border_radius=8)
        px = (self.demo_food[0] + 0.5) * CELL
        py = (self.demo_food[1] + 0.5) * CELL
        pygame.draw.circle(self.world, (235, 70, 85), (px, py), CELL * 0.36)
        self.world.blit(self.vignette, (0, 0))

    def draw_pause(self):
        self.draw_world()
        overlay = pygame.Surface((WIDTH, PLAY_H), pygame.SRCALPHA)
        overlay.fill((8, 10, 16, 170))
        self.world.blit(overlay, (0, 0))
        title = self.fonts["big"].render("PAUSA", True, (235, 240, 250))
        self.world.blit(title, title.get_rect(center=(WIDTH / 2, PLAY_H / 2 - 24)))
        hint = self.fonts["small"].render("P o INVIO riprendi  |  Q menu  |  M audio", True, TEXT_DIM)
        self.world.blit(hint, hint.get_rect(center=(WIDTH / 2, PLAY_H / 2 + 24)))

    def draw_gameover(self):
        self.draw_world()
        overlay = pygame.Surface((WIDTH, PLAY_H), pygame.SRCALPHA)
        overlay.fill((8, 10, 16, 190))
        self.world.blit(overlay, (0, 0))
        panel = pygame.Rect(0, 0, 440, 330)
        panel.center = (WIDTH / 2, PLAY_H / 2)
        pygame.draw.rect(self.world, (20, 27, 40), panel, border_radius=14)
        pygame.draw.rect(self.world, (80, 95, 125), panel, 2, border_radius=14)
        if self.victory:
            title, color = "VITTORIA PERFETTA!", (255, 215, 70)
        else:
            title, color = "GAME OVER", (240, 80, 90)
        text = self.fonts["big"].render(title, True, color)
        self.world.blit(text, text.get_rect(center=(panel.centerx, panel.y + 46)))
        stats = [
            f"Punteggio: {self.score}",
            f"Record: {self.save.best}",
            f"Lunghezza: {len(self.snake)}",
            f"Livello: {self.level}    Mele: {self.apples}",
        ]
        if self.score >= 300:
            medal = "MEDAGLIA D'ORO"
        elif self.score >= 150:
            medal = "MEDAGLIA D'ARGENTO"
        elif self.score >= 50:
            medal = "MEDAGLIA DI BRONZO"
        else:
            medal = ""
        if medal:
            stats.append(medal)
        y = panel.y + 92
        for line in stats:
            surf = self.fonts["small"].render(line, True, (210, 220, 235))
            self.world.blit(surf, surf.get_rect(center=(panel.centerx, y)))
            y += 30
        if self.new_record and int(self.time * 3) % 2 == 0:
            record = self.fonts["med"].render("NUOVO RECORD!", True, (255, 215, 70))
            self.world.blit(record, record.get_rect(center=(panel.centerx, y + 6)))
        hint = self.fonts["small"].render("INVIO/R rigioca  |  ESC menu", True, TEXT_DIM)
        self.world.blit(hint, hint.get_rect(center=(panel.centerx, panel.bottom - 28)))

    def draw(self):
        self.screen.fill((8, 10, 16))
        if self.state == MENU:
            self.draw_menu()
        elif self.state == PLAY:
            self.draw_world()
        elif self.state == PAUSE:
            self.draw_pause()
        elif self.state == GAMEOVER:
            self.draw_gameover()
        if self.state != MENU:
            self.draw_hud()
        shake_x = random.uniform(-1, 1) * self.shake
        shake_y = random.uniform(-1, 1) * self.shake
        self.screen.blit(self.world, (shake_x, HUD_H + shake_y))
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS_CAP) / 1000.0, MAX_DT)
            for event in pygame.event.get():
                self.handle_event(event)
            if not self.running:
                break
            self.update(dt)
            self.draw()
        self.save.save()
        pygame.quit()


def main():
    Game().run()


if __name__ == "__main__":
    main()
