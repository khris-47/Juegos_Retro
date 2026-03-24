"""
main.py
Lanzador principal del proyecto "Juegos Retro".
Inicia el menú principal retro. Cada juego será un módulo en el paquete `games`
con una función `run()` que puede ser invocada desde el menú.
"""
import sys
from games import menu


def main():
    # Ejecuta el menú principal. Por ahora el menú solo imprime al seleccionar.
    menu.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print('\nSaliendo...')
        sys.exit(0)
