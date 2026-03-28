"""
games/ui.py

Utilidades UI y audio compartido.

Este módulo centraliza funciones auxiliares usadas por el menú y por los
juegos individuales. Proporciona:

- Gestión simple de música (inicio, parada, mute global) con tolerancia a
  fallos (archivos ausentes o mixer no disponible).
- Helpers para carga y renderizado de fuentes con estilo "pixel".
- Dibujo y manejo del botón de mute situado en la esquina superior izquierda.

Notas de diseño:
- El módulo mantiene un estado global mínimo para la música: si el mezclador
  de pygame está inicializado, qué pista está cargada y el estado de mute.
- Las operaciones sobre `pygame.mixer` se envuelven en try/except para evitar
  que la ausencia de audio rompa la ejecución del juego.
"""

import os
import sys
import pygame

# Estado compartido de audio y mute
_mixer_initialized = False
_music_muted = False
_current_music = None
_MUSIC_VOLUME = 0.6  # volumen por defecto de la música (60%)

# Posición y tamaño del botón de mute en la esquina superior izquierda
_MUTE_BTN_X = 8
_MUTE_BTN_Y = 8
_MUTE_BTN_W = 42
_MUTE_BTN_H = 42

# Caché local para iconos de mute/unmute (si existen sprites)
_mute_icon_cache = {
    "size": None,
    "mute": None,
    "unmute": None,
}


def resource_path(relative_path: str) -> str:
    """
    Resuelve una ruta de recurso relativa al proyecto o al bundle de PyInstaller.

    Parámetros:
    - relative_path: ruta relativa dentro del árbol de recursos (por ejemplo
      'assets/music/menu.mp3').

    Retorna la ruta absoluta usable por pygame. Si la aplicación se empaqueta con
    PyInstaller se utiliza `sys._MEIPASS` como base; en desarrollo se usa la
    carpeta raíz del proyecto (directorio padre de este módulo).
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        # Dos niveles arriba: /games/ -> proyecto raíz
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def load_font(size: int = 20):
    """
    Intenta cargar una fuente pixelada preferida, con fallback.

    Búsqueda en orden de preferencia sobre archivos en `assets/fonts/`.
    Si se encuentra una fuente customizada, retorna `(font, True)` para indicar
    que es una fuente estilo "pixel"; si no, intenta una `SysFont` y como
    último recurso utiliza la fuente por defecto de pygame y retorna `(font, False)`.

    Retorno:
    - (pygame.font.Font, bool) : objeto fuente y flag si es pixel (True/False).
    """
    pixel_candidates = [
        "assets/fonts/BitcountGridDoubleInk.ttf",
        "assets/fonts/PressStart2P-Regular.ttf",
        "assets/fonts/04B_30__.ttf",
    ]

    for path in pixel_candidates:
        try:
            font = pygame.font.Font(resource_path(path), size)
            return font, True
        except Exception:
            # Si falla (archivo no existe o carga inválida) se sigue al siguiente
            continue

    # Sin fuentes custom, intentar fuente monoespaciada del sistema
    try:
        font = pygame.font.SysFont("consolas", size)
    except Exception:
        # Finalmente usar la fuente por defecto de pygame
        font = pygame.font.Font(None, size)
    return font, False


def render_text(font, text: str, color, is_pixel: bool, scale: int = 2, max_width: int = None):
    """
    Renderiza una superficie de texto cuidando el estilo "pixel".

    Comportamiento:
    - Si `is_pixel` es True, renderiza con `antialias=False` para conservar
      la estética nítida de fuentes pixel.
    - Si `is_pixel` es False, renderiza con antialias y luego escala por
      potencias de dos para simular un aspecto pixelado (mejor resultado visual
      que un escalado arbitrario).
    - `max_width`, si se suministra, recorta o escala la superficie resultante
      para que no exceda ese ancho.

    Retorna:
    - pygame.Surface con el texto renderizado.
    """
    if is_pixel:
        surf = font.render(text, False, color)
    else:
        surf = font.render(text, True, color)
        # Escalado por 2 repetido para mantener bordes enteros cuando sea posible
        try:
            scaled = pygame.transform.scale2x(surf)
            for _ in range(max(0, scale - 2)):
                scaled = pygame.transform.scale2x(scaled)
            surf = scaled
        except Exception:
            # Fallback a transform.scale si scale2x no está disponible o falla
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
    """
    Inicializa `pygame.mixer` una sola vez y actualiza la bandera interna.

    Esta función es segura de llamar repetidamente; si la inicialización
    falla (por ejemplo, ausencia de dispositivo de audio) deja `_mixer_initialized`
    en `False` para que el resto del código pueda degradar silenciosamente.
    """
    global _mixer_initialized
    if _mixer_initialized:
        return
    try:
        pygame.mixer.init()
        _mixer_initialized = True
    except Exception:
        _mixer_initialized = False


def play_music(path: str, loop: bool = True):
    """
    Carga y reproduce la pista de audio indicada por `path`.

    Comportamiento y garantías:
    - Si ya hay una pista cargada diferente, se detiene y se reemplaza.
    - Si el mezclador no está disponible (p. ej. `_mixer_initialized` es False),
      la función retorna sin lanzar una excepción.
    - Si el estado global de mute está activo, la pista se carga pero no suena
      (se pausa o se ajusta el volumen a 0 según disponibilidad).

    Parámetros:
    - path: ruta del archivo de música relativa al proyecto (ej. 'assets/music/menu.mp3').
    - loop: si True, la pista se reproduce en bucle.
    """
    global _current_music, _music_muted
    _ensure_mixer()
    if not _mixer_initialized:
        return

    try:
        # Si la pista actual es distinta, recargar
        if _current_music != path:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
            # Algunos backends de pygame disponen de unload(); usar si existe
            try:
                if hasattr(pygame.mixer.music, 'unload'):
                    pygame.mixer.music.unload()
            except Exception:
                pass
            try:
                pygame.mixer.music.load(resource_path(path))
                _current_music = path
            except Exception:
                # Si falla la carga (archivo no existe), limpiar estado y salir
                _current_music = None
                return

        # Ajustar volumen según estado de mute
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
            try:
                pygame.mixer.music.play(-1 if loop else 0)
            except Exception:
                pass
    except Exception:
        # En cualquier fallo inesperado, se limpia la pista actual para evitar
        # reintentos con el mismo valor defectuoso.
        _current_music = None


def stop_music():
    """
    Detiene cualquier música en reproducción y limpia el estado interno.

    Esta función es segura de llamar aunque `pygame.mixer` no esté inicializado.
    """
    global _current_music
    _ensure_mixer()
    try:
        if _mixer_initialized:
            pygame.mixer.music.stop()
    except Exception:
        pass
    _current_music = None


def set_muted(muted: bool):
    """
    Establece el estado global de mute.

    Efectos:
    - Si el mezclador está disponible, ajusta el volumen y pausa/unpause
      la reproducción según corresponda.
    - Si no lo está, se guarda el flag internamente para aplicarlo cuando
      el mezclador se inicialice.

    Retorna: nada.
    """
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
        # Silencioso por diseño: no se propagan errores de audio
        pass


def toggle_mute() -> bool:
    """
    Alterna el estado de mute y retorna el nuevo estado.

    Uso típico: llamado desde el menú o desde el evento de clic del botón.
    """
    global _music_muted
    set_muted(not _music_muted)
    return _music_muted


def is_muted() -> bool:
    """Retorna True si la música está actualmente silenciada."""
    return bool(_music_muted)


def get_mute_button_rect() -> pygame.Rect:
    """Retorna el `Rect` de la zona clicable del botón de mute.

    Este rect es útil tanto para dibujar como para detectar colisiones con el
    ratón en los handlers de eventos.
    """
    return pygame.Rect(_MUTE_BTN_X, _MUTE_BTN_Y, _MUTE_BTN_W, _MUTE_BTN_H)


def _load_mute_icons(size):
    """
    Intenta cargar sprites para el icono de mute/unmute desde `assets/sprites`.

    Si los sprites ya fueron cargados para un `size` igual se reutiliza la
    caché para evitar recargas frecuentes.

    Retorna: (mute_icon_surface|None, unmute_icon_surface|None)
    """
    if _mute_icon_cache["size"] == size and (_mute_icon_cache["mute"] is not None or _mute_icon_cache["unmute"] is not None):
        return _mute_icon_cache["mute"], _mute_icon_cache["unmute"]

    mute_icon = None
    unmute_icon = None
    inner_size = (max(1, size[0] - 4), max(1, size[1] - 4))

    try:
        mute_icon = pygame.image.load(resource_path("assets/sprites/mute.png")).convert_alpha()
        try:
            mute_icon = pygame.transform.smoothscale(mute_icon, inner_size)
        except Exception:
            mute_icon = pygame.transform.scale(mute_icon, inner_size)
    except Exception:
        mute_icon = None

    try:
        unmute_icon = pygame.image.load(resource_path("assets/sprites/unmute.png")).convert_alpha()
        try:
            unmute_icon = pygame.transform.smoothscale(unmute_icon, inner_size)
        except Exception:
            unmute_icon = pygame.transform.scale(unmute_icon, inner_size)
    except Exception:
        unmute_icon = None

    _mute_icon_cache["size"] = size
    _mute_icon_cache["mute"] = mute_icon
    _mute_icon_cache["unmute"] = unmute_icon
    return mute_icon, unmute_icon


def draw_mute_button(surface: pygame.Surface) -> pygame.Rect:
    """
    Dibuja un botón retro de mute en la esquina superior izquierda.

    Estrategia de dibujo:
    - Si existen sprites cargados (mute/unmute), los utiliza y enmarca con
      un borde blanco.
    - En ausencia de sprites, dibuja una representación vectorial:
      triángulo para el altavoz, rectángulo pequeño como caja y ondas (círculos)
      para indicar sonido. Cuando está silenciado se dibuja una diagonal roja.

    Retorna el `pygame.Rect` del botón para su uso en detección de eventos.
    """
    rect = get_mute_button_rect()
    mute_icon, unmute_icon = _load_mute_icons((rect.w, rect.h))

    # Preferir sprites si están disponibles
    chosen = mute_icon if is_muted() else unmute_icon
    if chosen is not None:
        pygame.draw.rect(surface, (0, 0, 0), rect)
        pygame.draw.rect(surface, (255, 255, 255), rect, 1)
        surface.blit(chosen, (rect.x + 2, rect.y + 2))
        return rect

    # Fallback: botón vectorial retro
    pygame.draw.rect(surface, (0, 0, 0), rect)
    pygame.draw.rect(surface, (255, 255, 255), rect, 2)

    cx = rect.x + 8
    cy = rect.y + rect.h // 2

    # Triángulo que representa el altavoz
    tri_points = [
        (rect.x + 6, rect.y + 6),
        (rect.x + 6, rect.y + rect.h - 6),
        (rect.x + 16, cy),
    ]
    pygame.draw.polygon(surface, (255, 255, 255), tri_points)

    # Caja pequeña que refuerza la forma del altavoz
    box_rect = pygame.Rect(rect.x + 4, cy - 6, 6, 12)
    pygame.draw.rect(surface, (255, 255, 255), box_rect)

    # Ondas de sonido como círculos concéntricos cuando no está silenciado
    if not is_muted():
        try:
            pygame.draw.circle(surface, (255, 255, 255), (rect.x + 22, cy), 6, 1)
            pygame.draw.circle(surface, (255, 255, 255), (rect.x + 26, cy), 10, 1)
        except Exception:
            # Si el backend no soporta el dibujo, ignorar sin fallar
            pass
    else:
        # Línea diagonal roja para indicar mute
        pygame.draw.line(surface, (255, 0, 0), (rect.x + 4, rect.y + rect.h - 4), (rect.x + rect.w - 4, rect.y + 4), 3)

    return rect


def handle_mute_event(event) -> bool:
    """
    Maneja eventos de pygame relacionados con el botón de mute.

    - Si el evento es `MOUSEBUTTONDOWN` y la posición colisiona con el rect
      del botón, alterna el estado de mute y retorna True indicando que el
      evento fue consumido.
    - En cualquier otro caso retorna False para que el flujo normal de eventos
      pueda continuar.
    """
    if event.type == pygame.MOUSEBUTTONDOWN:
        rect = get_mute_button_rect()
        if rect.collidepoint(event.pos):
            toggle_mute()
            return True
    return False
