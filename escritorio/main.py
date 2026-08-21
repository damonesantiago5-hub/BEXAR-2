"""Punto de entrada de Bexar. Ejecutar con: python main.py"""

from __future__ import annotations

import sys
from pathlib import Path

# Permite ejecutar el archivo desde cualquier carpeta sin instalar el paquete.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bexar.ui.app import ejecutar  # noqa: E402


def main() -> int:
    """Arranca la interfaz y devuelve el codigo de salida del proceso."""
    try:
        ejecutar()
    except KeyboardInterrupt:
        return 0
    except Exception as error:  # noqa: BLE001 - ultimo recorte antes de cerrar
        print(f"[Bexar] Error inesperado: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
