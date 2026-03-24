# Retro Games Collection (Pygame)

Proyecto minimalista en Python + Pygame que ofrece un menú retro para seleccionar juegos clásicos.

Requisitos:

- Python 3.8+
- Pygame

Instalación:

```bash
pip install -r requirements.txt
```

Ejecución:

```bash
python main.py
```

Estructura:

- main.py -> lanzador principal que abre el menú
- games/menu.py -> menú retro (navegación por teclado)
- games/ -> paquete para agregar juegos (cada uno con run())
- assets/fonts/ -> lugar para añadir una fuente pixelada opcional

Por ahora, al seleccionar un juego el menú imprimirá en consola "Iniciando <nombre>".

Fuentes pixeladas (opcional):

- Puedes añadir una fuente estilo pixel en `assets/fonts/`.
- Ejemplos comunes: `BitcountGridDoubleInk.ttf` o `PressStart2P-Regular.ttf`.
- Si colocas `assets/fonts/BitcountGridDoubleInk.ttf` el menú intentará usarla
  y renderizará con `antialias=False` para un aspecto realmente pixelado.
- Si no pones fuentes, el menú usará una fuente monospace del sistema como fallback.

Nota sobre licencias: descarga fuentes con licencia apropiada para redistribuirlas si planeas compartir el proyecto.
