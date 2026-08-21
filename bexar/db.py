"""Capa de acceso a datos: conexion SQLite y creacion del esquema de Bexar."""

from __future__ import annotations

import sqlite3

from . import config

# Indice de texto completo. Si el SQLite del sistema no trae FTS5 se cae a busqueda LIKE.
ESQUEMA_FTS = """
CREATE VIRTUAL TABLE IF NOT EXISTS documentosFts USING fts5(
    titulo,
    contenido,
    etiquetas,
    content='documentos',
    content_rowid='id',
    tokenize="unicode61 remove_diacritics 2"
);

CREATE TRIGGER IF NOT EXISTS documentosFtsInsertar AFTER INSERT ON documentos BEGIN
    INSERT INTO documentosFts(rowid, titulo, contenido, etiquetas)
    VALUES (new.id, new.titulo, new.contenido, new.etiquetas);
END;

CREATE TRIGGER IF NOT EXISTS documentosFtsBorrar AFTER DELETE ON documentos BEGIN
    INSERT INTO documentosFts(documentosFts, rowid, titulo, contenido, etiquetas)
    VALUES ('delete', old.id, old.titulo, old.contenido, old.etiquetas);
END;

CREATE TRIGGER IF NOT EXISTS documentosFtsActualizar AFTER UPDATE ON documentos BEGIN
    INSERT INTO documentosFts(documentosFts, rowid, titulo, contenido, etiquetas)
    VALUES ('delete', old.id, old.titulo, old.contenido, old.etiquetas);
    INSERT INTO documentosFts(rowid, titulo, contenido, etiquetas)
    VALUES (new.id, new.titulo, new.contenido, new.etiquetas);
END;
"""

ESQUEMA_BASE = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    correo           TEXT    NOT NULL UNIQUE,
    hashContrasena   TEXT    NOT NULL,
    fechaNacimiento  TEXT    NOT NULL,
    creadoEn         TEXT    NOT NULL,
    ultimoAcceso     TEXT
);

CREATE TABLE IF NOT EXISTS codigos (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    usuarioId    INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    hashCodigo   TEXT    NOT NULL,
    sal          TEXT    NOT NULL,
    creadoEn     TEXT    NOT NULL,
    expiraEn     TEXT    NOT NULL,
    intentos     INTEGER NOT NULL DEFAULT 0,
    usado        INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idxCodigosUsuario ON codigos(usuarioId, usado);

CREATE TABLE IF NOT EXISTS documentos (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    usuarioId     INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    autorCorreo   TEXT    NOT NULL,
    titulo        TEXT    NOT NULL,
    contenido     TEXT    NOT NULL,
    etiquetas     TEXT    NOT NULL DEFAULT '',
    adulto        INTEGER NOT NULL DEFAULT 0,
    rutaArchivo   TEXT    NOT NULL,
    creadoEn      TEXT    NOT NULL,
    actualizadoEn TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idxDocumentosUsuario ON documentos(usuarioId);
CREATE INDEX IF NOT EXISTS idxDocumentosAdulto  ON documentos(adulto);
"""

_ftsDisponible: bool | None = None


def obtenerConexion() -> sqlite3.Connection:
    """Abre una conexion a la base con filas accesibles por nombre de columna."""
    config.prepararDirectorios()
    try:
        conexion = sqlite3.connect(config.RUTA_BASE_DATOS)
    except sqlite3.Error as error:
        raise RuntimeError(f"No se pudo abrir la base de datos de Bexar: {error}") from error
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def ftsDisponible() -> bool:
    """Comprueba una sola vez si este SQLite soporta el indice FTS5."""
    global _ftsDisponible
    if _ftsDisponible is None:
        try:
            with sqlite3.connect(":memory:") as prueba:
                prueba.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
            _ftsDisponible = True
        except sqlite3.Error:
            _ftsDisponible = False
    return _ftsDisponible


def inicializarBaseDatos() -> None:
    """Crea tablas, indices y el indice de busqueda si hacen falta."""
    try:
        with obtenerConexion() as conexion:
            conexion.executescript(ESQUEMA_BASE)
            if ftsDisponible():
                conexion.executescript(ESQUEMA_FTS)
                _reconstruirIndice(conexion)
    except sqlite3.Error as error:
        raise RuntimeError(f"No se pudo preparar el esquema de Bexar: {error}") from error


def _reconstruirIndice(conexion: sqlite3.Connection) -> None:
    """Sincroniza el indice FTS con la tabla de documentos (barato si ya esta al dia)."""
    try:
        conexion.execute("INSERT INTO documentosFts(documentosFts) VALUES ('rebuild')")
    except sqlite3.Error as error:
        print(f"[Bexar] No se pudo reconstruir el indice de busqueda: {error}")
