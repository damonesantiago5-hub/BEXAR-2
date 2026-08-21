"""Formato .bex: creacion, guardado, lectura e importacion de documentos de Bexar.

Un .bex es un JSON con cabecera propia. Se guarda una copia en disco (para poder
compartirlo como archivo suelto) y una fila en SQLite (para que el buscador lo indexe).
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path

from . import config, db, seguridad
from .cuentas import Sesion

FORMATO = "Bex"
VERSION_FORMATO = 1
LARGO_MAXIMO_TITULO = 160
LARGO_MAXIMO_CONTENIDO = 200_000


class ErrorDocumento(Exception):
    """Error de negocio al trabajar con documentos, con mensaje para el usuario."""


def normalizarEtiquetas(texto: str) -> str:
    """Ordena y deduplica las etiquetas separadas por coma, todas en minusculas."""
    partes = [parte.strip().lower() for parte in texto.replace("#", "").split(",")]
    unicas = sorted({parte for parte in partes if parte})
    return ", ".join(unicas)


def _validarCampos(titulo: str, contenido: str) -> tuple[str, str]:
    """Comprueba largos y contenido no vacio; devuelve los valores ya recortados."""
    titulo = titulo.strip()
    contenido = contenido.strip()
    if not titulo:
        raise ErrorDocumento("El documento necesita un titulo.")
    if len(titulo) > LARGO_MAXIMO_TITULO:
        raise ErrorDocumento(f"El titulo no puede superar los {LARGO_MAXIMO_TITULO} caracteres.")
    if not contenido:
        raise ErrorDocumento("El documento necesita contenido.")
    if len(contenido) > LARGO_MAXIMO_CONTENIDO:
        raise ErrorDocumento("El contenido supera el tamano maximo permitido.")
    return titulo, contenido


def _verificarPermisoAdulto(sesion: Sesion, adulto: bool) -> None:
    """Impide que una cuenta menor de edad publique material +18."""
    if adulto and not sesion.esAdulto:
        raise ErrorDocumento("Tu cuenta es menor de 18: no podes publicar contenido +18.")


def serializarBex(datos: dict) -> str:
    """Genera el texto JSON del archivo .bex."""
    return json.dumps(datos, indent=2, ensure_ascii=False)


def guardarArchivoBex(ruta: Path, datos: dict) -> None:
    """Escribe el .bex en disco creando la carpeta si hace falta."""
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("w", encoding="utf-8") as archivo:
            archivo.write(serializarBex(datos))
    except OSError as error:
        raise ErrorDocumento(f"No se pudo escribir el archivo .bex: {error}") from error


def leerArchivoBex(ruta: Path) -> dict:
    """Lee y valida un archivo .bex del disco."""
    try:
        with Path(ruta).open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except OSError as error:
        raise ErrorDocumento(f"No se pudo abrir el archivo: {error}") from error
    except json.JSONDecodeError as error:
        raise ErrorDocumento(f"El archivo no es un .bex valido: {error}") from error

    if not isinstance(datos, dict) or datos.get("formato") != FORMATO:
        raise ErrorDocumento("El archivo no tiene la cabecera de un documento .bex.")
    return datos


def _construirDatosBex(
    autorCorreo: str,
    identificador: str,
    titulo: str,
    contenido: str,
    etiquetas: str,
    adulto: bool,
    creadoEn: str,
    actualizadoEn: str,
) -> dict:
    """Arma el diccionario que se serializa al archivo .bex."""
    return {
        "formato": FORMATO,
        "version": VERSION_FORMATO,
        "id": identificador,
        "titulo": titulo,
        "autor": autorCorreo,
        "etiquetas": [etiqueta for etiqueta in etiquetas.split(", ") if etiqueta],
        "adulto": adulto,
        "creadoEn": creadoEn,
        "actualizadoEn": actualizadoEn,
        "contenido": contenido,
    }


def crearDocumento(
    sesion: Sesion, titulo: str, contenido: str, etiquetas: str = "", adulto: bool = False
) -> int:
    """Crea un documento .bex, lo guarda en disco y lo indexa en el buscador."""
    titulo, contenido = _validarCampos(titulo, contenido)
    _verificarPermisoAdulto(sesion, adulto)
    etiquetas = normalizarEtiquetas(etiquetas)

    ahora = seguridad.ahoraUtc().isoformat()
    identificador = uuid.uuid4().hex
    ruta = config.DIRECTORIO_DOCUMENTOS / f"{identificador}{config.EXTENSION_DOCUMENTO}"
    datos = _construirDatosBex(
        sesion.correo, identificador, titulo, contenido, etiquetas, adulto, ahora, ahora
    )
    guardarArchivoBex(ruta, datos)

    try:
        with db.obtenerConexion() as conexion:
            cursor = conexion.execute(
                "INSERT INTO documentos (usuarioId, autorCorreo, titulo, contenido, etiquetas,"
                " adulto, rutaArchivo, creadoEn, actualizadoEn)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    sesion.usuarioId,
                    sesion.correo,
                    titulo,
                    contenido,
                    etiquetas,
                    int(adulto),
                    str(ruta),
                    ahora,
                    ahora,
                ),
            )
            return int(cursor.lastrowid)
    except sqlite3.Error as error:
        # Si la base falla no dejamos el archivo huerfano en disco.
        ruta.unlink(missing_ok=True)
        raise ErrorDocumento(f"No se pudo guardar el documento: {error}") from error


def actualizarDocumento(
    documentoId: int,
    sesion: Sesion,
    titulo: str,
    contenido: str,
    etiquetas: str = "",
    adulto: bool = False,
) -> None:
    """Reescribe un documento existente si la sesion es su autora."""
    titulo, contenido = _validarCampos(titulo, contenido)
    _verificarPermisoAdulto(sesion, adulto)
    etiquetas = normalizarEtiquetas(etiquetas)

    documento = obtenerDocumento(documentoId)
    if documento is None:
        raise ErrorDocumento("El documento ya no existe.")
    if documento["usuarioId"] != sesion.usuarioId:
        raise ErrorDocumento("Solo el autor puede editar este documento.")

    ahora = seguridad.ahoraUtc().isoformat()
    ruta = Path(documento["rutaArchivo"])
    datos = _construirDatosBex(
        sesion.correo, ruta.stem, titulo, contenido, etiquetas, adulto, documento["creadoEn"], ahora
    )
    guardarArchivoBex(ruta, datos)

    try:
        with db.obtenerConexion() as conexion:
            conexion.execute(
                "UPDATE documentos SET titulo = ?, contenido = ?, etiquetas = ?, adulto = ?,"
                " actualizadoEn = ? WHERE id = ?",
                (titulo, contenido, etiquetas, int(adulto), ahora, documentoId),
            )
    except sqlite3.Error as error:
        raise ErrorDocumento(f"No se pudo actualizar el documento: {error}") from error


def eliminarDocumento(documentoId: int, sesion: Sesion) -> None:
    """Borra un documento propio de la base y del disco."""
    documento = obtenerDocumento(documentoId)
    if documento is None:
        raise ErrorDocumento("El documento ya no existe.")
    if documento["usuarioId"] != sesion.usuarioId:
        raise ErrorDocumento("Solo el autor puede borrar este documento.")

    try:
        with db.obtenerConexion() as conexion:
            conexion.execute("DELETE FROM documentos WHERE id = ?", (documentoId,))
    except sqlite3.Error as error:
        raise ErrorDocumento(f"No se pudo borrar el documento: {error}") from error
    Path(documento["rutaArchivo"]).unlink(missing_ok=True)


def obtenerDocumento(documentoId: int) -> sqlite3.Row | None:
    """Devuelve la fila completa de un documento, o None si no existe."""
    try:
        with db.obtenerConexion() as conexion:
            return conexion.execute(
                "SELECT * FROM documentos WHERE id = ?", (documentoId,)
            ).fetchone()
    except sqlite3.Error as error:
        raise ErrorDocumento(f"No se pudo leer el documento: {error}") from error


def listarDocumentosDeUsuario(usuarioId: int) -> list[sqlite3.Row]:
    """Lista los documentos creados por una cuenta, del mas reciente al mas viejo."""
    try:
        with db.obtenerConexion() as conexion:
            return conexion.execute(
                "SELECT * FROM documentos WHERE usuarioId = ? ORDER BY actualizadoEn DESC",
                (usuarioId,),
            ).fetchall()
    except sqlite3.Error as error:
        raise ErrorDocumento(f"No se pudieron listar tus documentos: {error}") from error


def importarArchivoBex(sesion: Sesion, rutaOrigen: Path) -> int:
    """Incorpora al buscador un .bex recibido de afuera, a nombre de la sesion actual."""
    datos = leerArchivoBex(rutaOrigen)
    return crearDocumento(
        sesion,
        titulo=str(datos.get("titulo", "")),
        contenido=str(datos.get("contenido", "")),
        etiquetas=", ".join(datos.get("etiquetas") or []),
        adulto=bool(datos.get("adulto", False)),
    )
