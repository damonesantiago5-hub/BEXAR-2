"""Registro, autenticacion en dos pasos y sesion del usuario de Bexar."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from . import db, seguridad

EDAD_MINIMA_REGISTRO = 13
EDAD_ADULTA = 18


@dataclass(frozen=True)
class Sesion:
    """Datos del usuario autenticado durante la ejecucion de la app."""

    usuarioId: int
    correo: str
    fechaNacimiento: date
    edad: int

    @property
    def esAdulto(self) -> bool:
        """Habilita el contenido +18 solo si el perfil declara 18 anios o mas."""
        return self.edad >= EDAD_ADULTA


class ErrorCuenta(Exception):
    """Error de negocio con un mensaje pensado para mostrarse al usuario."""


def _leerFecha(texto: str) -> datetime:
    """Convierte un ISO guardado en la base a datetime con zona horaria."""
    momento = datetime.fromisoformat(texto)
    return momento if momento.tzinfo else momento.replace(tzinfo=timezone.utc)


def registrarUsuario(correo: str, contrasena: str, textoFechaNacimiento: str) -> int:
    """Crea una cuenta nueva y devuelve su id. Valida correo, contrasena y edad."""
    correo = seguridad.normalizarCorreo(correo)
    if not seguridad.esCorreoValido(correo):
        raise ErrorCuenta("El correo no tiene un formato valido.")

    contrasenaOk, motivo = seguridad.validarContrasena(contrasena)
    if not contrasenaOk:
        raise ErrorCuenta(motivo)

    fechaNacimiento = seguridad.parsearFechaNacimiento(textoFechaNacimiento)
    if fechaNacimiento is None:
        raise ErrorCuenta("Escribi la fecha de nacimiento como DD/MM/AAAA.")
    if fechaNacimiento > date.today():
        raise ErrorCuenta("La fecha de nacimiento no puede estar en el futuro.")

    edad = seguridad.calcularEdad(fechaNacimiento)
    if edad < EDAD_MINIMA_REGISTRO:
        raise ErrorCuenta("Hay que tener al menos 13 anios para crear una cuenta.")

    ahora = seguridad.ahoraUtc().isoformat()
    try:
        with db.obtenerConexion() as conexion:
            cursor = conexion.execute(
                "INSERT INTO usuarios (correo, hashContrasena, fechaNacimiento, creadoEn) VALUES (?, ?, ?, ?)",
                (correo, seguridad.hashearContrasena(contrasena), fechaNacimiento.isoformat(), ahora),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as error:
        raise ErrorCuenta("Ya existe una cuenta con ese correo.") from error
    except sqlite3.Error as error:
        raise ErrorCuenta(f"No se pudo crear la cuenta: {error}") from error


def autenticar(correo: str, contrasena: str) -> sqlite3.Row:
    """Verifica correo y contrasena. Es el primer factor, antes del codigo."""
    correo = seguridad.normalizarCorreo(correo)
    try:
        with db.obtenerConexion() as conexion:
            fila = conexion.execute("SELECT * FROM usuarios WHERE correo = ?", (correo,)).fetchone()
    except sqlite3.Error as error:
        raise ErrorCuenta(f"No se pudo consultar la cuenta: {error}") from error

    # Mismo mensaje en ambos casos para no revelar que correos estan registrados.
    if fila is None or not seguridad.verificarContrasena(contrasena, fila["hashContrasena"]):
        raise ErrorCuenta("Correo o contrasena incorrectos.")
    return fila


def emitirCodigo(usuarioId: int, configuracion: dict) -> str:
    """Genera y guarda un codigo de un solo uso, invalidando los anteriores.

    Solo persiste el hash del codigo. El valor en claro se devuelve para enviarlo
    por correo y nunca queda escrito en la base ni en disco.
    """
    ajustes = configuracion["seguridad"]
    ahora = seguridad.ahoraUtc()

    try:
        with db.obtenerConexion() as conexion:
            ultimo = conexion.execute(
                "SELECT creadoEn FROM codigos WHERE usuarioId = ? ORDER BY id DESC LIMIT 1",
                (usuarioId,),
            ).fetchone()
            if ultimo is not None:
                transcurrido = (ahora - _leerFecha(ultimo["creadoEn"])).total_seconds()
                espera = int(ajustes["segundosEntreEnvios"] - transcurrido)
                if espera > 0:
                    raise ErrorCuenta(f"Espera {espera} segundos antes de pedir otro codigo.")

            codigo = seguridad.generarCodigo(int(ajustes["longitudCodigo"]))
            hashCodigo, sal = seguridad.hashearCodigo(codigo)
            expiraEn = ahora + timedelta(minutes=int(ajustes["minutosVigenciaCodigo"]))

            # Un codigo nuevo anula los pendientes: siempre hay uno solo valido.
            conexion.execute("UPDATE codigos SET usado = 1 WHERE usuarioId = ? AND usado = 0", (usuarioId,))
            conexion.execute(
                "INSERT INTO codigos (usuarioId, hashCodigo, sal, creadoEn, expiraEn) VALUES (?, ?, ?, ?, ?)",
                (usuarioId, hashCodigo, sal, ahora.isoformat(), expiraEn.isoformat()),
            )
            return codigo
    except sqlite3.Error as error:
        raise ErrorCuenta(f"No se pudo generar el codigo: {error}") from error


def verificarCodigoAcceso(usuarioId: int, codigoIngresado: str, configuracion: dict) -> Sesion:
    """Valida el codigo vigente y devuelve la sesion iniciada."""
    codigoIngresado = codigoIngresado.strip()
    intentosMaximos = int(configuracion["seguridad"]["intentosMaximos"])
    ahora = seguridad.ahoraUtc()

    try:
        with db.obtenerConexion() as conexion:
            fila = conexion.execute(
                "SELECT * FROM codigos WHERE usuarioId = ? AND usado = 0 ORDER BY id DESC LIMIT 1",
                (usuarioId,),
            ).fetchone()

            if fila is None:
                raise ErrorCuenta("No hay ningun codigo pendiente. Pedi uno nuevo.")
            if ahora > _leerFecha(fila["expiraEn"]):
                conexion.execute("UPDATE codigos SET usado = 1 WHERE id = ?", (fila["id"],))
                raise ErrorCuenta("El codigo vencio. Pedi uno nuevo.")
            if fila["intentos"] >= intentosMaximos:
                conexion.execute("UPDATE codigos SET usado = 1 WHERE id = ?", (fila["id"],))
                raise ErrorCuenta("Se agotaron los intentos. Pedi un codigo nuevo.")

            if not seguridad.verificarCodigo(codigoIngresado, fila["hashCodigo"], fila["sal"]):
                conexion.execute("UPDATE codigos SET intentos = intentos + 1 WHERE id = ?", (fila["id"],))
                restantes = max(intentosMaximos - (fila["intentos"] + 1), 0)
                raise ErrorCuenta(f"Codigo incorrecto. Te quedan {restantes} intentos.")

            conexion.execute("UPDATE codigos SET usado = 1 WHERE id = ?", (fila["id"],))
            conexion.execute("UPDATE usuarios SET ultimoAcceso = ? WHERE id = ?", (ahora.isoformat(), usuarioId))
            usuario = conexion.execute("SELECT * FROM usuarios WHERE id = ?", (usuarioId,)).fetchone()
    except sqlite3.Error as error:
        raise ErrorCuenta(f"No se pudo verificar el codigo: {error}") from error

    fechaNacimiento = date.fromisoformat(usuario["fechaNacimiento"])
    return Sesion(
        usuarioId=usuario["id"],
        correo=usuario["correo"],
        fechaNacimiento=fechaNacimiento,
        edad=seguridad.calcularEdad(fechaNacimiento),
    )
