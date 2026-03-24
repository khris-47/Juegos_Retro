"""
games/snake.py

Implementación simple de Snake con la paleta retro:
- Fondo: negro
- Serpiente: verde brillante (#00FF00)
- Comida: rojo (#FF0000)

La función principal es `run()` y no llama a `sys.exit()`; retorna al terminar.
"""
import sys
import random
import pygame
from .ui import load_font, render_text, play_music, draw_mute_button, handle_mute_event, stop_music

# Colores
COLOR_BG = (0, 0, 0)
COLOR_SNAKE = (0, 255, 0)
COLOR_FOOD = (255, 0, 0)
COLOR_TEXT = (255, 255, 255)


def draw_grid_rect(screen, pos, cell_size, color):
    x, y = pos
    rect = pygame.Rect(x * cell_size, y * cell_size, cell_size, cell_size)
    pygame.draw.rect(screen, color, rect)


def show_message(screen, text, width, height, font_size=32):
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
    pygame.init()
    cols = width // cell_size
    rows = height // cell_size
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Snake - Retro")
    clock = pygame.time.Clock()

    try:
        play_music("assets/music/snake.mp3", loop=True)
    except Exception:
        pass

    def show_pause_menu():
        options = ["Continuar", "Salir al menu principal"]
        sel = 0
        while True:
            screen.fill(COLOR_BG)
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
        free = [(x, y) for x in range(cols) for y in range(rows) if (x, y) not in snake_ref]
        if not free:
            return None
        return random.choice(free)

    def reset_game():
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
    running = True
    game_over = False

    try:
        while running:
            now = pygame.time.get_ticks()

            for event in pygame.event.get():
                try:
                    if handle_mute_event(event):
                        continue
                except Exception:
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
                                screen.fill(COLOR_BG)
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

            screen.fill(COLOR_BG)
            draw_grid_rect(screen, food, cell_size, COLOR_FOOD)
            for i, seg in enumerate(snake):
                draw_grid_rect(screen, seg, cell_size, COLOR_SNAKE)
                if i == 0:
                    draw_eyes(screen, seg, cell_size, direction)

            try:
                font_hud, hud_is_pixel = load_font(18)
                score_surf = render_text(font_hud, f"Score: {score}", COLOR_TEXT, hud_is_pixel, scale=1)
                screen.blit(score_surf, (8, 8))
            except Exception:
                font = pygame.font.SysFont("consolas", 18)
                score_surf = font.render(f"Score: {score}", True, COLOR_TEXT)
                screen.blit(score_surf, (8, 8))

            try:
                draw_mute_button(screen)
            except Exception:
                pass

            if game_over:
                options = ["Reintentar", "Volver al menu"]
                selected = 0
                choosing = True
                while choosing:
                    screen.fill(COLOR_BG)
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
        try:
            stop_music()
        except Exception:
            pass
    return


if __name__ == "__main__":
    run()
