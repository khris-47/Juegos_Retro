"""
games/menu.py

Menú principal retro con navegación por teclado.

Características:
- Fondo negro (#000000), texto blanco (#FFFFFF).
- Opciones: Snake, Pac-Man, Tetris, Pong, Salir.
- Navegación con flechas arriba/abajo y selección con Enter.
- Al seleccionar, imprime "Iniciando <nombre>" en la consola.

El módulo está pensado para ser modular: más adelante el menú puede importar
los módulos de cada juego y llamar a su `run()`.
"""
import sys
import random
import pygame
from .ui import load_font, render_text, play_music, draw_mute_button, handle_mute_event, stop_music

# Paleta de colores retro
COLOR_BG = (0, 0, 0)          # negro
COLOR_TEXT = (255, 255, 255)  # blanco
COLOR_HIGHLIGHT = (255, 165, 0)  # naranja para selección

# Opciones del menú
MENU_OPTIONS = ["Snake", "Pac-Man", "Tetris", "Pong", "Salir"]



# load_font and render_text moved to games/ui.py to be shared across modules


# Star and StarField: simple, modular animated background
# Each star has a position, speed and color. Stars move down (with optional
# horizontal drift) and respawn at the top when they leave the screen.
class Star:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.reset()

    def reset(self):
        # spawn at random x, y above the screen for natural appearance
        self.x = random.uniform(0, self.width)
        self.y = random.uniform(-self.height, self.height)
        # radius 1..3 px for retro look
        self.r = random.choice([1, 1, 2])
        # a little variation in speed for parallax: larger stars move faster
        base_speed = 30
        self.speed = base_speed + (self.r * random.uniform(10, 40))
        # slight horizontal drift so not all straight down
        self.dx = random.uniform(-10, 10)
        # color white or light gray
        self.color = (255, 255, 255) if random.random() < 0.8 else (200, 200, 200)

    def update(self, dt):
        # dt in seconds
        self.y += self.speed * dt
        self.x += self.dx * dt
        # wrap horizontally
        if self.x < 0:
            self.x += self.width
        elif self.x > self.width:
            self.x -= self.width
        # respawn if fallen past bottom
        if self.y - self.r > self.height:
            self.x = random.uniform(0, self.width)
            self.y = random.uniform(-50, -5)
            self.r = random.choice([1, 1, 2])
            self.speed = 30 + (self.r * random.uniform(10, 40))
            self.dx = random.uniform(-10, 10)
            self.color = (255, 255, 255) if random.random() < 0.8 else (200, 200, 200)

    def draw(self, surf):
        # draw a filled circle for the star
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.r)


class StarField:
    def __init__(self, width, height, count=80):
        self.width = width
        self.height = height
        self.stars = [Star(width, height) for _ in range(count)]

    def update(self, dt):
        for s in self.stars:
            s.update(dt)

    def draw(self, surf):
        for s in self.stars:
            s.draw(surf)


def draw_menu(screen, font, is_pixel, selected_idx):
    # NOTE: do not clear the screen here; the caller should draw the background
    # first (so the starfield remains behind the menu elements).

    # Título
    title_font, title_is_pixel = load_font(28)
    title_surf = render_text(title_font, "Juegos Retro", COLOR_TEXT, title_is_pixel)
    title_rect = title_surf.get_rect(center=(screen.get_width() // 2, 80))
    screen.blit(title_surf, title_rect)

    # Opciones
    start_y = 160
    gap = 40
    for i, option in enumerate(MENU_OPTIONS):
        color = COLOR_TEXT
        x = screen.get_width() // 2
        y = start_y + i * gap
        if i == selected_idx:
            # Rectángulo de selección retro
            text_surf = render_text(font, option, COLOR_BG, is_pixel)
            text_rect = text_surf.get_rect(center=(x, y))
            highlight_rect = pygame.Rect(0, 0, text_rect.width + 20, text_rect.height + 8)
            highlight_rect.center = text_rect.center
            pygame.draw.rect(screen, COLOR_HIGHLIGHT, highlight_rect)
            screen.blit(text_surf, text_rect)
        else:
            text_surf = render_text(font, option, color, is_pixel)
            text_rect = text_surf.get_rect(center=(x, y))
            screen.blit(text_surf, text_rect)

    # Pequeño HUD con instrucciones
    hud_font, hud_is_pixel = load_font(14)
    hud_text = "Usa Up/Down para navegar - Enter para seleccionar - Esc para salir"
    hud_surf = render_text(hud_font, hud_text, COLOR_TEXT, hud_is_pixel, max_width=screen.get_width() - 80)
    hud_rect = hud_surf.get_rect(center=(screen.get_width() // 2, screen.get_height() - 40))
    screen.blit(hud_surf, hud_rect)


def run(width=640, height=480, fps=60):
    """
    Ejecuta el menú principal.

    Por ahora, al seleccionar una opción imprime en consola "Iniciando <nombre>".
    Más adelante se puede llamar al `run()` de cada módulo de juego.
    """
    pygame.init()
    # try to load and set a window icon from assets/images/icono.jpeg
    try:
        icon_surf = pygame.image.load("assets/images/icono.jpeg")
        pygame.display.set_icon(icon_surf)
    except Exception:
        pass
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Juegos Retro - Menú")

    clock = pygame.time.Clock()
    font, is_pixel = load_font(20)

    selected = 0
    running = True
    # create starfield background; keep at least 50 stars for depth
    star_count = max(50, int((width * height) / (640 * 480) * 80))
    starfield = StarField(width, height, count=star_count)
    # start menu music
    # ensure any previous music stopped and start menu music
    try:
        stop_music()
    except Exception:
        pass
    try:
        play_music("assets/music/menu.mp3", loop=True)
    except Exception:
        pass

    while running:
        # regulate framerate and get delta time
        dt = clock.tick(fps) / 1000.0

        for event in pygame.event.get():
            # allow clicking the mute button
            try:
                if handle_mute_event(event):
                    continue
            except Exception:
                pass
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_UP:
                    selected = (selected - 1) % len(MENU_OPTIONS)
                elif event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(MENU_OPTIONS)
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    choice = MENU_OPTIONS[selected]
                    # Acción por defecto: imprimir en consola
                    print(f"Iniciando {choice}")
                    if choice == "Salir":
                        running = False
                    elif choice == "Snake":
                        # Importar e iniciar Snake. Se asume que cada juego define run().
                        try:
                            from .snake import run as run_snake
                            # stop menu music before entering the game (prevents overlap)
                            try:
                                stop_music()
                            except Exception:
                                pass
                            run_snake(width, height)
                            # when returning, ensure previous game music stopped and restart menu music
                            try:
                                stop_music()
                                play_music("assets/music/menu.mp3", loop=True)
                            except Exception:
                                pass
                        except Exception as e:
                            print("Error iniciando Snake:", e)
                    elif choice == "Pac-Man":
                        # Importar e iniciar Pac-Man
                        try:
                            from .pacman import run as run_pacman
                            try:
                                stop_music()
                            except Exception:
                                pass
                            run_pacman(width, height)
                            try:
                                stop_music()
                                play_music("assets/music/menu.mp3", loop=True)
                            except Exception:
                                pass
                        except Exception as e:
                            print("Error iniciando Pac-Man:", e)
                    elif choice == "Tetris":
                        # Importar e iniciar Tetris
                        try:
                            from .tetris import run as run_tetris
                            try:
                                stop_music()
                            except Exception:
                                pass
                            run_tetris(width, height)
                            try:
                                stop_music()
                                play_music("assets/music/menu.mp3", loop=True)
                            except Exception:
                                pass
                        except Exception as e:
                            print("Error iniciando Tetris:", e)
                    elif choice == "Pong":
                        # Importar e iniciar Pong
                        try:
                            from .pong import run as run_pong
                            try:
                                stop_music()
                            except Exception:
                                pass
                            run_pong(width, height)
                            try:
                                stop_music()
                                play_music("assets/music/menu.mp3", loop=True)
                            except Exception:
                                pass
                        except Exception as e:
                            print("Error iniciando Pong:", e)

        # draw background and starfield behind the menu
        screen.fill(COLOR_BG)
        starfield.update(dt)
        starfield.draw(screen)

        # draw mute button and menu UI on top
        try:
            draw_mute_button(screen)
        except Exception:
            pass
        draw_menu(screen, font, is_pixel, selected)

        pygame.display.flip()

    pygame.quit()
    try:
        sys.exit(0)
    except SystemExit:
        return


if __name__ == "__main__":
    run()
