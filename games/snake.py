"""
games/snake.py

Implementación del juego Snake con estilo retro.

Descripción general (tercera persona):
- Presenta una serpiente que crece al comer manzanas.
- La partida termina si la serpiente choca contra los bordes o contra sí misma.
- Contiene utilidades para cargar sprites, rotarlos y dibujar celdas centradas.
- El módulo expone `run()` como punto de entrada para ejecutar una partida y
    regresar al menú sin llamar a `sys.exit()`.

Convenciones y decisiones de diseño:
- Paleta simple: fondo negro, serpiente verde, comida roja y texto blanco.
- Si faltan recursos gráficos o la carga falla, el juego degrada gráficamente
    (usa rectángulos en vez de sprites) para evitar excepciones en tiempo de
    ejecución.
- Las funciones y bloques críticos están documentados en detalle para facilitar
    mantenimiento y traducción del código.
"""
import sys
import random
import pygame
from .ui import load_font, render_text, play_music, draw_mute_button, handle_mute_event, stop_music, get_mute_button_rect, resource_path

# Colores
COLOR_BG = (0, 0, 0)
COLOR_SNAKE = (0, 255, 0)
COLOR_FOOD = (255, 0, 0)
COLOR_TEXT = (255, 255, 255)
SNAKE_SPRITE_SCALE = 1.35
SNAKE_SPRITES_DIR = "assets/sprites/Snake"


def draw_grid_rect(screen, pos, cell_size, color):
    """Dibuja un rectángulo de celda en coordenadas de cuadrícula.

    Parámetros:
    - screen: superficie de Pygame donde dibujar.
    - pos: tupla (x, y) en coordenadas de celda.
    - cell_size: tamaño en píxeles de una celda cuadrada.
    - color: color RGB del rectángulo.

    Esta función convierte coordenadas de cuadrícula a píxeles y dibuja un
    rectángulo del tamaño de la celda. Se usa como fallback cuando no hay
    sprites disponibles.
    """
    x, y = pos
    rect = pygame.Rect(x * cell_size, y * cell_size, cell_size, cell_size)
    pygame.draw.rect(screen, color, rect)


def trim_transparent(surf):
    """Recorta bordes totalmente transparentes de una superficie.

    Retorna una nueva superficie que contiene únicamente el área no
    transparente del sprite original. Si ocurre algún error durante el
    procesamiento (por ejemplo formatos inesperados), retorna la superficie
    original sin modificar.
    """
    try:
        mask = pygame.mask.from_surface(surf)
        rects = mask.get_bounding_rects()
        if rects:
            rect = rects[0]
            trimmed = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            trimmed.blit(surf, (0, 0), rect)
            return trimmed
    except Exception:
        # Si la operación de máscara falla por cualquier motivo, no abortar
        # el juego; se usa la superficie original como fallback.
        pass
    return surf


def load_scaled_sprite(path, size):
    """Carga un sprite desde `path` y lo escala a `size`.

    - Usa `resource_path` para resolver rutas tanto en entorno de desarrollo
      como en ejecutable empaquetado.
    - Intenta `smoothscale` y cae a `scale` si la primera falla.
    - Retorna `None` si no se puede cargar la imagen (archivo ausente,
      formato no admitido, etc.). El resto del código debe tolerar `None`.
    """
    try:
        sprite = pygame.image.load(resource_path(path)).convert_alpha()
        sprite = trim_transparent(sprite)
        try:
            return pygame.transform.smoothscale(sprite, size)
        except Exception:
            return pygame.transform.scale(sprite, size)
    except Exception:
        return None


def rotate_sprite(sprite, angle):
    """Rota un sprite en sentido horario `angle` grados.

    Si `sprite` es None, retorna None para que el llamador pueda usar un
    fallback. Si la rotación falla por cualquier motivo, retorna el sprite
    original sin rotar (evita excepciones en tiempo de ejecución).
    """
    if sprite is None:
        return None
    try:
        return pygame.transform.rotate(sprite, angle)
    except Exception:
        return sprite


def draw_cell_sprite(screen, sprite, pos, cell_size):
    """Dibuja un sprite centrado dentro de la celda indicada.

    - `pos` está en coordenadas de celda (no píxeles).
    - Centra el sprite dentro de la celda para soportar sprites más pequeños
      o más grandes que `cell_size`.
    - Retorna True si se dibujó el sprite, False en caso de `None`.
    """
    if sprite is None:
        return False
    x, y = pos
    width, height = sprite.get_size()
    draw_x = x * cell_size + (cell_size - width) // 2
    draw_y = y * cell_size + (cell_size - height) // 2
    screen.blit(sprite, (draw_x, draw_y))
    return True


def direction_between(a, b):
    """Calcula la dirección vectorial simple entre dos celdas.

    Retorna una tupla (dx, dy) con valores -1, 0 o 1 que indican la
    dirección desde `a` hacia `b` en términos de celdas.
    """
    return b[0] - a[0], b[1] - a[1]


def get_head_angle(head, neck):
    mapping = {
        (0, 1): 0,
        (1, 0): 90,
        (0, -1): 180,
        (-1, 0): -90,
    }
    # La orientación de la cabeza se calcula usando la dirección desde el
    # segmento del cuello hacia la cabeza para que el sprite apunte en la
    # dirección de movimiento.
    return mapping.get(direction_between(neck, head), 0)


def get_tail_angle(tail, prev_seg):
    mapping = {
        (0, 1): 0,
        (1, 0): 90,
        (0, -1): 180,
        (-1, 0): -90,
    }
    # Análogo a `get_head_angle` pero usando el segmento anterior para
    # orientar la cola correctamente.
    return mapping.get(direction_between(prev_seg, tail), 0)


def get_middle_sprite_angle(prev_seg, current_seg, next_seg):
    """Determina el sprite y la rotación a usar para un segmento "medio".

    - `prev_seg`, `current_seg`, `next_seg` son tuplas (x,y) de celdas
      contiguas en la serpiente.
    - Si las dos conexiones son verticales, se usa el sprite "middle" con
      rotación 0. Si son horizontales, se rota 90º.
    - En giros (esquinas), se selecciona el sprite de esquina adecuado
      según las direcciones entrante y saliente.
    - Se retorna una tupla (sprite_name, rotation_angle).
    """
    prev_dir = direction_between(current_seg, prev_seg)
    next_dir = direction_between(current_seg, next_seg)
    dirs = {prev_dir, next_dir}
    if dirs in ({(0, -1), (0, 1)},):
        return "middle", 0
    if dirs in ({(-1, 0), (1, 0)},):
        return "middle", 90

    # Resolver esquinas usando el conjunto de direcciones para cubrir ambos
    # órdenes (prev,next) y evitar casos de orientación errónea.
    corner_sprite_by_dirs = {
        frozenset({(0, -1), (-1, 0)}): "corner_to_right",  # arriba + izquierda
        frozenset({(0, -1), (1, 0)}): "corner_to_up",      # arriba + derecha
        frozenset({(0, 1), (-1, 0)}): "corner_to_down",    # abajo + izquierda
        frozenset({(0, 1), (1, 0)}): "corner_to_left",     # abajo + derecha
    }
    return corner_sprite_by_dirs.get(frozenset(dirs), "corner_to_right"), 0


def show_message(screen, text, width, height, font_size=32):
    """Muestra un mensaje centrado en pantalla y actualiza el buffer.

    - Intenta usar la fuente y el renderer común (`.ui`) para consistencia
      visual entre los juegos.
    - Si falla, usa una fuente de sistema como fallback.
    - `max_width` evita que líneas largas desborden la pantalla cuando se
      usan fuentes pixeladas escaladas.
    """
    # Usar la fuente globalizada si está disponible
    try:
        from .ui import load_font, render_text
        font, is_pixel = load_font(font_size)
        surf = render_text(font, text, COLOR_TEXT, is_pixel, scale=1, max_width=width - 40)
    except Exception:
        font = pygame.font.SysFont("consolas", font_size)
        surf = font.render(text, True, COLOR_TEXT)
    rect = surf.get_rect(center=(width // 2, height // 2))
    screen.blit(surf, rect)
    pygame.display.flip()


def draw_eyes(screen, head, cell_size, direction):
    """
    Dibuja dos pequeños ojos negros en la cabeza de la serpiente.
    Los ojos miran en la `direction` actual ((dx,dy)).
    """
    hx, hy = head
    # Center pixel of head
    cx = hx * cell_size + cell_size // 2
    cy = hy * cell_size + cell_size // 2

    eye_radius = max(1, cell_size // 8)
    # Offset de los ojos en función de la dirección
    dx, dy = direction
    # Base offsets
    ox = cell_size // 4
    oy = cell_size // 4

    if dx > 0:  # derecha
        e1 = (cx + ox // 2, cy - oy // 2)
        e2 = (cx + ox // 2, cy + oy // 2)
    elif dx < 0:  # izquierda
        e1 = (cx - ox // 2, cy - oy // 2)
        e2 = (cx - ox // 2, cy + oy // 2)
    elif dy < 0:  # arriba
        e1 = (cx - ox // 2, cy - oy // 2)
        e2 = (cx + ox // 2, cy - oy // 2)
    else:  # abajo
        e1 = (cx - ox // 2, cy + oy // 2)
        e2 = (cx + ox // 2, cy + oy // 2)

    # Ojos negros para mayor contraste sobre cuerpo verde
    pygame.draw.circle(screen, (0, 0, 0), e1, eye_radius)
    pygame.draw.circle(screen, (0, 0, 0), e2, eye_radius)


def run(width=640, height=480, cell_size=20):
    """
    Ejecuta una partida de Snake. Al terminar, retorna al menú.
    Mecánicas:
    - La serpiente crece al comer comida.
    - Game over si choca contra bordes o contra sí misma.
    - Muestra "Game Over" en blanco y vuelve al menú cuando el jugador presiona una tecla.
    """
    # Inicialización y variables de estado principales:
    # - `cols`, `rows`: dimensiones del tablero en celdas.
    # - `clock`: control del framerate para lógica y dibujo.
    # - `background_img`: sprite de fondo opcional (degradado/fallback a color).
    # - La música del juego se intenta reproducir; la ausencia de archivo
    #   se tolera y no causa excepción.
    pygame.init()
    cols = width // cell_size
    rows = height // cell_size
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Snake - Retro")
    clock = pygame.time.Clock()

    background_img = load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/grass.png", (width, height))

    def draw_background():
        if background_img is not None:
            screen.blit(background_img, (0, 0))
        else:
            screen.fill(COLOR_BG)

    try:
        play_music("assets/music/snake.mp3", loop=True)
    except Exception:
        pass

    def show_pause_menu():
        options = ["Continuar", "Salir al menu principal"]
        sel = 0
        while True:
            draw_background()
            show_message(screen, "Pausa", width, height // 2, font_size=32)
            try:
                opt_font, opt_is_pixel = load_font(20)
                for idx, opt in enumerate(options):
                    color = COLOR_TEXT if idx != sel else (255, 165, 0)
                    surf = render_text(opt_font, opt, color, opt_is_pixel, scale=1, max_width=width - 40)
                    rect = surf.get_rect(center=(width // 2, height // 2 + 40 + idx * 30))
                    screen.blit(surf, rect)
            except Exception:
                font_f = pygame.font.SysFont("consolas", 20)
                for idx, opt in enumerate(options):
                    color = COLOR_TEXT if idx != sel else (255, 165, 0)
                    surf = font_f.render(opt, True, color)
                    rect = surf.get_rect(center=(width // 2, height // 2 + 40 + idx * 30))
                    screen.blit(surf, rect)

            pygame.display.flip()
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return None
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_UP:
                        sel = (sel - 1) % len(options)
                    elif ev.key == pygame.K_DOWN:
                        sel = (sel + 1) % len(options)
                    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        return sel
                    elif ev.key == pygame.K_ESCAPE:
                        return None
            clock.tick(30)

    def random_food_local(snake_ref):
        """Selecciona una celda libre al azar para colocar la comida.

        Si no quedan celdas libres (el jugador llenó todo el tablero), retorna
        None para indicar victoria.
        """
        free = [(x, y) for x in range(cols) for y in range(rows) if (x, y) not in snake_ref]
        if not free:
            return None
        return random.choice(free)

    def reset_game():
        """Inicializa y retorna el estado base de una nueva partida.

        Retorna una tupla con: (snake, direction, food, score, base_delay,
        min_delay, level_up_every, last_move, last_dir_key, direction_changed)
        """
        head = (cols // 2, rows // 2)
        snake = [head, (head[0] - 1, head[1]), (head[0] - 2, head[1])]
        direction = (1, 0)
        food = random_food_local(snake)
        score = 0
        base_delay = 150
        min_delay = 60
        level_up_every = 5
        last_move = pygame.time.get_ticks()
        last_dir_key = pygame.K_RIGHT
        direction_changed = False
        return snake, direction, food, score, base_delay, min_delay, level_up_every, last_move, last_dir_key, direction_changed

    snake, direction, food, score, base_delay, min_delay, level_up_every, last_move, last_dir_key, direction_changed = reset_game()
    # Cargar sprites del juego como recursos opcionales. Si la carga falla,
    # las funciones de dibujo usarán formas básicas (rectángulos) como
    # fallback para seguir siendo robustas.
    apple_img = load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/sprite_apple.png", (max(1, cell_size - 2), max(1, cell_size - 2)))
    # Dimensionar sprites de la serpiente ligeramente por encima del tamaño
    # de celda para obtener una apariencia más gruesa cuando sea apropiado.
    snake_sprite_size = max(cell_size, int(cell_size * SNAKE_SPRITE_SCALE))
    snake_sprites = {
        "head": load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/Snake_head.png", (snake_sprite_size, snake_sprite_size)),
        "middle": load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/Snake_middle.png", (snake_sprite_size, snake_sprite_size)),
        "corner_to_up": load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/Snake_corner_to_up.png", (snake_sprite_size, snake_sprite_size)),
        "corner_to_right": load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/Snake_corner_to_right.png", (snake_sprite_size, snake_sprite_size)),
        "corner_to_down": load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/Snake_corner_to_down.png", (snake_sprite_size, snake_sprite_size)),
        "corner_to_left": load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/Snake_corner_to_left.png", (snake_sprite_size, snake_sprite_size)),
        "tail": load_scaled_sprite(f"{SNAKE_SPRITES_DIR}/Snake_tail.png", (snake_sprite_size, snake_sprite_size)),
    }

    running = True
    game_over = False

    try:
        while running:
            now = pygame.time.get_ticks()

            # --- Eventos: manejo de inputs y del botón de mute ---
            # Se procesa primero la UI (botón mute). Si `handle_mute_event`
            # consume el evento, continuar con el siguiente.
            for event in pygame.event.get():
                try:
                    # Intentar que la UI maneje eventos relacionados (mute).
                    # Si el evento es consumido por la UI, se omite su
                    # procesamiento posterior en la lógica del juego.
                    if handle_mute_event(event):
                        continue
                except Exception:
                    # No permitir que errores en el manejador de UI
                    # detengan la partida; proceder con el resto de eventos.
                    pass

                if event.type == pygame.QUIT:
                    running = False
                    game_over = True
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        sel = show_pause_menu()
                        if sel is None or sel == 1:
                            running = False
                            game_over = False
                    if not direction_changed:
                        if event.key in (pygame.K_UP, pygame.K_w) and direction != (0, 1):
                            direction = (0, -1)
                            last_dir_key = event.key
                            direction_changed = True
                        elif event.key in (pygame.K_DOWN, pygame.K_s) and direction != (0, -1):
                            direction = (0, 1)
                            last_dir_key = event.key
                            direction_changed = True
                        elif event.key in (pygame.K_LEFT, pygame.K_a) and direction != (1, 0):
                            direction = (-1, 0)
                            last_dir_key = event.key
                            direction_changed = True
                        elif event.key in (pygame.K_RIGHT, pygame.K_d) and direction != (-1, 0):
                            direction = (1, 0)
                            last_dir_key = event.key
                            direction_changed = True

            pressed = pygame.key.get_pressed()
            hold_boost = 41
            effective_delay = base_delay
            if last_dir_key is not None and pressed[last_dir_key]:
                effective_delay = max(min_delay, base_delay - hold_boost)

            if not game_over and now - last_move >= effective_delay:
                last_move = now
                new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
                if not (0 <= new_head[0] < cols and 0 <= new_head[1] < rows):
                    game_over = True
                elif new_head in snake:
                    game_over = True
                else:
                    snake.insert(0, new_head)
                    if new_head == food:
                        score += 1
                        nf = random_food_local(snake)
                        if nf is None:
                            options_v = ["Reintentar", "Volver al menu"]
                            sel_v = 0
                            choosing_v = True
                            while choosing_v:
                                draw_background()
                                show_message(screen, "¡Victoria!", width, height // 2, font_size=32)
                                try:
                                    opt_font, opt_is_pixel = load_font(20)
                                    for idx, opt in enumerate(options_v):
                                        color = COLOR_TEXT if idx != sel_v else (255, 165, 0)
                                        surf = render_text(opt_font, opt, color, opt_is_pixel, scale=1, max_width=width - 40)
                                        rect = surf.get_rect(center=(width // 2, height // 2 + 40 + idx * 30))
                                        screen.blit(surf, rect)
                                except Exception:
                                    font = pygame.font.SysFont("consolas", 20)
                                    for idx, opt in enumerate(options_v):
                                        color = COLOR_TEXT if idx != sel_v else (255, 165, 0)
                                        surf = font.render(opt, True, color)
                                        rect = surf.get_rect(center=(width // 2, height // 2 + 40 + idx * 30))
                                        screen.blit(surf, rect)
                                pygame.display.flip()

                                for ev in pygame.event.get():
                                    if ev.type == pygame.QUIT:
                                        choosing_v = False
                                        running = False
                                        break
                                    elif ev.type == pygame.KEYDOWN:
                                        if ev.key == pygame.K_UP:
                                            sel_v = (sel_v - 1) % len(options_v)
                                        elif ev.key == pygame.K_DOWN:
                                            sel_v = (sel_v + 1) % len(options_v)
                                        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                                            if options_v[sel_v] == "Reintentar":
                                                snake, direction, food, score, base_delay, min_delay, level_up_every, last_move, last_dir_key, direction_changed = reset_game()
                                                game_over = False
                                                choosing_v = False
                                                break
                                            choosing_v = False
                                            running = False
                                            break
                                        elif ev.key == pygame.K_ESCAPE:
                                            choosing_v = False
                                            running = False
                                            break
                                clock.tick(30)
                            if not running:
                                break
                        else:
                            food = nf
                        if score % level_up_every == 0 and base_delay > min_delay:
                            base_delay = max(min_delay, base_delay - 10)
                    else:
                        snake.pop()
                direction_changed = False

            draw_background()
            # dibujar la comida: preferir sprite si está disponible
            if apple_img is not None:
                draw_cell_sprite(screen, apple_img, food, cell_size)
            else:
                draw_grid_rect(screen, food, cell_size, COLOR_FOOD)

            for i, seg in enumerate(snake):
                sprite_drawn = False
                if len(snake) == 1:
                    sprite_drawn = draw_cell_sprite(screen, rotate_sprite(snake_sprites["head"], 0), seg, cell_size)
                elif i == 0:
                    angle = get_head_angle(snake[0], snake[1])
                    sprite_drawn = draw_cell_sprite(screen, rotate_sprite(snake_sprites["head"], angle), seg, cell_size)
                elif i == len(snake) - 1:
                    angle = get_tail_angle(snake[-1], snake[-2])
                    sprite_drawn = draw_cell_sprite(screen, rotate_sprite(snake_sprites["tail"], angle), seg, cell_size)
                else:
                    sprite_name, angle = get_middle_sprite_angle(snake[i - 1], seg, snake[i + 1])
                    sprite_drawn = draw_cell_sprite(screen, rotate_sprite(snake_sprites[sprite_name], angle), seg, cell_size)

                if not sprite_drawn:
                    draw_grid_rect(screen, seg, cell_size, COLOR_SNAKE)
                    if i == 0:
                        draw_eyes(screen, seg, cell_size, direction)

            # HUD: puntuación y ubicación relativa al botón de mute
            try:
                font_hud, hud_is_pixel = load_font(18)
                score_surf = render_text(font_hud, f"Score: {score}", COLOR_TEXT, hud_is_pixel, scale=1)
                mute_rect = get_mute_button_rect()
                screen.blit(score_surf, (mute_rect.right + 10, 8))
            except Exception:
                font = pygame.font.SysFont("consolas", 18)
                score_surf = font.render(f"Score: {score}", True, COLOR_TEXT)
                mute_rect = get_mute_button_rect()
                screen.blit(score_surf, (mute_rect.right + 10, 8))

            try:
                draw_mute_button(screen)
            except Exception:
                pass

            if game_over:
                # Mostrar menú de fin de partida: el jugador puede reintentar
                # o volver al menú principal.
                options = ["Reintentar", "Volver al menu"]
                selected = 0
                choosing = True
                while choosing:
                    draw_background()
                    show_message(screen, "Game Over", width, height // 2, font_size=32)
                    try:
                        opt_font, opt_is_pixel = load_font(20)
                        for idx, opt in enumerate(options):
                            color = COLOR_TEXT if idx != selected else (255, 165, 0)
                            surf = render_text(opt_font, opt, color, opt_is_pixel, scale=1, max_width=width - 40)
                            rect = surf.get_rect(center=(width // 2, height // 2 + 40 + idx * 30))
                            screen.blit(surf, rect)
                    except Exception:
                        font = pygame.font.SysFont("consolas", 20)
                        for idx, opt in enumerate(options):
                            color = COLOR_TEXT if idx != selected else (255, 165, 0)
                            surf = font.render(opt, True, color)
                            rect = surf.get_rect(center=(width // 2, height // 2 + 40 + idx * 30))
                            screen.blit(surf, rect)
                    pygame.display.flip()

                    for ev in pygame.event.get():
                        if ev.type == pygame.QUIT:
                            choosing = False
                            running = False
                            break
                        elif ev.type == pygame.KEYDOWN:
                            if ev.key == pygame.K_UP:
                                selected = (selected - 1) % len(options)
                            elif ev.key == pygame.K_DOWN:
                                selected = (selected + 1) % len(options)
                            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                                if options[selected] == "Reintentar":
                                    snake, direction, food, score, base_delay, min_delay, level_up_every, last_move, last_dir_key, direction_changed = reset_game()
                                    game_over = False
                                    choosing = False
                                    break
                                choosing = False
                                running = False
                                break
                            elif ev.key == pygame.K_ESCAPE:
                                choosing = False
                                running = False
                                break
                    clock.tick(30)
                if not running:
                    break

            pygame.display.flip()
            clock.tick(60)
    finally:
        # Asegurar que la música del juego se detenga al salir (si se estaba
        # reproduciendo). Se ignoran errores para no romper la devolución
        # al menú en plataformas con mixer problemático.
        try:
            stop_music()
        except Exception:
            pass
    return


if __name__ == "__main__":
    run()
