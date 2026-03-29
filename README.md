# JUEGOS RETRO - DOCUMENTACIÓN GENERAL

## 1. Base del Proyecto

Este proyecto está construido en Python usando Pygame. La idea principal es tener un lanzador central que abre un menú retro y, desde ahí, ejecutar varios minijuegos clásicos como módulos independientes.

La arquitectura actual se basa en una separación simple:

- **main.py**: punto de entrada del proyecto.
- **games/menu.py**: menú principal para navegar entre juegos.
- **games/\*.py**: cada juego implementado como módulo independiente.
- **games/ui.py**: utilidades compartidas de interfaz, tipografía, música y botón de mute.
- **assets/**: recursos gráficos, audio y fuentes.

Cada juego sigue la misma idea general: exponer una función `run()` que inicializa su propia escena, procesa eventos, actualiza el estado del juego y dibuja cada frame.

## 2. Enfoque del Código

El código se apoya en estos principios:

- Módulos pequeños y separados por responsabilidad.
- Reutilización de utilidades comunes en `games/ui.py`.
- Fallbacks visuales cuando un sprite o recurso no existe.
- Lógica de juego separada del render cuando es posible.
- Estructura sencilla para poder seguir agregando juegos o recursos rápidamente.

Esto permite evolucionar el proyecto sin reescribir todo el sistema.

## 3. Estado Actual del Proyecto

Actualmente el proyecto ya tiene una base funcional con varios juegos dentro de la carpeta `games`. En particular:

- **Snake**: ya usa sprites para la manzana y para varias partes del cuerpo.
- **Tetris**: ya usa sprites de bloques en lugar de colores planos.

Todavía hay partes visuales y de consistencia que se pueden mejorar.

## 4. Cómo está resuelto Snake

Snake se basa en una lista de segmentos donde cada segmento ocupa una celda de la grilla. Con esa lista se resuelve:

- la posición de la cabeza
- el cuerpo intermedio
- las esquinas
- la cola
- la comida
- y las colisiones

La lógica actual decide qué sprite usar según la relación entre un segmento y sus vecinos. Ese enfoque es correcto, pero el detalle visual de las esquinas todavía necesita ajustes, porque algunos giros no quedan representados exactamente como deberían.

## 5. Siguientes Mejoras

### Mejoras Visuales Generales

- Unificar el estilo visual entre todos los juegos.
- Reemplazar más elementos dibujados con rectángulos por sprites.
- Mejorar la coherencia de tamaños entre sprites y celdas.
- Añadir fondos específicos por juego en lugar de fondos planos o genéricos.
- Revisar posición de HUD, score y botones para que no tapen información.

### Mejoras en Snake

- Mejorar las esquinas de la serpiente.
- Revisar el mapeo exacto de cada sprite corner según dirección de entrada y salida.
- Ajustar visualmente cabeza, cola y cuerpo para que conecten mejor entre sí.
- Afinar escala y alineación de sprites dentro de la grilla.
- Considerar bordes o sombras suaves para separar mejor la serpiente del fondo.

### Mejoras en Tetris

- Sustituir más UI plana por paneles o marcos con sprites.
- Añadir fondo temático para el tablero o el panel lateral.
- Mejorar la vista previa de la siguiente pieza con un panel más trabajado.
- Asignar sprites más cercanos visualmente a cada pieza cuando existan assets mejores.

### Mejoras en Otros Juegos

- Incorporar sprites en los juegos que aún usan formas simples o colores planos.
- Dar a cada juego su propio fondo, iconografía y estilo visual.
- Revisar menús y mensajes de pausa, victoria y game over para mantener una estética común.

## 6. Prioridad Sugerida de Trabajo

Orden recomendado para continuar:

1. Corregir definitivamente las esquinas de Snake.
2. Mejorar sprites y alineación general de Snake.
3. Refinar la presentación visual de Tetris.
4. Añadir sprites y fondos al resto de juegos.
5. Unificar HUD, menús y botones en todo el proyecto.

## 7. Objetivo Final

El objetivo no es solo que los juegos funcionen, sino que toda la colección tenga una presentación visual coherente, retro y cuidada.

La base técnica actual ya permite seguir avanzando en esa dirección sin rehacer la arquitectura del proyecto.
