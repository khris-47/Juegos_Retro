"""
games package
Cada juego debería vivir en un archivo separado dentro de este paquete y exponer una
función `run()` que el menú pueda invocar.
"""

from . import menu

__all__ = ["menu"]
