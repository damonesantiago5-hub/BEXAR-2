"""Editor de documentos .bex: crear uno nuevo o modificar uno propio."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .. import documentos
from ..cuentas import Sesion
from .base import PALETA, EncabezadoBexar


class VentanaCrearBex(tk.Toplevel):
    """Ventana Crear .Bex. Si recibe un documentoId funciona como editor."""

    def __init__(self, maestro: tk.Misc, sesion: Sesion, alGuardar, documentoId: int | None = None) -> None:
        super().__init__(maestro)
        self.sesion = sesion
        self.alGuardar = alGuardar
        self.documentoId = documentoId

        esEdicion = documentoId is not None
        self.title("Bexar - Editar .Bex" if esEdicion else "Bexar - Crear .Bex")
        self.configure(bg=PALETA["fondo"])
        self.geometry("820x640")
        self.minsize(560, 460)

        EncabezadoBexar(self, "Editar documento" if esEdicion else "Nuevo documento").pack(fill="x")

        cuerpo = ttk.Frame(self, padding=24)
        cuerpo.pack(fill="both", expand=True)

        ttk.Label(cuerpo, text="Crear .Bex", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(
            cuerpo,
            text="Lo que escribas queda indexado y cualquiera de Bexar puede encontrarlo.",
            style="Subtitulo.TLabel",
        ).pack(anchor="w", pady=(4, 16))

        self.campoTitulo = self._crearCampo(cuerpo, "Titulo")
        self.campoEtiquetas = self._crearCampo(cuerpo, "Etiquetas separadas por coma (opcional)")

        self.marcaAdulto = tk.BooleanVar(value=False)
        casilla = ttk.Checkbutton(cuerpo, text="Marcar como contenido +18", variable=self.marcaAdulto)
        casilla.pack(anchor="w", pady=(14, 0))
        if not sesion.esAdulto:
            # Una cuenta menor de edad no puede publicar material para adultos.
            casilla.configure(state="disabled")
            ttk.Label(cuerpo, text="Tu cuenta es menor de 18: esta opcion esta bloqueada.", style="Tenue.TLabel").pack(anchor="w", pady=(4, 0))

        ttk.Label(cuerpo, text="Contenido", style="Tenue.TLabel").pack(anchor="w", pady=(16, 4))

        # Los botones y el aviso se anclan abajo antes de crear el editor: asi el
        # area de texto es la que cede espacio al achicar la ventana y nunca los tapa.
        botones = ttk.Frame(cuerpo)
        botones.pack(side="bottom", fill="x", pady=(14, 0))
        ttk.Button(botones, text="Guardar documento", style="Primario.TButton", command=self._guardar).pack(side="right")
        ttk.Button(botones, text="Cancelar", style="Secundario.TButton", command=self.destroy).pack(side="right", padx=(0, 8))
        ttk.Button(botones, text="Importar .bex", style="Secundario.TButton", command=self._importar).pack(side="left")

        self.aviso = ttk.Label(cuerpo, text="", style="Error.TLabel", wraplength=740, justify="left")
        self.aviso.pack(side="bottom", anchor="w", fill="x", pady=(10, 0))

        marcoTexto = ttk.Frame(cuerpo)
        marcoTexto.pack(fill="both", expand=True)

        self.texto = tk.Text(
            marcoTexto,
            wrap="word",
            height=8,
            bg=PALETA["panelSuave"],
            fg=PALETA["texto"],
            insertbackground=PALETA["texto"],
            relief="flat",
            padx=14,
            pady=12,
            undo=True,
            font=("Segoe UI", 11),
        )
        barra = ttk.Scrollbar(marcoTexto, orient="vertical", command=self.texto.yview, style="Vertical.TScrollbar")
        self.texto.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.texto.pack(side="left", fill="both", expand=True)

        if esEdicion:
            self._cargarDocumento(documentoId)
        self.campoTitulo.focus_set()

    def _crearCampo(self, maestro: tk.Misc, etiqueta: str) -> ttk.Entry:
        """Crea una etiqueta y su campo de una linea."""
        ttk.Label(maestro, text=etiqueta, style="Tenue.TLabel").pack(anchor="w", pady=(0, 4))
        campo = ttk.Entry(maestro)
        campo.pack(fill="x", pady=(0, 10))
        return campo

    def _cargarDocumento(self, documentoId: int) -> None:
        """Rellena el formulario con el documento que se va a editar."""
        try:
            fila = documentos.obtenerDocumento(documentoId)
        except documentos.ErrorDocumento as error:
            messagebox.showerror("Bexar", str(error), parent=self)
            self.destroy()
            return
        if fila is None:
            messagebox.showinfo("Bexar", "El documento ya no existe.", parent=self)
            self.destroy()
            return

        self.campoTitulo.insert(0, fila["titulo"])
        self.campoEtiquetas.insert(0, fila["etiquetas"])
        self.marcaAdulto.set(bool(fila["adulto"]))
        self.texto.insert("1.0", fila["contenido"])

    def _guardar(self) -> None:
        """Valida y persiste el documento, sea nuevo o una edicion."""
        titulo = self.campoTitulo.get()
        contenido = self.texto.get("1.0", "end")
        etiquetas = self.campoEtiquetas.get()
        adulto = bool(self.marcaAdulto.get())

        try:
            if self.documentoId is None:
                documentos.crearDocumento(self.sesion, titulo, contenido, etiquetas, adulto)
            else:
                documentos.actualizarDocumento(self.documentoId, self.sesion, titulo, contenido, etiquetas, adulto)
        except documentos.ErrorDocumento as error:
            self.aviso.configure(text=str(error))
            return

        self.alGuardar()
        self.destroy()

    def _importar(self) -> None:
        """Carga un archivo .bex existente dentro del formulario."""
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Bexar - Abrir documento .bex",
            filetypes=[("Documentos Bex", "*.bex"), ("Todos los archivos", "*.*")],
        )
        if not ruta:
            return

        try:
            datos = documentos.leerArchivoBex(Path(ruta))
        except documentos.ErrorDocumento as error:
            self.aviso.configure(text=str(error))
            return

        self.campoTitulo.delete(0, "end")
        self.campoTitulo.insert(0, str(datos.get("titulo", "")))
        self.campoEtiquetas.delete(0, "end")
        self.campoEtiquetas.insert(0, ", ".join(datos.get("etiquetas") or []))
        self.marcaAdulto.set(bool(datos.get("adulto", False)) and self.sesion.esAdulto)
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", str(datos.get("contenido", "")))
        self.aviso.configure(text=f"Importado desde {Path(ruta).name}. Revisá y guardá para indexarlo.", style="Exito.TLabel")
