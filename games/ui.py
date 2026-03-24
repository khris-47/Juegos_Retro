"""
games/ui.py

Funciones de utilidad para UI: carga de fuentes pixeladas y renderizado de texto.
Estas funciones se usan globalmente por el menú y los juegos para mantener estilo
consistente.
"""
import pygame

# Music / mute shared state
_mixer_initialized = False
_music_muted = False
_current_music = None
_MUSIC_VOLUME = 0.6  # default music volume (60%)

# Button layout for mute control (top-left)
_MUTE_BTN_X = 8
_MUTE_BTN_Y = 8
_MUTE_BTN_W = 44
_MUTE_BTN_H = 28

def load_font(size=20):
    """
    Intenta cargar una fuente pixelada desde `assets/fonts/`.
    Retorna (font, is_pixel).
    """
    pixel_candidates = [
        "assets/fonts/BitcountGridDoubleInk.ttf",
        "assets/fonts/PressStart2P-Regular.ttf",
        "assets/fonts/04B_30__.ttf",
    ]

    for path in pixel_candidates:
        try:
            font = pygame.font.Font(path, size)
            return font, True
        except Exception:
            continue

    try:
        font = pygame.font.SysFont("consolas", size)
    except Exception:
        font = pygame.font.Font(None, size)
    return font, False


def render_text(font, text, color, is_pixel, scale=2, max_width=None):
    """
    Renderiza texto con la fuente dada. Si `is_pixel` es True, renderiza con
    antialias=False. Si no, renderiza y aplica un escalado entero para emular
    un estilo pixelado. `max_width` recorta o escala la superficie si excede el ancho.
    """
    if is_pixel:
        surf = font.render(text, False, color)
    else:
        surf = font.render(text, True, color)
        try:
            scaled = pygame.transform.scale2x(surf)
            for _ in range(scale - 2):
                scaled = pygame.transform.scale2x(scaled)
            surf = scaled
        except Exception:
            w, h = surf.get_size()
            surf = pygame.transform.scale(surf, (w * scale, h * scale))

    if max_width is not None:
        w, h = surf.get_size()
        if w > max_width and w > 0:
            scale_factor = max_width / w
            new_size = (max(1, int(w * scale_factor)), max(1, int(h * scale_factor)))
            try:
                surf = pygame.transform.smoothscale(surf, new_size)
            except Exception:
                surf = pygame.transform.scale(surf, new_size)

    return surf


def _ensure_mixer():
    """Initialize pygame.mixer if not already initialized."""
    global _mixer_initialized
    if _mixer_initialized:
        return
    try:
        pygame.mixer.init()
        _mixer_initialized = True
    except Exception:
        _mixer_initialized = False


def play_music(path, loop=True):
    """Load and play music at `path` using pygame.mixer.music.

    If another music is playing it will be stopped and replaced. Honor the
    global mute state: if muted, the music will be loaded but paused.
    """
    global _current_music, _music_muted
    _ensure_mixer()
    if not _mixer_initialized:
        return

    try:
        # If same music already loaded, just ensure it's playing/unpaused
        if _current_music != path:
            pygame.mixer.music.stop()
            pygame.mixer.music.unload() if hasattr(pygame.mixer.music, 'unload') else None
            pygame.mixer.music.load(path)
            _current_music = path

        # ensure volume matches mute state
        try:
            pygame.mixer.music.set_volume(_MUSIC_VOLUME if not _music_muted else 0.0)
        except Exception:
            pass

        if _music_muted:
            try:
                pygame.mixer.music.pause()
            except Exception:
                pass
        else:
            pygame.mixer.music.play(-1 if loop else 0)
    except Exception:
        # silently ignore failing to play music (missing file, etc.)
        _current_music = None


def stop_music():
    """Stop any music currently playing and clear current music state."""
    global _current_music
    _ensure_mixer()
    try:
        if _mixer_initialized:
            pygame.mixer.music.stop()
    except Exception:
        pass
    _current_music = None


def set_muted(muted: bool):
    """Set the global mute state. Pauses/unpauses mixer accordingly."""
    global _music_muted
    _ensure_mixer()
    if not _mixer_initialized:
        _music_muted = muted
        return
    try:
        _music_muted = bool(muted)
        if _music_muted:
            try:
                pygame.mixer.music.set_volume(0.0)
            except Exception:
                pass
            try:
                pygame.mixer.music.pause()
            except Exception:
                pass
        else:
            try:
                pygame.mixer.music.set_volume(_MUSIC_VOLUME)
            except Exception:
                pass
            try:
                pygame.mixer.music.unpause()
            except Exception:
                pass
    except Exception:
        pass


def toggle_mute():
    """Toggle mute and return new state."""
    global _music_muted
    set_muted(not _music_muted)
    return _music_muted


def is_muted():
    return bool(_music_muted)


def get_mute_button_rect():
    """Return the pygame.Rect for the mute button (top-left)."""
    return pygame.Rect(_MUTE_BTN_X, _MUTE_BTN_Y, _MUTE_BTN_W, _MUTE_BTN_H)


def draw_mute_button(surface):
    """Draw a simple retro mute button using shapes (no emoji/fonts).

    - Speaker: triangle pointing right.
    - Sound waves: concentric arcs when not muted.
    - Red diagonal line when muted.
    Returns the button rect.
    """
    rect = get_mute_button_rect()
    # background (same as game bg) and white border
    pygame.draw.rect(surface, (0, 0, 0), rect)
    pygame.draw.rect(surface, (255, 255, 255), rect, 2)

    cx = rect.x + 8
    cy = rect.y + rect.h // 2

    # draw speaker as a filled triangle
    tri_points = [
        (rect.x + 6, rect.y + 6),
        (rect.x + 6, rect.y + rect.h - 6),
        (rect.x + 16, cy),
    ]
    pygame.draw.polygon(surface, (255, 255, 255), tri_points)

    # draw small rectangle as speaker box
    box_rect = pygame.Rect(rect.x + 4, cy - 6, 6, 12)
    pygame.draw.rect(surface, (255, 255, 255), box_rect)

    # draw sound waves (arcs simulated with circles) when not muted
    if not is_muted():
        # three arcs as simple circles outlines
        try:
            pygame.draw.circle(surface, (255, 255, 255), (rect.x + 22, cy), 6, 1)
            pygame.draw.circle(surface, (255, 255, 255), (rect.x + 26, cy), 10, 1)
        except Exception:
            pass
    else:
        # draw diagonal red line to indicate muted
        pygame.draw.line(surface, (255, 0, 0), (rect.x + 4, rect.y + rect.h - 4), (rect.x + rect.w - 4, rect.y + 4), 3)

    return rect


def handle_mute_event(event):
    """Handle a pygame event for mute button clicks. Returns True if handled."""
    if event.type == pygame.MOUSEBUTTONDOWN:
        rect = get_mute_button_rect()
        if rect.collidepoint(event.pos):
            toggle_mute()
            return True
    return False
