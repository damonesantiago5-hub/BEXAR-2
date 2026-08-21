"""Pantalla de acceso: ingreso, registro y verificacion del codigo enviado por correo."""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk

from .. import config, correo, cuentas
from .base import PALETA, EncabezadoBexar, crearCampo


class PantallaAcceso(ttk.Frame):
    """Maneja los tres pasos del acceso dentro de un mismo panel centrado."""

    def __init__(self, maestro: tk.Misc, aplicacion) -> None:
        super().__init__(maestro)
        self.aplicacion = aplicacion
        self.usuarioPendiente: dict | None = None

        EncabezadoBexar(self, "Acceso seguro").pack(fill="x")

        # El panel queda centrado y con ancho fijo para que se lea comodo.
        centro = ttk.Frame(self)
        centro.pack(expand=True)
        self.panel = ttk.Frame(centro, style="Panel.TFrame", padding=32)
        self.panel.pack()

        self.mostrarIngreso()

    # ------------------------------------------------------------------ utilidades
    def _limpiarPanel(self) -> ttk.Frame:
        """Vacia el panel y devuelve un contenedor limpio de ancho estable."""
        for hijo in self.panel.winfo_children():
            hijo.destroy()
        cuerpo = ttk.Frame(self.panel, style="Panel.TFrame", width=380)
        cuerpo.pack()
        cuerpo.pack_propagate(False)
        return cuerpo

    def _crearAviso(self, maestro: tk.Misc) -> ttk.Label:
        """Linea de mensajes de error o confirmacion debajo del formulario."""
        aviso = ttk.Label(maestro, text="", style="Error.TLabel", wraplength=360, justify="left")
        aviso.pack(anchor="w", pady=(10, 0))
        return aviso

    def _mostrarAviso(self, aviso: ttk.Label, mensaje: str, esError: bool = True) -> None:
        aviso.configure(text=mensaje, style="Error.TLabel" if esError else "Exito.TLabel")

    # -------------------------------------------------------------------- ingreso
    def mostrarIngreso(self) -> None:
        """Primer paso: correo y contrasena de la cuenta."""
        cuerpo = self._limpiarPanel()
        cuerpo.configure(height=330)

        ttk.Label(cuerpo, text="Entrar a Bexar", style="Titulo.TLabel", background=PALETA["panel"]).pack(anchor="w")
        ttk.Label(
            cuerpo,
            text="Te mandamos un codigo de un solo uso a tu correo.",
            style="Subtitulo.TLabel",
            background=PALETA["panel"],
            wraplength=360,
        ).pack(anchor="w", pady=(4, 8))

        campoCorreo = crearCampo(cuerpo, "Correo electronico")
        campoClave = crearCampo(cuerpo, "Contrasena", oculto=True)
        aviso = self._crearAviso(cuerpo)

        boton = ttk.Button(cuerpo, text="Continuar", style="Primario.TButton")
        boton.pack(fill="x", pady=(14, 0))

        pie = ttk.Frame(cuerpo, style="Panel.TFrame")
        pie.pack(fill="x", pady=(14, 0))
        ttk.Button(pie, text="Crear una cuenta", style="Enlace.TButton", command=self.mostrarRegistro).pack(side="left")
        ttk.Button(pie, text="Configurar correo", style="Enlace.TButton", command=self._abrirConfigCorreo).pack(side="right")

        def intentarIngresar(_evento: tk.Event | None = None) -> None:
            try:
                fila = cuentas.autenticar(campoCorreo.get(), campoClave.get())
            except cuentas.ErrorCuenta as error:
                self._mostrarAviso(aviso, str(error))
                return
            self.usuarioPendiente = {"id": fila["id"], "correo": fila["correo"]}
            self.mostrarCodigo(enviarAlEntrar=True)

        boton.configure(command=intentarIngresar)
        campoClave.bind("<Return>", intentarIngresar)
        campoCorreo.bind("<Return>", lambda _evento: campoClave.focus_set())
        campoCorreo.focus_set()

    # ------------------------------------------------------------------- registro
    def mostrarRegistro(self) -> None:
        """Alta de cuenta. La fecha de nacimiento define el filtro +18."""
        cuerpo = self._limpiarPanel()
        cuerpo.configure(height=470)

        ttk.Label(cuerpo, text="Crear cuenta", style="Titulo.TLabel", background=PALETA["panel"]).pack(anchor="w")
        ttk.Label(
            cuerpo,
            text="Google no comparte tu edad con otras aplicaciones, asi que la pedimos aca.",
            style="Subtitulo.TLabel",
            background=PALETA["panel"],
            wraplength=360,
        ).pack(anchor="w", pady=(4, 8))

        campoCorreo = crearCampo(cuerpo, "Correo electronico")
        campoClave = crearCampo(cuerpo, "Contrasena (8+ caracteres, con letra y numero)", oculto=True)
        campoRepetir = crearCampo(cuerpo, "Repetir contrasena", oculto=True)
        campoFecha = crearCampo(cuerpo, "Fecha de nacimiento (DD/MM/AAAA)")
        aviso = self._crearAviso(cuerpo)

        boton = ttk.Button(cuerpo, text="Crear cuenta", style="Primario.TButton")
        boton.pack(fill="x", pady=(14, 0))
        ttk.Button(cuerpo, text="Ya tengo cuenta", style="Enlace.TButton", command=self.mostrarIngreso).pack(anchor="w", pady=(14, 0))

        def intentarRegistrar(_evento: tk.Event | None = None) -> None:
            if campoClave.get() != campoRepetir.get():
                self._mostrarAviso(aviso, "Las contrasenas no coinciden.")
                return
            try:
                cuentas.registrarUsuario(campoCorreo.get(), campoClave.get(), campoFecha.get())
            except cuentas.ErrorCuenta as error:
                self._mostrarAviso(aviso, str(error))
                return
            self.mostrarIngreso()

        boton.configure(command=intentarRegistrar)
        campoFecha.bind("<Return>", intentarRegistrar)
        campoCorreo.focus_set()

    # --------------------------------------------------------------------- codigo
    def mostrarCodigo(self, enviarAlEntrar: bool = False) -> None:
        """Segundo paso: verificar el codigo de un solo uso."""
        if self.usuarioPendiente is None:
            self.mostrarIngreso()
            return

        cuerpo = self._limpiarPanel()
        cuerpo.configure(height=390)
        destino = self.usuarioPendiente["correo"]

        ttk.Label(cuerpo, text="Codigo de acceso", style="Titulo.TLabel", background=PALETA["panel"]).pack(anchor="w")
        ttk.Label(
            cuerpo,
            text=f"Escribi el codigo de 6 digitos que enviamos a {destino}.",
            style="Subtitulo.TLabel",
            background=PALETA["panel"],
            wraplength=360,
        ).pack(anchor="w", pady=(4, 8))

        # En modo local el codigo se muestra aca mismo en vez de viajar por correo.
        # El contenedor se ubica ya en su lugar aunque este vacio: asi el codigo
        # aparece encima del campo y no al final del formulario.
        self.contenedorCodigoLocal = ttk.Frame(cuerpo, style="Panel.TFrame")
        self.contenedorCodigoLocal.pack(fill="x")
        self.etiquetaCodigoLocal = ttk.Label(
            self.contenedorCodigoLocal, text="", style="Codigo.TLabel", background=PALETA["panel"]
        )
        self.etiquetaLocalPie = ttk.Label(
            self.contenedorCodigoLocal, text="", style="Tenue.TLabel", background=PALETA["panel"], wraplength=360
        )

        campoCodigo = crearCampo(cuerpo, "Codigo")
        aviso = self._crearAviso(cuerpo)
        self.avisoCodigo = aviso

        self.botonVerificar = ttk.Button(cuerpo, text="Verificar y entrar", style="Primario.TButton")
        self.botonVerificar.pack(fill="x", pady=(14, 0))

        pie = ttk.Frame(cuerpo, style="Panel.TFrame")
        pie.pack(fill="x", pady=(14, 0))
        self.botonReenviar = ttk.Button(pie, text="Reenviar codigo", style="Enlace.TButton", command=self._enviarCodigo)
        self.botonReenviar.pack(side="left")
        ttk.Button(pie, text="Usar otra cuenta", style="Enlace.TButton", command=self._volverAIngreso).pack(side="right")

        def intentarVerificar(_evento: tk.Event | None = None) -> None:
            try:
                sesion = cuentas.verificarCodigoAcceso(
                    self.usuarioPendiente["id"], campoCodigo.get(), self.aplicacion.configuracion
                )
            except cuentas.ErrorCuenta as error:
                self._mostrarAviso(aviso, str(error))
                return
            self.usuarioPendiente = None
            self.aplicacion.iniciarSesion(sesion)

        self.botonVerificar.configure(command=intentarVerificar)
        campoCodigo.bind("<Return>", intentarVerificar)
        campoCodigo.focus_set()

        if enviarAlEntrar:
            self._enviarCodigo()

    def _volverAIngreso(self) -> None:
        """Descarta el intento actual y vuelve al formulario de correo y contrasena."""
        self.usuarioPendiente = None
        self.mostrarIngreso()

    def _enviarCodigo(self) -> None:
        """Emite un codigo nuevo y lo manda por correo sin congelar la ventana."""
        if self.usuarioPendiente is None:
            return

        configuracion = self.aplicacion.configuracion
        try:
            codigo = cuentas.emitirCodigo(self.usuarioPendiente["id"], configuracion)
        except cuentas.ErrorCuenta as error:
            self._mostrarAviso(self.avisoCodigo, str(error))
            return

        minutos = int(configuracion["seguridad"]["minutosVigenciaCodigo"])
        destino = self.usuarioPendiente["correo"]

        if not config.correoConfigurado(configuracion):
            self._mostrarCodigoLocal(codigo, minutos)
            return

        self.botonReenviar.configure(state="disabled")
        self._mostrarAviso(self.avisoCodigo, "Enviando el codigo...", esError=False)

        def tarea() -> None:
            enviado, mensaje = correo.enviarCodigo(configuracion, destino, codigo, minutos)
            # El resultado vuelve al hilo de la interfaz, que es el unico que puede tocar widgets.
            self.after(0, lambda: self._terminarEnvio(enviado, mensaje, codigo, minutos))

        threading.Thread(target=tarea, daemon=True).start()

    def _terminarEnvio(self, enviado: bool, mensaje: str, codigo: str, minutos: int) -> None:
        """Muestra el resultado del envio; si fallo, cae al modo local."""
        if not self.winfo_exists():
            return
        self.botonReenviar.configure(state="normal")
        if enviado:
            self._mostrarAviso(self.avisoCodigo, mensaje, esError=False)
        else:
            self._mostrarAviso(self.avisoCodigo, mensaje)
            self._mostrarCodigoLocal(codigo, minutos)

    def _mostrarCodigoLocal(self, codigo: str, minutos: int) -> None:
        """Ensena el codigo en pantalla cuando no se puede enviar por correo."""
        self.etiquetaCodigoLocal.configure(text=codigo)
        self.etiquetaCodigoLocal.pack(anchor="w", pady=(6, 0))
        self.etiquetaLocalPie.configure(
            text=f"Modo local: vence en {minutos} minutos. Cargá tus datos en Configurar correo para recibirlo por mail."
        )
        self.etiquetaLocalPie.pack(anchor="w", pady=(2, 0))

    # ------------------------------------------------------------- config. correo
    def _abrirConfigCorreo(self) -> None:
        """Abre la ventana de credenciales SMTP."""
        DialogoCorreo(self, self.aplicacion)


class DialogoCorreo(tk.Toplevel):
    """Ventana para cargar el servidor SMTP que envia los codigos."""

    def __init__(self, maestro: tk.Misc, aplicacion) -> None:
        super().__init__(maestro)
        self.aplicacion = aplicacion

        self.title("Bexar - Configurar correo")
        self.configure(bg=PALETA["fondo"])
        self.resizable(False, False)
        self.transient(maestro.winfo_toplevel())
        self.grab_set()

        EncabezadoBexar(self, "Configurar correo").pack(fill="x")

        cuerpo = ttk.Frame(self, padding=28)
        cuerpo.pack(fill="both", expand=True)

        ttk.Label(
            cuerpo,
            text="Con Gmail hay que usar una contrasena de aplicacion (Cuenta de Google > Seguridad > Verificacion en dos pasos).",
            style="Subtitulo.TLabel",
            wraplength=420,
            justify="left",
        ).pack(anchor="w")

        smtp = aplicacion.configuracion["smtp"]
        self.campoServidor = crearCampo(cuerpo, "Servidor SMTP", ancho=44)
        self.campoPuerto = crearCampo(cuerpo, "Puerto", ancho=44)
        self.campoUsuario = crearCampo(cuerpo, "Usuario (tu correo)", ancho=44)
        self.campoClave = crearCampo(cuerpo, "Contrasena de aplicacion", oculto=True, ancho=44)

        self.campoServidor.insert(0, smtp.get("servidor", ""))
        self.campoPuerto.insert(0, str(smtp.get("puerto", 587)))
        self.campoUsuario.insert(0, smtp.get("usuario", ""))
        self.campoClave.insert(0, smtp.get("contrasena", ""))

        self.usarTls = tk.BooleanVar(value=bool(smtp.get("usarTls", True)))
        ttk.Checkbutton(cuerpo, text="Usar STARTTLS (puerto 587)", variable=self.usarTls).pack(anchor="w", pady=(14, 0))

        self.aviso = ttk.Label(cuerpo, text="", style="Error.TLabel", wraplength=420, justify="left")
        self.aviso.pack(anchor="w", pady=(10, 0))

        botones = ttk.Frame(cuerpo)
        botones.pack(fill="x", pady=(16, 0))
        ttk.Button(botones, text="Guardar", style="Primario.TButton", command=self._guardar).pack(side="right")
        ttk.Button(botones, text="Cancelar", style="Secundario.TButton", command=self.destroy).pack(side="right", padx=(0, 8))

    def _guardar(self) -> None:
        """Valida el puerto y persiste las credenciales en datos/config.json."""
        try:
            puerto = int(self.campoPuerto.get().strip())
        except ValueError:
            self.aviso.configure(text="El puerto tiene que ser un numero.")
            return

        self.aplicacion.configuracion["smtp"].update(
            {
                "servidor": self.campoServidor.get().strip(),
                "puerto": puerto,
                "usuario": self.campoUsuario.get().strip(),
                "contrasena": self.campoClave.get(),
                "remitente": self.campoUsuario.get().strip(),
                "usarTls": bool(self.usarTls.get()),
            }
        )
        try:
            config.guardarConfig(self.aplicacion.configuracion)
        except RuntimeError as error:
            self.aviso.configure(text=str(error))
            return
        self.destroy()
