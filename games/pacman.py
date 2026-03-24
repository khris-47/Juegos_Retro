"""
games/pacman.py

Pac-Man retro modular para pantalla 800x600.
- Grilla fija de 20x20 px (40 columnas x 30 filas).
- Mapa jugable reducido y centrado para que no se vea tan grande.
- Mapas en matriz con '#', '.', ' ', 'P'.
- Fantasmas más difíciles (más cantidad y velocidad por nivel).
"""

import collections
import random
import pygame
from .ui import load_font, render_text, play_music, draw_mute_button, handle_mute_event, stop_music

# Pantalla y grilla global
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
CELL_SIZE = 20
GRID_COLS = SCREEN_WIDTH // CELL_SIZE  # 40
GRID_ROWS = SCREEN_HEIGHT // CELL_SIZE  # 30

# Area jugable reducida (centrada)
MAP_COLS = 30
MAP_ROWS = 22

# Paleta retro
COLOR_BG = (0, 0, 0)
COLOR_WALL = (0, 191, 255)
COLOR_DOT = (255, 255, 255)
COLOR_PACMAN = (255, 255, 0)
COLOR_GHOST = (255, 100, 100)
COLOR_TEXT = (255, 255, 255)
COLOR_HIGHLIGHT = (255, 165, 0)


DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
KEY_TO_DIR = {
    pygame.K_UP: (0, -1),
    pygame.K_DOWN: (0, 1),
    pygame.K_LEFT: (-1, 0),
    pygame.K_RIGHT: (1, 0),
}


def build_predefined_map(connector_cols):
    """Construye un mapa compacto (30x22), con más paredes que pasillos."""
    grid = [["#" for _ in range(MAP_COLS)] for _ in range(MAP_ROWS)]

    def carve(x, y, ch="."):
        if 0 <= x < MAP_COLS and 0 <= y < MAP_ROWS:
            grid[y][x] = ch

    # Perímetro interno de pasillo
    for x in range(1, MAP_COLS - 1):
        carve(x, 1)
        carve(x, MAP_ROWS - 2)
    for y in range(1, MAP_ROWS - 1):
        carve(1, y)
        carve(MAP_COLS - 2, y)

    # Corredores horizontales
    for y in (3, 6, 9, 12, 15, 18):
        for x in range(1, MAP_COLS - 1):
            carve(x, y)

    # Conectores verticales variables entre mapas
    for x in connector_cols:
        for y in range(1, MAP_ROWS - 1):
            carve(x, y)

    # Casa de fantasmas (sin puntos)
    cx = MAP_COLS // 2
    cy = MAP_ROWS // 2
    for y in range(cy - 1, cy + 2):
        for x in range(cx - 2, cx + 2):
            carve(x, y, " ")

    # Spawn de Pac-Man cerca de la parte baja
    carve(MAP_COLS // 2, MAP_ROWS - 3, "P")

    return ["".join(row) for row in grid]


MAPS = [
    build_predefined_map((4, 8, 12, 17, 22, 26)),
    build_predefined_map((3, 7, 11, 15, 19, 24, 27)),
    build_predefined_map((5, 10, 14, 18, 23, 25)),
]


class Ghost:
    """Fantasma con movimiento por tiles: siempre alineado y sin atravesar muros."""

    def __init__(self, col, row, cols, rows, speed_tiles=3.0):
        self.col = col
        self.row = row
        self.cols = cols
        self.rows = rows
        self.dir = random.choice(DIRS)
        self.target = None
        self.progress = 0.0
        self.speed = speed_tiles

    def _valid_dirs(self, walls):
        options = []
        for d in DIRS:
            nc = self.col + d[0]
            nr = self.row + d[1]
            if 0 <= nc < self.cols and 0 <= nr < self.rows and (nc, nr) not in walls:
                options.append(d)
        return options

    def _pick_direction(self, walls):
        options = self._valid_dirs(walls)
        if not options:
            self.dir = (0, 0)
            return

        reverse = (-self.dir[0], -self.dir[1])
        non_reverse = [d for d in options if d != reverse]
        self.dir = random.choice(non_reverse if non_reverse else options)

    def update(self, dt, walls):
        if self.target is None:
            self._pick_direction(walls)
            nc = self.col + self.dir[0]
            nr = self.row + self.dir[1]
            if (nc, nr) in walls or not (0 <= nc < self.cols and 0 <= nr < self.rows):
                return
            self.target = (nc, nr)
            self.progress = 0.0

        self.progress += self.speed * dt
        if self.progress >= 1.0:
            self.col, self.row = self.target
            self.target = None
            self.progress = 0.0

    def render_pos(self, offset_x, offset_y):
        if self.target is None:
            tx = float(self.col)
            ty = float(self.row)
        else:
            tx = self.col + (self.target[0] - self.col) * self.progress
            ty = self.row + (self.target[1] - self.row) * self.progress

        px = offset_x + int((tx + 0.5) * CELL_SIZE)
        py = offset_y + int((ty + 0.5) * CELL_SIZE)
        return px, py


def parse_map(map_lines):
    """Parsea mapa compacto y devuelve paredes, puntos y spawn."""
    if len(map_lines) != MAP_ROWS:
        raise ValueError("Cada mapa debe tener exactamente 22 filas")

    walls = set()
    dots = set()
    walkable = set()
    pac_start = None

    for y, line in enumerate(map_lines):
        if len(line) != MAP_COLS:
            raise ValueError("Cada fila del mapa debe tener exactamente 30 caracteres")
        for x, ch in enumerate(line):
            if ch == "#":
                walls.add((x, y))
            elif ch == ".":
                dots.add((x, y))
                walkable.add((x, y))
            elif ch == " ":
                walkable.add((x, y))
            elif ch == "P":
                walkable.add((x, y))
                pac_start = (x, y)
            else:
                raise ValueError(f"Caracter no permitido en mapa: {ch!r}")

    if pac_start is None:
        raise ValueError("El mapa debe incluir una celda 'P' para spawn de Pac-Man")

    return walls, dots, walkable, pac_start


def dots_accessible(pac_start, dots, walkable):
    """Valida que todos los puntos sean alcanzables con BFS."""
    if not dots:
        return True

    q = collections.deque([pac_start])
    seen = {pac_start}

    while q:
        x, y = q.popleft()
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if (nx, ny) in walkable and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))

    return dots.issubset(seen)


def choose_valid_map():
    """Elige aleatoriamente un mapa válido donde todos los puntos sean accesibles."""
    candidates = MAPS[:]
    random.shuffle(candidates)

    for m in candidates:
        walls, dots, walkable, pac_start = parse_map(m)
        if dots_accessible(pac_start, dots, walkable):
            return walls, dots, walkable, pac_start

    walls, dots, walkable, pac_start = parse_map(MAPS[0])
    return walls, dots, walkable, pac_start


def draw_scene(screen, walls, dots, pacman_pos, ghosts, level, offset_x, offset_y):
    screen.fill(COLOR_BG)

    for x, y in walls:
        rect = pygame.Rect(offset_x + x * CELL_SIZE, offset_y + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(screen, COLOR_WALL, rect)

    dot_r = max(1, CELL_SIZE // 8)
    for x, y in dots:
        cx = offset_x + x * CELL_SIZE + CELL_SIZE // 2
        cy = offset_y + y * CELL_SIZE + CELL_SIZE // 2
        pygame.draw.circle(screen, COLOR_DOT, (cx, cy), dot_r)

    pygame.draw.circle(screen, COLOR_PACMAN, pacman_pos, CELL_SIZE // 2 - 1)

    for g in ghosts:
        gx, gy = g.render_pos(offset_x, offset_y)
        pygame.draw.circle(screen, COLOR_GHOST, (gx, gy), CELL_SIZE // 2 - 2)

    try:
        font, is_pixel = load_font(18)
        hud = render_text(font, f"Nivel: {level}  Puntos: {len(dots)}", COLOR_TEXT, is_pixel, scale=1)
    except Exception:
        font = pygame.font.SysFont("consolas", 18)
        hud = font.render(f"Nivel: {level}  Puntos: {len(dots)}", True, COLOR_TEXT)
    screen.blit(hud, (8, 8))


def show_choice_menu(screen, clock, title, options):
    """Menu navegable con flechas + Enter. Devuelve índice o None al cerrar."""
    selected = 0

    while True:
        screen.fill(COLOR_BG)

        try:
            title_font, title_is_pixel = load_font(28)
            title_surf = render_text(title_font, title, COLOR_TEXT, title_is_pixel, scale=1, max_width=SCREEN_WIDTH - 40)
        except Exception:
            title_font = pygame.font.SysFont("consolas", 28)
            title_surf = title_font.render(title, True, COLOR_TEXT)

        screen.blit(title_surf, (SCREEN_WIDTH // 2 - title_surf.get_width() // 2, 180))

        try:
            opt_font, opt_is_pixel = load_font(20)
            for i, opt in enumerate(options):
                color = COLOR_HIGHLIGHT if i == selected else COLOR_TEXT
                surf = render_text(opt_font, opt, color, opt_is_pixel, scale=1, max_width=500)
                screen.blit(surf, (SCREEN_WIDTH // 2 - surf.get_width() // 2, 250 + i * 34))
        except Exception:
            opt_font = pygame.font.SysFont("consolas", 20)
            for i, opt in enumerate(options):
                color = COLOR_HIGHLIGHT if i == selected else COLOR_TEXT
                surf = opt_font.render(opt, True, color)
                screen.blit(surf, (SCREEN_WIDTH // 2 - surf.get_width() // 2, 250 + i * 34))

        pygame.display.flip()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return None
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_UP:
                    selected = (selected - 1) % len(options)
                elif ev.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(options)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    return selected
                elif ev.key == pygame.K_ESCAPE:
                    return None

        clock.tick(30)


def spawn_ghosts(walls, walkable, level):
    """Fantasmas desde nivel 1; más difíciles conforme sube el nivel."""
    ghost_count = min(2 + (level - 1), 6)
    base_speed = 3.6
    max_speed = 6.0
    speed = min(max_speed, base_speed + 0.45 * (level - 1))

    center_candidates = [
        (MAP_COLS // 2, MAP_ROWS // 2),
        (MAP_COLS // 2 - 1, MAP_ROWS // 2),
        (MAP_COLS // 2 + 1, MAP_ROWS // 2),
        (MAP_COLS // 2, MAP_ROWS // 2 - 1),
        (MAP_COLS // 2, MAP_ROWS // 2 + 1),
        (MAP_COLS // 2 - 2, MAP_ROWS // 2),
    ]

    free = [c for c in center_candidates if c in walkable and c not in walls]
    if len(free) < ghost_count:
        others = [c for c in walkable if c not in free]
        random.shuffle(others)
        free.extend(others)

    ghosts = []
    for i in range(min(ghost_count, len(free))):
        col, row = free[i]
        ghosts.append(Ghost(col, row, MAP_COLS, MAP_ROWS, speed_tiles=speed))

    return ghosts


def run(width=SCREEN_WIDTH, height=SCREEN_HEIGHT, cell_size=CELL_SIZE):
    """Ejecuta Pac-Man retro en 800x600 con grilla 20x20."""
    width = SCREEN_WIDTH
    height = SCREEN_HEIGHT
    cell_size = CELL_SIZE

    offset_x = (GRID_COLS - MAP_COLS) // 2 * cell_size
    offset_y = (GRID_ROWS - MAP_ROWS) // 2 * cell_size

    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Pac-Man - Retro")
    clock = pygame.time.Clock()

    try:
        play_music("assets/music/pacman.mp3", loop=True)
    except Exception:
        pass

    level = 1

    def load_level(current_level):
        walls_l, dots_l, walkable_l, pac_start_l = choose_valid_map()
        ghosts_l = spawn_ghosts(walls_l, walkable_l, current_level)
        return walls_l, dots_l, walkable_l, pac_start_l, ghosts_l

    walls, dots, walkable, pac_start, ghosts = load_level(level)

    pac_col, pac_row = pac_start
    pac_dir = (0, 0)
    queued_dir = (0, 0)
    pac_target = None
    pac_progress = 0.0
    pac_speed = 6.0

    running = True
    game_over = False

    def can_move_from(col, row, d):
        nc = col + d[0]
        nr = row + d[1]
        return 0 <= nc < MAP_COLS and 0 <= nr < MAP_ROWS and (nc, nr) not in walls

    try:
        while running:
            dt = clock.tick(60) / 1000.0

            for ev in pygame.event.get():
                try:
                    if handle_mute_event(ev):
                        continue
                except Exception:
                    pass

                if ev.type == pygame.QUIT:
                    running = False
                    break

                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        choice = show_choice_menu(screen, clock, "Pausa", ["Continuar", "Salir al menu principal"])
                        if choice is None or choice == 1:
                            running = False
                            break
                    elif ev.key in KEY_TO_DIR:
                        queued_dir = KEY_TO_DIR[ev.key]

            if not running:
                break

            if pac_target is None:
                if queued_dir != (0, 0) and can_move_from(pac_col, pac_row, queued_dir):
                    pac_dir = queued_dir
                elif pac_dir != (0, 0) and not can_move_from(pac_col, pac_row, pac_dir):
                    pac_dir = (0, 0)

                if pac_dir != (0, 0) and can_move_from(pac_col, pac_row, pac_dir):
                    pac_target = (pac_col + pac_dir[0], pac_row + pac_dir[1])
                    pac_progress = 0.0

            if pac_target is not None:
                pac_progress += pac_speed * dt
                if pac_progress >= 1.0:
                    pac_col, pac_row = pac_target
                    pac_target = None
                    pac_progress = 0.0
                    if (pac_col, pac_row) in dots:
                        dots.discard((pac_col, pac_row))

            for g in ghosts:
                g.update(dt, walls)

            if pac_target is None:
                pac_tx = float(pac_col)
                pac_ty = float(pac_row)
            else:
                pac_tx = pac_col + (pac_target[0] - pac_col) * pac_progress
                pac_ty = pac_row + (pac_target[1] - pac_row) * pac_progress

            pac_px = offset_x + int((pac_tx + 0.5) * cell_size)
            pac_py = offset_y + int((pac_ty + 0.5) * cell_size)

            for g in ghosts:
                gx, gy = g.render_pos(offset_x, offset_y)
                dx = gx - pac_px
                dy = gy - pac_py
                if dx * dx + dy * dy <= (cell_size * 0.58) ** 2:
                    game_over = True
                    break

            if not game_over and not dots:
                choice = show_choice_menu(screen, clock, "Nivel superado. Desea continuar?", ["Si", "No"])
                if choice == 0:
                    level += 1
                    walls, dots, walkable, pac_start, ghosts = load_level(level)
                    pac_col, pac_row = pac_start
                    pac_dir = (0, 0)
                    queued_dir = (0, 0)
                    pac_target = None
                    pac_progress = 0.0
                    continue
                running = False
                continue

            if game_over:
                choice = show_choice_menu(screen, clock, "Game Over", ["Reintentar", "Volver al menu principal"])
                if choice == 0:
                    walls, dots, walkable, pac_start, ghosts = load_level(level)
                    pac_col, pac_row = pac_start
                    pac_dir = (0, 0)
                    queued_dir = (0, 0)
                    pac_target = None
                    pac_progress = 0.0
                    game_over = False
                    continue
                running = False
                continue

            draw_scene(screen, walls, dots, (pac_px, pac_py), ghosts, level, offset_x, offset_y)
            try:
                draw_mute_button(screen)
            except Exception:
                pass
            pygame.display.flip()
    finally:
        try:
            stop_music()
        except Exception:
            pass

    return


if __name__ == "__main__":
    run()
