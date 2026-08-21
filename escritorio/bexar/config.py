"""Configuracion central de Bexar: rutas de datos y ajustes de correo."""

from __future__ import annotations

import json
from pathlib import Path

NOMBRE_EMPRESA = "Bexar"
VERSION_APP = "1.0.0"
EXTENSION_DOCUMENTO = ".bex"

# Todas las rutas cuelgan de la carpeta del proyecto para que la app sea portable.
RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
DIRECTORIO_DATOS = RAIZ_PROYECTO / "datos"
DIRECTORIO_DOCUMENTOS = DIRECTORIO_DATOS / "documentos"
RUTA_BASE_DATOS = DIRECTORIO_DATOS / "bexar.db"
RUTA_CONFIG = DIRECTORIO_DATOS / "config.json"

CONFIG_POR_DEFECTO = {
    "smtp": {
        "servidor": "smtp.gmail.com",
        "puerto": 587,
        "usuario": "",
        "contrasena": "",
        "remitente": "",
        "usarTls": True,
    },
    "seguridad": {
        "minutosVigenciaCodigo": 10,
        "intentosMaximos": 5,
        "segundosEntreEnvios": 60,
        "longitudCodigo": 6,
    },
}


def prepararDirectorios() -> None:
    """Crea las carpetas de datos si todavia no existen."""
    DIRECTORIO_DATOS.mkdir(parents=True, exist_ok=True)
    DIRECTORIO_DOCUMENTOS.mkdir(parents=True, exist_ok=True)


def _fusionar(base: dict, encima: dict) -> dict:
    """Fusiona recursivamente para que un config viejo no pierda claves nuevas."""
    resultado = dict(base)
    for clave, valor in encima.items():
        if isinstance(valor, dict) and isinstance(resultado.get(clave), dict):
            resultado[clave] = _fusionar(resultado[clave], valor)
        else:
            resultado[clave] = valor
    return resultado


def cargarConfig() -> dict:
    """Lee config.json; si falta o esta corrupto devuelve los valores por defecto."""
    prepararDirectorios()
    if not RUTA_CONFIG.exists():
        guardarConfig(CONFIG_POR_DEFECTO)
        return dict(CONFIG_POR_DEFECTO)
    try:
        with RUTA_CONFIG.open("r", encoding="utf-8") as archivo:
            return _fusionar(CONFIG_POR_DEFECTO, json.load(archivo))
    except (OSError, json.JSONDecodeError) as error:
        print(f"[Bexar] config.json ilegible ({error}); se usan valores por defecto.")
        return dict(CONFIG_POR_DEFECTO)


def guardarConfig(config: dict) -> None:
    """Persiste la configuracion en disco con formato legible."""
    prepararDirectorios()
    try:
        with RUTA_CONFIG.open("w", encoding="utf-8") as archivo:
            json.dump(config, archivo, indent=2, ensure_ascii=False)
    except OSError as error:
        raise RuntimeError(f"No se pudo guardar la configuracion: {error}") from error


def correoConfigurado(config: dict) -> bool:
    """Indica si hay credenciales SMTP suficientes para enviar codigos reales."""
    smtp = config.get("smtp", {})
    return bool(smtp.get("servidor") and smtp.get("usuario") and smtp.get("contrasena"))
