"""Pantalla principal: el buscador de Bexar con sus filtros y resultados."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from .. import buscador, documentos
from ..cuentas import Sesion
from .base import PALETA, EncabezadoBexar, MarcoDesplazable


def formatearFecha(textoIso: str) -> str:
    """Pasa una marca ISO guardada en la base a algo legible: DD/MM/AAAA HH:MM."""
    try:
        return datetime.fromisoformat(textoIso).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return textoIso


class PantallaBuscador(ttk.Frame):
    """Buscador, novedades y acceso a la creacion de documentos .bex."""

    def __init__(self, maestro: tk.Misc, aplicacion, sesion: Sesion) -> None:
        super().__init__(maestro)
        self.aplicacion = aplicacion
        self.sesion = sesion
        self.viendoMisDocumentos = False

        self._construirEncabezado()
        self._construirBuscador()

        self.areaResultados = MarcoDesplazable(self)
        self.areaResultados.pack(fill="both", expand=True, padx=28, pady=(0, 20))

        self.mostrarNovedades()

    # ---------------------------------------------------------------- estructura
    def _construirEncabezado(self) -> None:
        """Barra Bexar con las acciones de cuenta y de creacion."""
        encabezado = EncabezadoBexar(self, f"Sesion de {self.sesion.correo}")
        encabezado.pack(fill="x")

        acciones = encabezado.zonaAcciones
        ttk.Button(acciones, text="Crear .Bex", style="Primario.TButton", command=self.aplicacion.abrirCreador).pack(side="left")
        self.botonMisDocumentos = ttk.Button(acciones, text="Mis documentos", style="Secundario.TButton", command=self.alternarMisDocumentos)
        self.botonMisDocumentos.pack(side="left", padx=(8, 0))
        ttk.Button(acciones, text="Cambiar cuenta", style="Secundario.TButton", command=self.aplicacion.cambiarCuenta).pack(side="left", padx=(8, 0))
        ttk.Button(acciones, text="Cerrar sesion", style="Peligro.TButton", command=self._confirmarCierre).pack(side="left", padx=(8, 0))

    def _construirBuscador(self) -> None:
        """Campo de busqueda, boton y filtro de contenido para adultos."""
        contenedor = ttk.Frame(self)
        contenedor.pack(fill="x", padx=28, pady=(22, 14))

        fila = ttk.Frame(contenedor)
        fila.pack(fill="x")

        self.campoBusqueda = ttk.Entry(fila, style="Buscador.TEntry", font=("Segoe UI", 12))
        self.campoBusqueda.pack(side="left", fill="x", expand=True)
        self.campoBusqueda.bind("<Return>", lambda _evento: self.buscar())
        self.campoBusqueda.focus_set()

        ttk.Button(fila, text="Buscar", style="Primario.TButton", command=self.buscar).pack(side="left", padx=(10, 0))
        ttk.Button(fila, text="Limpiar", style="Secundario.TButton", command=self.mostrarNovedades).pack(side="left", padx=(8, 0))

        pie = ttk.Frame(contenedor)
        pie.pack(fill="x", pady=(10, 0))

        self.estado = ttk.Label(pie, text="", style="Tenue.TLabel")
        self.estado.pack(side="left")

        # El interruptor de +18 solo existe si la cuenta declara 18 anios o mas.
        if self.sesion.esAdulto:
            self.incluirAdulto = tk.BooleanVar(value=False)
            ttk.Checkbutton(
                pie,
                text="Incluir contenido +18",
                variable=self.incluirAdulto,
                command=self.refrescar,
            ).pack(side="right")
        else:
            self.incluirAdulto = tk.BooleanVar(value=False)
            ttk.Label(
                pie,
                text=f"Cuenta de {self.sesion.edad} anios: el contenido +18 esta oculto.",
                style="Tenue.TLabel",
            ).pack(side="right")

    # -------------------------------------------------------------------- acciones
    def _verAdulto(self) -> bool:
        """El material +18 solo se muestra si la cuenta es adulta y lo pidio."""
        return self.sesion.esAdulto and bool(self.incluirAdulto.get())

    def buscar(self) -> None:
        """Ejecuta la busqueda escrita en el campo y pinta los resultados."""
        termino = self.campoBusqueda.get().strip()
        if not termino:
            self.mostrarNovedades()
            return

        self.viendoMisDocumentos = False
        self.botonMisDocumentos.configure(text="Mis documentos")
        try:
            resultados = buscador.buscar(termino, self._verAdulto())
        except buscador.ErrorBusqueda as error:
            messagebox.showerror("Bexar", str(error), parent=self)
            return

        cantidad = len(resultados)
        plural = "resultado" if cantidad == 1 else "resultados"
        self.estado.configure(text=f"{cantidad} {plural} para “{termino}”")
        self._dibujarResultados(resultados, vacio=f"No encontramos nada para “{termino}”.")

    def mostrarNovedades(self) -> None:
        """Listado inicial con lo ultimo que publico la comunidad."""
        self.viendoMisDocumentos = False
        self.botonMisDocumentos.configure(text="Mis documentos")
        self.campoBusqueda.delete(0, "end")
        try:
            resultados = buscador.documentosRecientes(self._verAdulto())
            total = buscador.contarDocumentos(self._verAdulto())
        except buscador.ErrorBusqueda as error:
            messagebox.showerror("Bexar", str(error), parent=self)
            return

        self.estado.configure(text=f"{total} documentos .bex indexados. Ultimas novedades:")
        self._dibujarResultados(resultados, vacio="Todavia no hay documentos. Creá el primero con Crear .Bex.")

    def alternarMisDocumentos(self) -> None:
        """Cambia entre el buscador general y la lista de documentos propios."""
        if self.viendoMisDocumentos:
            self.mostrarNovedades()
            return

        try:
            filas = documentos.listarDocumentosDeUsuario(self.sesion.usuarioId)
        except documentos.ErrorDocumento as error:
            messagebox.showerror("Bexar", str(error), parent=self)
            return

        self.viendoMisDocumentos = True
        self.botonMisDocumentos.configure(text="Volver al buscador")
        self.campoBusqueda.delete(0, "end")
        self.estado.configure(text=f"Tus documentos: {len(filas)}")

        resultados = [
            buscador.Resultado(
                documentoId=fila["id"],
                titulo=fila["titulo"],
                autorCorreo=fila["autorCorreo"],
                etiquetas=fila["etiquetas"],
                adulto=bool(fila["adulto"]),
                fragmento=fila["contenido"][:220],
                actualizadoEn=fila["actualizadoEn"],
            )
            for fila in filas
        ]
        self._dibujarResultados(resultados, vacio="Todavia no creaste ningun documento .bex.")

    def refrescar(self) -> None:
        """Repite la vista actual, por ejemplo al tocar el filtro +18."""
        if self.viendoMisDocumentos:
            self.viendoMisDocumentos = False
            self.alternarMisDocumentos()
        elif self.campoBusqueda.get().strip():
            self.buscar()
        else:
            self.mostrarNovedades()

    def _confirmarCierre(self) -> None:
        """Pide confirmacion antes de terminar la sesion."""
        if messagebox.askyesno("Bexar", "Cerrar la sesion actual?", parent=self):
            self.aplicacion.cerrarSesion()

    # --------------------------------------------------------------- presentacion
    def _dibujarResultados(self, resultados: list[buscador.Resultado], vacio: str) -> None:
        """Reconstruye la lista de tarjetas del area de resultados."""
        self.areaResultados.limpiar()
        self.areaResultados.irArriba()

        if not resultados:
            ttk.Label(self.areaResultados.contenido, text=vacio, style="Subtitulo.TLabel").pack(anchor="w", pady=20)
            return

        for resultado in resultados:
            self._dibujarTarjeta(resultado)

    def _dibujarTarjeta(self, resultado: buscador.Resultado) -> None:
        """Dibuja un resultado con su titulo, datos, fragmento y acciones."""
        tarjeta = ttk.Frame(self.areaResultados.contenido, style="Tarjeta.TFrame", padding=16)
        tarjeta.pack(fill="x", pady=(0, 10))

        cabecera = ttk.Frame(tarjeta, style="Tarjeta.TFrame")
        cabecera.pack(fill="x")

        titulo = ttk.Label(cabecera, text=resultado.titulo, style="TituloTarjeta.TLabel", cursor="hand2")
        titulo.pack(side="left")
        titulo.bind("<Button-1>", lambda _evento: self._abrirDocumento(resultado.documentoId))

        if resultado.adulto:
            ttk.Label(cabecera, text="+18", style="AdultoTarjeta.TLabel").pack(side="left", padx=(10, 0))

        datos = f"{resultado.autorCorreo}  ·  {formatearFecha(resultado.actualizadoEn)}"
        if resultado.etiquetas:
            datos += f"  ·  {resultado.etiquetas}"
        ttk.Label(tarjeta, text=datos, style="TenueTarjeta.TLabel").pack(anchor="w", pady=(3, 8))

        fragmento = ttk.Label(tarjeta, text=resultado.fragmento, style="TextoTarjeta.TLabel", justify="left", wraplength=700)
        fragmento.pack(anchor="w", fill="x")
        # El texto se reajusta al ancho real de la ventana.
        tarjeta.bind("<Configure>", lambda evento: fragmento.configure(wraplength=max(evento.width - 40, 320)))

        acciones = ttk.Frame(tarjeta, style="Tarjeta.TFrame")
        acciones.pack(anchor="w", pady=(10, 0))
        ttk.Button(acciones, text="Abrir", style="TarjetaAccion.TButton", command=lambda: self._abrirDocumento(resultado.documentoId)).pack(side="left")

        if resultado.autorCorreo == self.sesion.correo:
            ttk.Button(acciones, text="Editar", style="TarjetaAccion.TButton", command=lambda: self.aplicacion.abrirCreador(resultado.documentoId)).pack(side="left", padx=(8, 0))
            ttk.Button(acciones, text="Borrar", style="TarjetaPeligro.TButton", command=lambda: self._borrar(resultado)).pack(side="left", padx=(8, 0))

    def _abrirDocumento(self, documentoId: int) -> None:
        """Abre el documento completo en una ventana aparte."""
        try:
            fila = documentos.obtenerDocumento(documentoId)
        except documentos.ErrorDocumento as error:
            messagebox.showerror("Bexar", str(error), parent=self)
            return
        if fila is None:
            messagebox.showinfo("Bexar", "El documento ya no existe.", parent=self)
            self.refrescar()
            return
        VentanaDocumento(self, fila)

    def _borrar(self, resultado: buscador.Resultado) -> None:
        """Borra un documento propio previa confirmacion."""
        if not messagebox.askyesno("Bexar", f"Borrar “{resultado.titulo}”?", parent=self):
            return
        try:
            documentos.eliminarDocumento(resultado.documentoId, self.sesion)
        except documentos.ErrorDocumento as error:
            messagebox.showerror("Bexar", str(error), parent=self)
            return
        self.refrescar()


class VentanaDocumento(tk.Toplevel):
    """Lector de un documento .bex completo."""

    def __init__(self, maestro: tk.Misc, fila) -> None:
        super().__init__(maestro)

        self.title(f"Bexar - {fila['titulo']}")
        self.configure(bg=PALETA["fondo"])
        self.geometry("760x560")
        self.minsize(520, 380)

        EncabezadoBexar(self, "Documento .bex").pack(fill="x")

        cuerpo = ttk.Frame(self, padding=24)
        cuerpo.pack(fill="both", expand=True)

        cabecera = ttk.Frame(cuerpo)
        cabecera.pack(fill="x")
        ttk.Label(cabecera, text=fila["titulo"], style="Titulo.TLabel", wraplength=680, justify="left").pack(side="left", anchor="w")
        if fila["adulto"]:
            ttk.Label(cabecera, text="+18", foreground=PALETA["adulto"], font=("Segoe UI", 10, "bold")).pack(side="left", padx=(12, 0))

        datos = f"{fila['autorCorreo']}  ·  {formatearFecha(fila['actualizadoEn'])}"
        if fila["etiquetas"]:
            datos += f"  ·  {fila['etiquetas']}"
        ttk.Label(cuerpo, text=datos, style="Tenue.TLabel").pack(anchor="w", pady=(6, 14))

        # El boton se ancla abajo antes que el texto para que no lo desplace.
        ttk.Button(cuerpo, text="Cerrar", style="Secundario.TButton", command=self.destroy).pack(side="bottom", anchor="e", pady=(14, 0))

        marcoTexto = ttk.Frame(cuerpo)
        marcoTexto.pack(fill="both", expand=True)

        texto = tk.Text(
            marcoTexto,
            wrap="word",
            height=10,
            bg=PALETA["panelSuave"],
            fg=PALETA["texto"],
            insertbackground=PALETA["texto"],
            relief="flat",
            padx=16,
            pady=14,
            font=("Segoe UI", 11),
        )
        barra = ttk.Scrollbar(marcoTexto, orient="vertical", command=texto.yview, style="Vertical.TScrollbar")
        texto.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        texto.pack(side="left", fill="both", expand=True)

        texto.insert("1.0", fila["contenido"])
        # Solo lectura: se deshabilita despues de cargar el contenido.
        texto.configure(state="disabled")
