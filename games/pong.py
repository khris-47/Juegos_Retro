"""
games/pong.py

Implementación retro de Pong para el proyecto Juegos_Retro.

Uso: importar `games.pong` y llamar a `run(width, height)`.

Controles:
- Jugador: flechas Arriba/Abajo
- Menús: Arriba/Abajo para navegar, Enter para confirmar

Paleta:
- Fondo: negro (#000000)
- Paletas y texto: blanco (#FFFFFF)
- Pelota: rojo (#FF0000)

Este módulo contiene funciones y clases autocontenidas: utilidades de render,
entidades `Paddle` y `Ball`, y la función `run` que ejecuta el bucle principal.
Los comentarios describen la intención y la mecánica en tercera persona.
"""
import pygame
import random
import math
from .ui import load_font, render_text, play_music, draw_mute_button, handle_mute_event, stop_music

# Colors
COLOR_BG = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_BALL = (255, 0, 0)


def draw_text_center(surface, text, font, y, color=COLOR_WHITE):
    """Dibuja texto centrado horizontalmente en la coordenada vertical `y`.

    Parámetros:
    - surface: superficie destino de pygame.
    - text: cadena a renderizar.
    - font: objeto `pygame.font.Font` ya configurado.
    - y: coordenada vertical para centrar el texto.
    - color: color del texto (por defecto blanco).
    """
    txt = font.render(text, True, color)
    rect = txt.get_rect(center=(surface.get_width() // 2, y))
    surface.blit(txt, rect)


def clamp(value, a, b):
    """Restringe `value` al rango [a, b].

    Se usa para evitar que elementos salgan de los límites de la pantalla.
    """
    return max(a, min(b, value))


def show_choice_menu(screen, clock, title, options):
    """Muestra un menú de elección simple navegable con flechas y Enter.

    El menú utiliza las utilidades de `load_font` y `render_text` para mantener
    el estilo visual consistente con el resto del proyecto.

    Retorna el índice seleccionado o `None` si el usuario cerró la ventana o
    canceló con ESC.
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

        try:
            title_font, title_is_pixel = load_font(28)
            title_surf = render_text(title_font, title, COLOR_WHITE, title_is_pixel)
        except Exception:
            title_font = pygame.font.SysFont("consolas", 28)
            title_surf = title_font.render(title, True, COLOR_WHITE)

        screen.blit(title_surf, (screen.get_width() // 2 - title_surf.get_width() // 2, 120))

        try:
            opt_font, opt_is_pixel = load_font(20)
            for i, opt in enumerate(options):
                color = COLOR_WHITE if i != selected else (255, 165, 0)
                surf = render_text(opt_font, opt, color, opt_is_pixel)
                screen.blit(surf, (screen.get_width() // 2 - surf.get_width() // 2, 220 + i * 48))
        except Exception:
            opt_font = pygame.font.SysFont("consolas", 20)
            for i, opt in enumerate(options):
                color = COLOR_WHITE if i != selected else (255, 165, 0)
                surf = opt_font.render(opt, True, color)
                screen.blit(surf, (screen.get_width() // 2 - surf.get_width() // 2, 220 + i * 48))

        pygame.display.flip()
        clock.tick(30)


class Paddle:
    """Representa una paleta de Pong.

    Atributos:
    - x, y: posición superior izquierda en píxeles.
    - w, h: ancho y alto de la paleta.
    - speed: velocidad de desplazamiento en píxeles por frame o por tick.
    """

    def __init__(self, x, y, w, h, speed):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.speed = speed

    def rect(self):
        """Devuelve el `pygame.Rect` que ocupa la paleta (enteros).

        Este rect se usa para colisiones y dibujo.
        """
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def draw(self, surface):
        """Dibuja la paleta en la superficie dada."""
        pygame.draw.rect(surface, COLOR_WHITE, self.rect())

    def clamp_to_screen(self, height):
        """Mantiene la paleta dentro del eje vertical de la pantalla.

        Ajusta `self.y` para evitar que la paleta salga fuera de los límites.
        """
        self.y = clamp(self.y, 0, height - self.h)


class Ball:
    """Representa la pelota del juego con posición, velocidad y radio.

    La pelota mantiene una velocidad escalar (`speed`) y componentes `vx, vy`.
    """

    def __init__(self, x, y, radius, speed):
        self.x = x
        self.y = y
        self.radius = radius
        self.vx = 0
        self.vy = 0
        self.speed = speed

    def center(self):
        """Devuelve la posición central como tupla de enteros (x, y)."""
        return (int(self.x), int(self.y))

    def draw(self, surface):
        """Dibuja la pelota en la superficie dada."""
        pygame.draw.circle(surface, COLOR_BALL, self.center(), self.radius)

    def rect(self):
        """Devuelve un `pygame.Rect` que encierra la pelota para detección de colisiones."""
        return pygame.Rect(int(self.x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2)


def reset_ball(ball, direction=1, base_speed=4.0):
    """Reubica la pelota en el centro y le asigna una velocidad inicial.

    Parámetros:
    - ball: instancia de `Ball` a reiniciar.
    - direction: 1 envía la pelota a la derecha, -1 a la izquierda.
    - base_speed: velocidad escalar inicial.
    """
    ball.x = ball.init_x
    ball.y = ball.init_y
    # Ángulo aleatorio pequeño para bias horizontal (en radianes)
    angle = random.uniform(-0.4, 0.4)
    ball.speed = base_speed
    ball.vx = math.cos(angle) * ball.speed * direction
    ball.vy = math.sin(angle) * ball.speed


def run(screen_width=800, screen_height=600):
    """Ejecuta el bucle principal del juego Pong.

    El bucle bloquea hasta que el jugador decide volver al menú o salir.
    Se describen las fases: inicialización, manejo de eventos, actualización
    (IA y física), lógica de scoring y renderizado.
    """
    pygame.init()
    screen = pygame.display.set_mode((screen_width, screen_height))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 48)
    small_font = pygame.font.Font(None, 32)

    # Intentar reproducir la música de fondo del modo Pong
    try:
        play_music("assets/music/pong.mp3", loop=True)
    except Exception:
        pass

    # Configuración inicial de paletas y pelota
    paddle_w = 12
    paddle_h = 100
    player = Paddle(30, (screen_height - paddle_h) // 2, paddle_w, paddle_h, speed=6)
    ai = Paddle(screen_width - 30 - paddle_w, (screen_height - paddle_h) // 2, paddle_w, paddle_h, speed=5)

    ball_radius = 8
    ball = Ball(screen_width // 2, screen_height // 2, ball_radius, speed=4.0)
    # Atributos auxiliares para reiniciar la pelota en el centro
    ball.init_x = screen_width // 2
    ball.init_y = screen_height // 2
    reset_ball(ball, direction=random.choice([-1, 1]), base_speed=4.0)

    # Estado de puntuación, niveles y parámetros de dificultad
    score_left = 0
    score_right = 0
    winning_score = 10
    speed_increase_factor = 1.08
    max_ball_speed = 12.0
    level_checkpoint = 5
    ai_skill_multiplier = 1.0
    move_up = False
    move_down = False
    show_level_prompt = False

    running = True
    try:
        # Bucle de juego principal
        while running:
            # Mantener tasa de refresco aproximada (60 FPS)
            clock.tick(60)

            # --- Manejo de eventos ---
            for event in pygame.event.get():
                try:
                    if handle_mute_event(event):
                        continue
                except Exception:
                    pass

                if event.type == pygame.QUIT:
                    # Si se cierra la ventana, terminar inmediatamente
                    return

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        # Mostrar menú de pausa con opción de volver al menú
                        choice = show_choice_menu(screen, clock, "Pausa", ["Continuar", "Salir al menu principal"])
                        if choice is None or choice == 1:
                            return
                    elif event.key == pygame.K_UP:
                        move_up = True
                    elif event.key == pygame.K_DOWN:
                        move_down = True

                if event.type == pygame.KEYUP:
                    if event.key == pygame.K_UP:
                        move_up = False
                    elif event.key == pygame.K_DOWN:
                        move_down = False

            # --- Movimiento del jugador ---
            if move_up:
                player.y -= player.speed
            if move_down:
                player.y += player.speed
            player.clamp_to_screen(screen_height)

            # --- IA simple del oponente ---
            # La IA sigue la posición vertical de la pelota con multiplicador
            if ball.y < ai.y + ai.h / 2:
                ai.y -= ai.speed * ai_skill_multiplier
            elif ball.y > ai.y + ai.h / 2:
                ai.y += ai.speed * ai_skill_multiplier
            ai.clamp_to_screen(screen_height)

            # --- Actualizar física de la pelota ---
            ball.x += ball.vx
            ball.y += ball.vy

            # Rebotes en límites superior e inferior
            if ball.y - ball.radius <= 0:
                ball.y = ball.radius
                ball.vy = -ball.vy
            elif ball.y + ball.radius >= screen_height:
                ball.y = screen_height - ball.radius
                ball.vy = -ball.vy

            # --- Colisiones con paletas ---
            if ball.rect().colliderect(player.rect()):
                # La dirección de rebote depende del punto de impacto relativo
                overlap = (ball.y - (player.y + player.h / 2)) / (player.h / 2)
                angle = overlap * (math.pi / 4)
                ball.speed = min(max_ball_speed, ball.speed * speed_increase_factor)
                ball.vx = math.cos(angle) * ball.speed
                ball.vy = math.sin(angle) * ball.speed
                ball.x = player.x + player.w + ball.radius + 1

            if ball.rect().colliderect(ai.rect()):
                overlap = (ball.y - (ai.y + ai.h / 2)) / (ai.h / 2)
                angle = overlap * (math.pi / 4)
                ball.speed = min(max_ball_speed, ball.speed * speed_increase_factor)
                ball.vx = -math.cos(angle) * ball.speed
                ball.vy = math.sin(angle) * ball.speed
                ball.x = ai.x - ball.radius - 1

            # --- Puntuación y reinicio de la pelota ---
            if ball.x < 0:
                score_right += 1
                reset_ball(ball, direction=-1, base_speed=4.0)
            elif ball.x > screen_width:
                score_left += 1
                reset_ball(ball, direction=1, base_speed=4.0)

            # --- Niveles y aumento de dificultad ---
            if (score_left == level_checkpoint or score_right == level_checkpoint) and not show_level_prompt:
                choice = show_choice_menu(screen, clock, "Desea continuar al siguiente nivel?", ["Si", "No"])
                if choice is None or choice == 1:
                    return
                ai_skill_multiplier *= 1.25
                max_ball_speed = min(18.0, max_ball_speed * 1.15)
                show_level_prompt = True

            # --- Comprobar victoria ---
            if score_left >= winning_score or score_right >= winning_score:
                winner = "Jugador" if score_left > score_right else "Computadora"
                choice = show_choice_menu(screen, clock, f"{winner} gana!", ["Reintentar", "Volver al menú principal"])
                if choice is None or choice == 1:
                    return
                # Reiniciar estado de juego para nueva partida
                score_left = 0
                score_right = 0
                ai_skill_multiplier = 1.0
                max_ball_speed = 12.0
                show_level_prompt = False
                reset_ball(ball, direction=random.choice([-1, 1]), base_speed=4.0)

            # --- Renderizado ---
            screen.fill(COLOR_BG)
            left_text = font.render(str(score_left), True, COLOR_WHITE)
            right_text = font.render(str(score_right), True, COLOR_WHITE)
            screen.blit(left_text, (screen_width // 2 - 80, 16))
            screen.blit(right_text, (screen_width // 2 + 60, 16))

            # Línea central punteada
            for y in range(0, screen_height, 24):
                pygame.draw.rect(screen, COLOR_WHITE, (screen_width // 2 - 2, y + 8, 4, 12))

            # Dibujar entidades
            player.draw(screen)
            ai.draw(screen)
            ball.draw(screen)
            draw_text_center(screen, "Flechas: mover | Esc: salir", small_font, screen_height - 30)

            try:
                draw_mute_button(screen)
            except Exception:
                pass

            pygame.display.flip()
    finally:
        # Asegurar detener la música aunque ocurra una excepción
        try:
            stop_music()
        except Exception:
            pass

    return


if __name__ == '__main__':
    run()
