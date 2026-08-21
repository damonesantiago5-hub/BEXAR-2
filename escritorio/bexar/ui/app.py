"""Ventana principal de Bexar: arma el entorno y cambia entre pantallas."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from .. import config, db
from ..cuentas import Sesion
from .base import PALETA, aplicarEstilos
from .pantalla_acceso import PantallaAcceso
from .pantalla_buscador import PantallaBuscador
from .pantalla_crear import VentanaCrearBex

ANCHO_MINIMO = 900
ALTO_MINIMO = 620


class AplicacionBexar(tk.Tk):
    """Controlador de la aplicacion: mantiene la sesion y la pantalla visible."""

    def __init__(self) -> None:
        super().__init__()

        db.inicializarBaseDatos()
        self.configuracion = config.cargarConfig()
        self.sesion: Sesion | None = None
        self.pantalla: tk.Widget | None = None

        self.title("Bexar")
        self.configure(bg=PALETA["fondo"])
        self.minsize(720, 560)
        self._centrarVentana(ANCHO_MINIMO, ALTO_MINIMO)
        aplicarEstilos(self)

        self.mostrarAcceso()

    def _centrarVentana(self, ancho: int, alto: int) -> None:
        """Ubica la ventana en el medio de la pantalla al abrir."""
        x = max((self.winfo_screenwidth() - ancho) // 2, 0)
        y = max((self.winfo_screenheight() - alto) // 3, 0)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")

    def _reemplazarPantalla(self, nueva: tk.Widget) -> None:
        """Destruye la pantalla anterior y muestra la nueva ocupando la ventana."""
        if self.pantalla is not None:
            self.pantalla.destroy()
        self.pantalla = nueva
        nueva.pack(fill="both", expand=True)

    def _cerrarVentanasSecundarias(self) -> None:
        """Cierra editores y lectores abiertos, por ejemplo al cambiar de cuenta."""
        for ventana in self.winfo_children():
            if isinstance(ventana, tk.Toplevel):
                ventana.destroy()

    # --------------------------------------------------------------- navegacion
    def mostrarAcceso(self) -> None:
        """Lleva a la pantalla de correo, contrasena y codigo."""
        self.title("Bexar - Acceso")
        self._reemplazarPantalla(PantallaAcceso(self, self))

    def iniciarSesion(self, sesion: Sesion) -> None:
        """Guarda la sesion verificada y abre el buscador."""
        self.sesion = sesion
        self.title("Bexar - Buscador")
        self._reemplazarPantalla(PantallaBuscador(self, self, sesion))

    def cerrarSesion(self) -> None:
        """Termina la sesion actual y vuelve al acceso."""
        self.sesion = None
        self._cerrarVentanasSecundarias()
        self.mostrarAcceso()

    def cambiarCuenta(self) -> None:
        """Sale de la cuenta actual para pedir el codigo de otra."""
        self.cerrarSesion()

    def abrirCreador(self, documentoId: int | None = None) -> None:
        """Abre la ventana Crear .Bex, en modo alta o edicion."""
        if self.sesion is None:
            return
        VentanaCrearBex(self, self.sesion, self._alGuardarDocumento, documentoId)

    def _alGuardarDocumento(self) -> None:
        """Refresca el buscador cuando el editor guarda cambios."""
        if isinstance(self.pantalla, PantallaBuscador):
            self.pantalla.refrescar()


def ejecutar() -> None:
    """Punto de entrada de la interfaz grafica."""
    try:
        aplicacion = AplicacionBexar()
    except RuntimeError as error:
        # Si no se puede preparar el almacenamiento, avisamos antes de abrir nada.
        provisional = tk.Tk()
        provisional.withdraw()
        messagebox.showerror("Bexar", f"No se pudo iniciar la aplicacion.\n\n{error}")
        provisional.destroy()
        return
    aplicacion.mainloop()
