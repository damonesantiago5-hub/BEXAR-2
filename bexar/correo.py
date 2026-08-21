"""Envio del codigo de acceso por correo electronico (SMTP con modo local de respaldo)."""

from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage

from . import config

ASUNTO = "Tu codigo de acceso a Bexar"

PLANTILLA_TEXTO = """Hola,

Tu codigo de acceso a Bexar es:

    {codigo}

Vence en {minutos} minutos y solo se puede usar una vez.
Si no pediste este codigo, ignora este mensaje y cambia tu contrasena.

Bexar
"""


def construirMensaje(remitente: str, destino: str, codigo: str, minutos: int) -> EmailMessage:
    """Arma el correo de texto plano con el codigo de acceso."""
    mensaje = EmailMessage()
    mensaje["Subject"] = ASUNTO
    mensaje["From"] = remitente
    mensaje["To"] = destino
    mensaje.set_content(PLANTILLA_TEXTO.format(codigo=codigo, minutos=minutos))
    return mensaje


def enviarCodigo(configuracion: dict, destino: str, codigo: str, minutos: int) -> tuple[bool, str]:
    """Envia el codigo al destinatario.

    Devuelve (enviadoPorCorreo, mensajeParaElUsuario). Si no hay credenciales SMTP
    cargadas responde False para que la interfaz muestre el codigo en pantalla
    (modo local), asi la app es usable antes de configurar el correo.
    """
    if not config.correoConfigurado(configuracion):
        return False, "Modo local: todavia no hay correo configurado."

    smtp = configuracion["smtp"]
    remitente = smtp.get("remitente") or smtp["usuario"]
    mensaje = construirMensaje(remitente, destino, codigo, minutos)

    try:
        if smtp.get("usarTls", True):
            with smtplib.SMTP(smtp["servidor"], int(smtp["puerto"]), timeout=20) as servidor:
                servidor.starttls(context=ssl.create_default_context())
                servidor.login(smtp["usuario"], smtp["contrasena"])
                servidor.send_message(mensaje)
        else:
            contexto = ssl.create_default_context()
            with smtplib.SMTP_SSL(smtp["servidor"], int(smtp["puerto"]), context=contexto, timeout=20) as servidor:
                servidor.login(smtp["usuario"], smtp["contrasena"])
                servidor.send_message(mensaje)
        return True, f"Codigo enviado a {destino}."
    except smtplib.SMTPAuthenticationError:
        return False, "SMTP rechazo las credenciales. En Gmail hace falta una contrasena de aplicacion."
    except (smtplib.SMTPException, OSError, ssl.SSLError) as error:
        return False, f"No se pudo enviar el correo: {error}"
