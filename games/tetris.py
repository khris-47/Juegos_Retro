"""
games/tetris.py

Implementación modular de Tetris con estilo retro para el proyecto
Juegos_Retro.

Descripción (tercera persona):
- Provee la función `run()` como punto de entrada para ejecutar una partida.
- Implementa una grilla 10x20, piezas clásicas (I,O,T,S,Z,J,L), rotaciones,
    detección de colisiones, bloqueo de piezas, limpieza de líneas y progresión
    de niveles.
- Incluye menús simples navegables por teclado (arriba/abajo + Enter/Escape)
    y una interfaz lateral con siguiente pieza, puntuación y nivel.

Decisiones de diseño y robustez:
- Los sprites de bloque son opcionales; si no están disponibles, el juego
    dibuja rectángulos de colores como fallback.
- Las funciones críticas incluyen docstrings y comentarios detallados para
    facilitar mantenimiento y futuras traducciones.
"""

import random
import pygame

from .ui import load_font, render_text, play_music, draw_mute_button, handle_mute_event, stop_music, resource_path


# Resolución fija solicitada
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

# Tablero principal Tetris (10x20 de 30px)
COLS = 10
ROWS = 20
CELL_SIZE = 30
BOARD_WIDTH = COLS * CELL_SIZE
BOARD_HEIGHT = ROWS * CELL_SIZE

# Ubicación del tablero y panel lateral
BOARD_X = 170
BOARD_Y = 0
SIDE_X = BOARD_X + BOARD_WIDTH + 40
SIDE_Y = 60

# Paleta retro
COLOR_BG = (0, 0, 0)
COLOR_TEXT = (255, 255, 255)
COLOR_BORDER = (0, 191, 255)
COLOR_EMPTY = (10, 10, 10)
COLOR_HIGHLIGHT = (255, 165, 0)

PIECE_COLORS = {
    "I": (0, 255, 255),
    "O": (255, 255, 0),
    "T": (128, 0, 128),
    "S": (0, 255, 0),
    "Z": (255, 0, 0),
    "J": (0, 0, 255),
    "L": (255, 165, 0),
}

# Mapeo de colores de pieza a sprites de bloque de Tetris.
# Para la L (naranja), usamos pink como alternativa visual cercana del pack.
BLOCK_SPRITE_FILES = {
    (0, 255, 255): "cyan_block.png",
    (255, 255, 0): "yellow_block.png",
    (128, 0, 128): "purple_block.png",
    (0, 255, 0): "green_block.png",
    (255, 0, 0): "red_block.png",
    (0, 0, 255): "blue_block.png",
    (255, 165, 0): "pink_block.png",
}


# Estados de rotación de cada pieza en una matriz virtual 4x4
SHAPES = {
    "I": [
        [(0, 1), (1, 1), (2, 1), (3, 1)],
        [(2, 0), (2, 1), (2, 2), (2, 3)],
    ],
    "O": [
        [(1, 1), (2, 1), (1, 2), (2, 2)],
    ],
    "T": [
        [(1, 1), (0, 2), (1, 2), (2, 2)],
        [(1, 1), (1, 2), (2, 2), (1, 3)],
        [(0, 2), (1, 2), (2, 2), (1, 3)],
        [(1, 1), (0, 2), (1, 2), (1, 3)],
    ],
    "S": [
        [(1, 1), (2, 1), (0, 2), (1, 2)],
        [(1, 1), (1, 2), (2, 2), (2, 3)],
    ],
    "Z": [
        [(0, 1), (1, 1), (1, 2), (2, 2)],
        [(2, 1), (1, 2), (2, 2), (1, 3)],
    ],
    "J": [
        [(0, 1), (0, 2), (1, 2), (2, 2)],
        [(1, 1), (2, 1), (1, 2), (1, 3)],
        [(0, 2), (1, 2), (2, 2), (2, 3)],
        [(1, 1), (1, 2), (0, 3), (1, 3)],
    ],
    "L": [
        [(2, 1), (0, 2), (1, 2), (2, 2)],
        [(1, 1), (1, 2), (1, 3), (2, 3)],
        [(0, 2), (1, 2), (2, 2), (0, 3)],
        [(0, 1), (1, 1), (1, 2), (1, 3)],
    ],
}


def create_board():
    """Crea y retorna el tablero vacío.

    El tablero se representa como una lista de filas, cada fila es una lista
    de `COLS` elementos. Las celdas vacías contienen `None`, y cuando una
    pieza queda bloqueada, la celda contendrá un valor de color RGB.
    """
    return [[None for _ in range(COLS)] for _ in range(ROWS)]


def new_piece(kind=None):
        """Genera y retorna una nueva pieza en la posición de spawn.

        - `kind`: opcional; si no se especifica, se elige aleatoriamente entre
            los tipos definidos en `SHAPES`.
        - La pieza se devuelve como un diccionario con claves `kind`, `rot`,
            `x`, `y` y `color`.
        - `x=3` y `y=-1` posicionan la pieza ligeramente por encima de la grilla
            para permitir que las piezas entren desde arriba.
        """
        if kind is None:
                kind = random.choice(list(SHAPES.keys()))
        return {
                "kind": kind,
                "rot": 0,
                "x": 3,
                "y": -1,
                "color": PIECE_COLORS[kind],
        }


def get_piece_cells(piece, test_rot=None, dx=0, dy=0):
    """Calcula y retorna las coordenadas de celdas ocupadas por `piece`.

    - `test_rot`, `dx`, `dy` permiten calcular la posición para una
      rotación o desplazamiento hipotético sin modificar la pieza original.
    - Retorna una lista de tuplas (x, y) en coordenadas de celda absolutas.
    """
    rot = piece["rot"] if test_rot is None else test_rot
    shape = SHAPES[piece["kind"]][rot]
    cells = []
    for cx, cy in shape:
        cells.append((piece["x"] + cx + dx, piece["y"] + cy + dy))
    return cells


def is_valid_position(board, piece, test_rot=None, dx=0, dy=0):
    """Verifica si `piece` cabe en el tablero tras aplicar rotación/desplazamiento.

    - Comprueba límites horizontales y colisión con celdas ya ocupadas por
      piezas fijadas en `board`.
    - Las celdas con `y < 0` se consideran por encima de la grilla y no
      se tratan como colisión a menos que la pieza quede bloqueada tras
      hacer `lock_piece`.
    - Retorna True si la posición es totalmente válida.
    """
    for x, y in get_piece_cells(piece, test_rot=test_rot, dx=dx, dy=dy):
        if x < 0 or x >= COLS or y >= ROWS:
            return False
        if y >= 0 and board[y][x] is not None:
            return False
    return True


def lock_piece(board, piece):
    """Fija la pieza al tablero reemplazando celdas vacías por su color.

    - Si la pieza queda con alguna celda `y < 0` significa que el spawn se
      solapó con la parte superior del tablero y se considera `topped_out`.
    - Retorna `topped_out` (True si hay Game Over inmediato tras bloquear).
    """
    topped_out = False
    for x, y in get_piece_cells(piece):
        if y < 0:
            topped_out = True
            continue
        board[y][x] = piece["color"]
    return topped_out


def clear_lines(board):
        """Elimina filas completas del `board`.

        - Comprueba todas las filas y elimina las que están completamente llenas
            (sin `None`).
        - Ajusta el tablero insertando filas vacías arriba para mantener el
            número de `ROWS` constante.
        - Retorna el número de filas eliminadas, usado para calcular puntuación
            y progresión de nivel.
        """
        remaining = [row for row in board if any(cell is None for cell in row)]
        removed = ROWS - len(remaining)
        while len(remaining) < ROWS:
                remaining.insert(0, [None for _ in range(COLS)])

        for y in range(ROWS):
                board[y] = remaining[y]
        return removed


def load_block_sprites(cell_size):
    """Carga sprites de bloque para cada color y los escala a `cell_size`.

    - Retorna un diccionario `color -> Surface` o `None` si no existe el
      recurso correspondiente. Esto permite que el render continúe usando
      rectángulos cuando falten sprites.
    - Se usan `smoothscale` cuando es posible y se cae a `scale` si el
      primero falla (compatibilidad con distintos backends de SDL).
    """
    sprites = {}
    for color, filename in BLOCK_SPRITE_FILES.items():
        path = f"assets/sprites/Tetris/{filename}"
        try:
            image = pygame.image.load(resource_path(path)).convert_alpha()
            try:
                image = pygame.transform.smoothscale(image, (cell_size, cell_size))
            except Exception:
                image = pygame.transform.scale(image, (cell_size, cell_size))
            sprites[color] = image
        except Exception:
            # Si la imagen no existe o la carga falla, usar None como
            # indicador de fallback; el render lo manejará dibujando
            # rectángulos de color.
            sprites[color] = None
    return sprites


def draw_cell(screen, x, y, color, block_sprites=None):
    """Dibuja una celda del tablero en la posición (x,y).

    - Si `block_sprites` provee una surface para `color`, se blitea el
      sprite; en caso contrario se dibuja un rectángulo de color como
      fallback.
    - `x`,`y` son coordenadas en celdas; la función convierte a píxeles
      usando `BOARD_X` y `BOARD_Y`.
    """
    px = BOARD_X + x * CELL_SIZE
    py = BOARD_Y + y * CELL_SIZE
    rect = pygame.Rect(px, py, CELL_SIZE, CELL_SIZE)

    sprite = None
    if block_sprites is not None:
        sprite = block_sprites.get(color)

    if sprite is not None:
        screen.blit(sprite, (px, py))
    else:
        # Fallback simple: rectángulo plano con borde negro para contraste
        pygame.draw.rect(screen, color, rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, 1)


def draw_board(screen, board, block_sprites=None):
    """Dibuja el tablero (todas las celdas fijadas) y su borde.

    - Dibuja primero el fondo del área del tablero y luego itera las celdas
      fijadas para delegar en `draw_cell`.
    - Finalmente dibuja un borde visible alrededor del tablero.
    """
    board_rect = pygame.Rect(BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT)
    pygame.draw.rect(screen, COLOR_EMPTY, board_rect)

    for y in range(ROWS):
        for x in range(COLS):
            if board[y][x] is not None:
                draw_cell(screen, x, y, board[y][x], block_sprites=block_sprites)

    pygame.draw.rect(screen, COLOR_BORDER, board_rect, 3)


def draw_piece(screen, piece, block_sprites=None):
    """Dibuja la pieza actualmente en juego (`piece`).

    - Usa `get_piece_cells` para obtener las celdas absolutas y delega en
      `draw_cell` para cada bloque visible (y >= 0).
    """
    for x, y in get_piece_cells(piece):
        if y >= 0:
            draw_cell(screen, x, y, piece["color"], block_sprites=block_sprites)


def draw_next_piece(screen, next_piece, block_sprites=None):
    """Dibuja un panel de previsualización con la siguiente pieza.

    - Muestra el título "NEXT" y dibuja la primera rotación de la pieza
      próxima en una pequeña área de previsualización.
    - Usa sprites si están disponibles, de lo contrario dibuja celdas
      coloreadas como fallback.
    """
    panel_rect = pygame.Rect(SIDE_X - 16, SIDE_Y - 20, 220, 250)
    pygame.draw.rect(screen, (20, 20, 20), panel_rect)
    pygame.draw.rect(screen, COLOR_BORDER, panel_rect, 2)

    try:
        title_font, title_is_pixel = load_font(24)
        title_surf = render_text(title_font, "NEXT", COLOR_TEXT, title_is_pixel, scale=1)
    except Exception:
        title_font = pygame.font.Font(None, 36)
        title_surf = title_font.render("NEXT", True, COLOR_TEXT)

    screen.blit(title_surf, (SIDE_X + 60 - title_surf.get_width() // 2, SIDE_Y))

    shape = SHAPES[next_piece["kind"]][0]
    preview_offset_x = SIDE_X + 25
    preview_offset_y = SIDE_Y + 70

    for cx, cy in shape:
        px = preview_offset_x + cx * CELL_SIZE
        py = preview_offset_y + cy * CELL_SIZE
        rect = pygame.Rect(px, py, CELL_SIZE, CELL_SIZE)
        sprite = None
        if block_sprites is not None:
            sprite = block_sprites.get(next_piece["color"])

        if sprite is not None:
            screen.blit(sprite, (px, py))
        else:
            pygame.draw.rect(screen, next_piece["color"], rect)
            pygame.draw.rect(screen, (0, 0, 0), rect, 1)


def draw_hud(screen, score, lines_cleared, level):
    """Dibuja la información del HUD: puntuación, líneas y nivel.

    - Intenta usar la fuente pixelada del proyecto; si falla, usa una
      fuente por defecto del sistema como fallback.
    - Las posiciones están ancladas al panel lateral (`SIDE_X`).
    """
    try:
        font, is_pixel = load_font(18)
        score_surf = render_text(font, f"Score: {score}", COLOR_TEXT, is_pixel, scale=1)
        lines_surf = render_text(font, f"Lineas: {lines_cleared}", COLOR_TEXT, is_pixel, scale=1)
        level_surf = render_text(font, f"Nivel: {level}", COLOR_TEXT, is_pixel, scale=1)
    except Exception:
        font = pygame.font.Font(None, 28)
        score_surf = font.render(f"Score: {score}", True, COLOR_TEXT)
        lines_surf = font.render(f"Lineas: {lines_cleared}", True, COLOR_TEXT)
        level_surf = font.render(f"Nivel: {level}", True, COLOR_TEXT)

    screen.blit(score_surf, (SIDE_X, 340))
    screen.blit(lines_surf, (SIDE_X, 380))
    screen.blit(level_surf, (SIDE_X, 420))


def show_choice_menu(screen, clock, title, options):
    """Menu retro navegable: arriba/abajo + Enter.

    - Devuelve el índice de la opción seleccionada, o None si se cierra la
      ventana o se presiona Escape.
    - Usa `load_font` y `render_text` con un fallback a fuentes por defecto
      si la carga de recursos falla.
    """
    selected = 0

    while True:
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

        screen.fill(COLOR_BG)
        pygame.draw.rect(screen, COLOR_BORDER, (140, 140, 520, 300), 2)

        try:
            title_font, title_is_pixel = load_font(24)
            title_surf = render_text(title_font, title, COLOR_TEXT, title_is_pixel, scale=1, max_width=500)
            screen.blit(title_surf, (SCREEN_WIDTH // 2 - title_surf.get_width() // 2, 190))

            option_font, option_is_pixel = load_font(20)
            for i, opt in enumerate(options):
                color = COLOR_HIGHLIGHT if i == selected else COLOR_TEXT
                opt_surf = render_text(option_font, opt, color, option_is_pixel, scale=1)
                screen.blit(opt_surf, (SCREEN_WIDTH // 2 - opt_surf.get_width() // 2, 260 + i * 42))
        except Exception:
            title_font = pygame.font.Font(None, 38)
            option_font = pygame.font.Font(None, 34)
            title_surf = title_font.render(title, True, COLOR_TEXT)
            screen.blit(title_surf, (SCREEN_WIDTH // 2 - title_surf.get_width() // 2, 190))
            for i, opt in enumerate(options):
                color = COLOR_HIGHLIGHT if i == selected else COLOR_TEXT
                opt_surf = option_font.render(opt, True, color)
                screen.blit(opt_surf, (SCREEN_WIDTH // 2 - opt_surf.get_width() // 2, 260 + i * 42))

        pygame.display.flip()
        clock.tick(30)


def calculate_fall_delay(level):
        """Calcula el retraso de caída (en segundos) según el `level`.

        - Retorna un valor mínimo para evitar que la velocidad sea injugable.
        - La fórmula reduce el retraso linealmente por nivel dentro de límites
            seguros para la experiencia retro.
        """
        base = 0.60
        min_delay = 0.12
        return max(min_delay, base - (level - 1) * 0.05)


def run(width=SCREEN_WIDTH, height=SCREEN_HEIGHT):
    """Ejecuta la partida de Tetris y retorna al menú al finalizar.

    Flujo general:
    1. Inicializa Pygame, la ventana y reproduce la música del juego si está
       disponible.
    2. `reset_state()` prepara el estado inicial (tablero, pieza actual,
       siguiente pieza, puntuación, temporizadores, etc.).
    3. Bucle principal:
       - Procesa eventos (incluye UI de mute y menú de pausa).
       - Actualiza `fall_timer` y mueve la pieza hacia abajo cuando toca.
       - Si la pieza no puede bajar, se fija al tablero, se limpian líneas
         y se actualiza puntuación/nivel.
       - Dibuja tablero, pieza actual, siguiente pieza y HUD.
    4. Al salir del bucle, detiene la música en el bloque `finally`.

    La función documenta internamente los subcomponentes clave para que
    futuros mantenedores comprendan la lógica con rapidez.
    """
    width = SCREEN_WIDTH
    height = SCREEN_HEIGHT

    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Tetris - Retro")
    clock = pygame.time.Clock()

    try:
        play_music("assets/music/tetris.mp3", loop=True)
    except Exception:
        # Ignorar errores de reproducción para mantener compatibilidad
        # en plataformas donde el mixer puede no estar inicializado.
        pass

    def reset_state():
        """Prepara y retorna un estado limpio para iniciar o reiniciar la partida."""
        board_l = create_board()
        current_l = new_piece()
        next_l = new_piece()
        score_l = 0
        lines_total_l = 0
        level_l = 1
        fall_delay_l = calculate_fall_delay(level_l)
        fall_timer_l = 0.0
        return board_l, current_l, next_l, score_l, lines_total_l, level_l, fall_delay_l, fall_timer_l

    board, current_piece, next_piece, score, lines_total, level, fall_delay, fall_timer = reset_state()
    block_sprites = load_block_sprites(CELL_SIZE)
    LINES_PER_LEVEL = 6
    level_msg = None
    level_msg_timer = 0.0
    game_over = False
    running = True

    try:
        while running:
            # `dt` en segundos desde el último frame; se usa para temporizadores
            dt = clock.tick(60) / 1000.0

            # --- Eventos: UI y controles ---
            for event in pygame.event.get():
                try:
                    if handle_mute_event(event):
                        continue
                except Exception:
                    pass

                if event.type == pygame.QUIT:
                    # Propagar evento de cierre y terminar ejecución
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                    return

                if event.type == pygame.KEYDOWN:
                    # Pausa con menú; si se elige "Volver al menu principal"
                    # la función retorna al menú superior.
                    if event.key == pygame.K_ESCAPE:
                        choice = show_choice_menu(screen, clock, "Pausa", ["Continuar", "Volver al menu principal"])
                        if choice is None or choice == 1:
                            return
                        continue

                    if game_over:
                        # Ignorar controles si está en pantalla de Game Over
                        continue

                    # Movimiento y rotación de la pieza actual con validación
                    if event.key == pygame.K_LEFT:
                        if is_valid_position(board, current_piece, dx=-1):
                            current_piece["x"] -= 1
                    elif event.key == pygame.K_RIGHT:
                        if is_valid_position(board, current_piece, dx=1):
                            current_piece["x"] += 1
                    elif event.key == pygame.K_DOWN:
                        if is_valid_position(board, current_piece, dy=1):
                            current_piece["y"] += 1
                    elif event.key in (pygame.K_UP, pygame.K_x, pygame.K_w):
                        max_rot = len(SHAPES[current_piece["kind"]])
                        new_rot = (current_piece["rot"] + 1) % max_rot
                        # Prueba rotaciones y desplazamientos laterales de
                        # compensación (wall-kick simple).
                        if is_valid_position(board, current_piece, test_rot=new_rot):
                            current_piece["rot"] = new_rot
                        elif is_valid_position(board, current_piece, test_rot=new_rot, dx=-1):
                            current_piece["x"] -= 1
                            current_piece["rot"] = new_rot
                        elif is_valid_position(board, current_piece, test_rot=new_rot, dx=1):
                            current_piece["x"] += 1
                            current_piece["rot"] = new_rot
                    elif event.key == pygame.K_SPACE:
                        # Hard drop: bajar hasta colisión
                        while is_valid_position(board, current_piece, dy=1):
                            current_piece["y"] += 1

            # --- Lógica de caída basada en temporizador ---
            if not game_over:
                fall_timer += dt
                if fall_timer >= fall_delay:
                    fall_timer = 0.0
                    if is_valid_position(board, current_piece, dy=1):
                        current_piece["y"] += 1
                    else:
                        # La pieza no puede bajar: fijarla y procesar líneas
                        topped_out = lock_piece(board, current_piece)
                        cleared = clear_lines(board)

                        if cleared > 0:
                            # Puntos según cantidad de líneas limpiadas
                            line_points = {1: 100, 2: 300, 3: 500, 4: 800}
                            score += line_points.get(cleared, 0) * level
                            lines_total += cleared
                            new_level = lines_total // LINES_PER_LEVEL + 1
                            if new_level > level:
                                level = new_level
                                fall_delay = calculate_fall_delay(level)
                                level_msg = f"Nivel {level}"
                                level_msg_timer = 2.0

                        current_piece = next_piece
                        next_piece = new_piece()
                        if topped_out or not is_valid_position(board, current_piece):
                            # Si la nueva pieza no cabe -> Game Over
                            game_over = True

            # --- Dibujo de escena ---
            screen.fill(COLOR_BG)
            draw_board(screen, board, block_sprites=block_sprites)
            if not game_over:
                draw_piece(screen, current_piece, block_sprites=block_sprites)
            draw_next_piece(screen, next_piece, block_sprites=block_sprites)
            draw_hud(screen, score, lines_total, level)

            # Mensaje temporal de subida de nivel
            if level_msg_timer > 0.0 and level_msg:
                try:
                    msg_font, msg_is_pixel = load_font(28)
                    surf = render_text(msg_font, level_msg, COLOR_TEXT, msg_is_pixel, scale=1)
                except Exception:
                    msg_font = pygame.font.Font(None, 36)
                    surf = msg_font.render(level_msg, True, COLOR_TEXT)
                board_center_x = BOARD_X + BOARD_WIDTH // 2
                board_center_y = BOARD_Y + BOARD_HEIGHT // 2
                screen.blit(surf, (board_center_x - surf.get_width() // 2, board_center_y - surf.get_height() // 2))
                level_msg_timer -= dt

            # Pantalla de Game Over: permitir reintentar o volver al menú
            if game_over:
                choice = show_choice_menu(screen, clock, "Game Over", ["Reintentar", "Volver al menú principal"])
                if choice == 0:
                    board, current_piece, next_piece, score, lines_total, level, fall_delay, fall_timer = reset_state()
                    game_over = False
                    level_msg = None
                    level_msg_timer = 0.0
                else:
                    return

            try:
                draw_mute_button(screen)
            except Exception:
                pass

            pygame.display.flip()
    finally:
        # Asegurar detención de música al salir del juego
        try:
            stop_music()
        except Exception:
            pass

    return


if __name__ == "__main__":
    run()
