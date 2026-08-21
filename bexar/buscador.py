"""Motor de busqueda de Bexar: consulta el indice FTS5 y aplica el filtro +18."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from . import db

LIMITE_POR_DEFECTO = 50
LARGO_FRAGMENTO = 220

# Pesos de bm25: el titulo manda, despues las etiquetas y por ultimo el cuerpo.
PESO_TITULO = 10.0
PESO_CONTENIDO = 1.0
PESO_ETIQUETAS = 5.0

PATRON_PALABRA = re.compile(r"[\wÀ-ɏ]+", re.UNICODE)


@dataclass(frozen=True)
class Resultado:
    """Una fila de resultados lista para mostrarse en la interfaz."""

    documentoId: int
    titulo: str
    autorCorreo: str
    etiquetas: str
    adulto: bool
    fragmento: str
    actualizadoEn: str


class ErrorBusqueda(Exception):
    """Fallo al consultar el indice, con mensaje para el usuario."""


def _extraerPalabras(termino: str) -> list[str]:
    """Separa el texto buscado en palabras utiles, descartando simbolos sueltos."""
    return PATRON_PALABRA.findall(termino.lower())


def construirConsultaFts(termino: str) -> str:
    """Traduce lo que escribio la persona a una consulta MATCH segura.

    Cada palabra se entrecomilla (para que ningun simbolo se interprete como
    operador de FTS5) y se le agrega * para que funcione como busqueda por prefijo.
    """
    palabras = _extraerPalabras(termino)
    return " ".join(f'"{palabra}"*' for palabra in palabras)


def _recortar(texto: str, largo: int = LARGO_FRAGMENTO) -> str:
    """Devuelve un resumen de una linea para la lista de resultados."""
    limpio = " ".join(texto.split())
    return limpio if len(limpio) <= largo else limpio[:largo].rstrip() + "..."


def _filaAResultado(fila: sqlite3.Row, fragmento: str) -> Resultado:
    """Convierte una fila de SQLite en el objeto que consume la interfaz."""
    return Resultado(
        documentoId=fila["id"],
        titulo=fila["titulo"],
        autorCorreo=fila["autorCorreo"],
        etiquetas=fila["etiquetas"],
        adulto=bool(fila["adulto"]),
        fragmento=fragmento,
        actualizadoEn=fila["actualizadoEn"],
    )


def buscar(termino: str, incluirAdulto: bool, limite: int = LIMITE_POR_DEFECTO) -> list[Resultado]:
    """Busca documentos por relevancia. Si la cuenta es menor, oculta el material +18."""
    termino = termino.strip()
    if not termino:
        return []

    consulta = construirConsultaFts(termino)
    if not consulta:
        return []

    if db.ftsDisponible():
        try:
            return _buscarConFts(consulta, incluirAdulto, limite)
        except sqlite3.Error as error:
            # Un indice roto no debe dejar sin buscador al usuario.
            print(f"[Bexar] Fallo el indice FTS ({error}); se usa la busqueda simple.")
    return _buscarConLike(_extraerPalabras(termino), incluirAdulto, limite)


def _buscarConFts(consulta: str, incluirAdulto: bool, limite: int) -> list[Resultado]:
    """Consulta el indice FTS5 ordenando por el puntaje bm25."""
    sentencia = (
        "SELECT d.id, d.titulo, d.autorCorreo, d.etiquetas, d.adulto, d.actualizadoEn,"
        " snippet(documentosFts, 1, '', '', ' ... ', 18) AS fragmento"
        " FROM documentosFts"
        " JOIN documentos d ON d.id = documentosFts.rowid"
        " WHERE documentosFts MATCH ?"
        "   AND (? = 1 OR d.adulto = 0)"
        " ORDER BY bm25(documentosFts, ?, ?, ?)"
        " LIMIT ?"
    )
    with db.obtenerConexion() as conexion:
        filas = conexion.execute(
            sentencia,
            (
                consulta,
                int(incluirAdulto),
                PESO_TITULO,
                PESO_CONTENIDO,
                PESO_ETIQUETAS,
                limite,
            ),
        ).fetchall()
    return [_filaAResultado(fila, _recortar(fila["fragmento"])) for fila in filas]


def _buscarConLike(palabras: list[str], incluirAdulto: bool, limite: int) -> list[Resultado]:
    """Busqueda de respaldo con LIKE para SQLite sin FTS5."""
    if not palabras:
        return []

    condiciones = " AND ".join(
        ["(titulo LIKE ? OR contenido LIKE ? OR etiquetas LIKE ?)"] * len(palabras)
    )
    parametros: list[object] = []
    for palabra in palabras:
        patron = f"%{palabra}%"
        parametros.extend([patron, patron, patron])
    parametros.append(int(incluirAdulto))
    parametros.append(limite)

    sentencia = (
        "SELECT * FROM documentos"
        f" WHERE {condiciones} AND (? = 1 OR adulto = 0)"
        " ORDER BY actualizadoEn DESC LIMIT ?"
    )
    try:
        with db.obtenerConexion() as conexion:
            filas = conexion.execute(sentencia, parametros).fetchall()
    except sqlite3.Error as error:
        raise ErrorBusqueda(f"No se pudo completar la busqueda: {error}") from error
    return [_filaAResultado(fila, _recortar(fila["contenido"])) for fila in filas]


def documentosRecientes(incluirAdulto: bool, limite: int = 20) -> list[Resultado]:
    """Novedades para la pantalla inicial, antes de que se busque nada."""
    try:
        with db.obtenerConexion() as conexion:
            filas = conexion.execute(
                "SELECT * FROM documentos WHERE (? = 1 OR adulto = 0)"
                " ORDER BY actualizadoEn DESC LIMIT ?",
                (int(incluirAdulto), limite),
            ).fetchall()
    except sqlite3.Error as error:
        raise ErrorBusqueda(f"No se pudieron cargar las novedades: {error}") from error
    return [_filaAResultado(fila, _recortar(fila["contenido"])) for fila in filas]


def contarDocumentos(incluirAdulto: bool) -> int:
    """Cantidad de documentos visibles para la cuenta actual."""
    try:
        with db.obtenerConexion() as conexion:
            fila = conexion.execute(
                "SELECT COUNT(*) AS total FROM documentos WHERE (? = 1 OR adulto = 0)",
                (int(incluirAdulto),),
            ).fetchone()
    except sqlite3.Error as error:
        raise ErrorBusqueda(f"No se pudo contar el indice: {error}") from error
    return int(fila["total"])
