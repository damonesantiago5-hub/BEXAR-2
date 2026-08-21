"""Primitivas de seguridad: hashing de contrasenas, codigos de acceso y validaciones."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from datetime import date, datetime, timezone

# PBKDF2 es parte de la libreria estandar: sin dependencias externas y suficientemente solido.
ALGORITMO = "pbkdf2_sha256"
ITERACIONES_CONTRASENA = 200_000
ITERACIONES_CODIGO = 100_000
TAMANO_SAL = 16

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def _codificar(datos: bytes) -> str:
    return base64.b64encode(datos).decode("ascii")


def _decodificar(texto: str) -> bytes:
    return base64.b64decode(texto.encode("ascii"))


def hashearContrasena(contrasena: str) -> str:
    """Devuelve el hash de una contrasena en formato algoritmo$iteraciones$sal$hash."""
    sal = secrets.token_bytes(TAMANO_SAL)
    derivado = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, ITERACIONES_CONTRASENA)
    return f"{ALGORITMO}${ITERACIONES_CONTRASENA}${_codificar(sal)}${_codificar(derivado)}"


def verificarContrasena(contrasena: str, hashGuardado: str) -> bool:
    """Compara en tiempo constante una contrasena contra su hash almacenado."""
    try:
        algoritmo, iteraciones, salTexto, hashTexto = hashGuardado.split("$")
        if algoritmo != ALGORITMO:
            return False
        derivado = hashlib.pbkdf2_hmac(
            "sha256", contrasena.encode("utf-8"), _decodificar(salTexto), int(iteraciones)
        )
        return hmac.compare_digest(derivado, _decodificar(hashTexto))
    except (ValueError, TypeError, base64.binascii.Error):
        # Un hash malformado nunca debe validar ninguna contrasena.
        return False


def generarCodigo(longitud: int = 6) -> str:
    """Genera un codigo numerico con el generador criptografico del sistema.

    Se toma un digito por vez con secrets.randbelow(10) para evitar el sesgo
    que introduce el modulo cuando se recorta un entero grande.
    """
    return "".join(str(secrets.randbelow(10)) for _ in range(longitud))


def hashearCodigo(codigo: str) -> tuple[str, str]:
    """Devuelve (hashCodigo, sal) para no guardar nunca el codigo en claro."""
    sal = secrets.token_bytes(TAMANO_SAL)
    derivado = hashlib.pbkdf2_hmac("sha256", codigo.encode("utf-8"), sal, ITERACIONES_CODIGO)
    return _codificar(derivado), _codificar(sal)


def verificarCodigo(codigo: str, hashGuardado: str, salGuardada: str) -> bool:
    """Compara en tiempo constante el codigo ingresado contra el hash emitido."""
    try:
        derivado = hashlib.pbkdf2_hmac(
            "sha256", codigo.encode("utf-8"), _decodificar(salGuardada), ITERACIONES_CODIGO
        )
        return hmac.compare_digest(derivado, _decodificar(hashGuardado))
    except (ValueError, TypeError, base64.binascii.Error):
        return False


def normalizarCorreo(correo: str) -> str:
    """Deja el correo en minusculas y sin espacios para usarlo como identificador."""
    return correo.strip().lower()


def esCorreoValido(correo: str) -> bool:
    """Validacion basica de formato de correo electronico."""
    return bool(PATRON_CORREO.match(normalizarCorreo(correo)))


def validarContrasena(contrasena: str) -> tuple[bool, str]:
    """Exige una contrasena manejable pero no trivial: 8+ caracteres con letra y numero."""
    if len(contrasena) < 8:
        return False, "La contrasena debe tener al menos 8 caracteres."
    if not any(caracter.isalpha() for caracter in contrasena):
        return False, "La contrasena debe incluir al menos una letra."
    if not any(caracter.isdigit() for caracter in contrasena):
        return False, "La contrasena debe incluir al menos un numero."
    return True, ""


def parsearFechaNacimiento(texto: str) -> date | None:
    """Interpreta una fecha escrita como DD/MM/AAAA o AAAA-MM-DD."""
    texto = texto.strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def calcularEdad(fechaNacimiento: date, hoy: date | None = None) -> int:
    """Calcula la edad en anios cumplidos."""
    hoy = hoy or date.today()
    edad = hoy.year - fechaNacimiento.year
    # Todavia no cumplio anios este ano.
    if (hoy.month, hoy.day) < (fechaNacimiento.month, fechaNacimiento.day):
        edad -= 1
    return edad


def ahoraUtc() -> datetime:
    """Marca temporal con zona horaria explicita para comparar vencimientos."""
    return datetime.now(timezone.utc)
