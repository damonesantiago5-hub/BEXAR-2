"""Piezas visuales comunes de Bexar: paleta, estilos y widgets reutilizables."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

# Paleta oscura de la marca. Se define en un solo lugar para que todas las
# pantallas se vean iguales.
PALETA = {
    "fondo": "#0e1015",
    "panel": "#171a22",
    "panelSuave": "#1e222c",
    "borde": "#2a303c",
    "texto": "#e7e9ef",
    "textoTenue": "#98a1b3",
    "acento": "#4c8dff",
    "acentoFuerte": "#2f6fe0",
    "peligro": "#ff5f56",
    "exito": "#3ecf8e",
    "adulto": "#ff8a4c",
}

FAMILIA = "Segoe UI"
FUENTE_MARCA = (FAMILIA, 17, "bold")
FUENTE_TITULO = (FAMILIA, 20, "bold")
FUENTE_SUBTITULO = (FAMILIA, 11)
FUENTE_NORMAL = (FAMILIA, 10)
FUENTE_PEQUENA = (FAMILIA, 9)
FUENTE_CODIGO = ("Consolas", 24, "bold")


def aplicarEstilos(raiz: tk.Misc) -> ttk.Style:
    """Configura el tema oscuro de la aplicacion sobre el motor ttk."""
    estilo = ttk.Style(raiz)
    # clam es el unico tema de ttk que deja repintar bordes y fondos a gusto.
    estilo.theme_use("clam")

    estilo.configure(".", background=PALETA["fondo"], foreground=PALETA["texto"], font=FUENTE_NORMAL)
    estilo.configure("TFrame", background=PALETA["fondo"])
    estilo.configure("Panel.TFrame", background=PALETA["panel"])
    estilo.configure("Tarjeta.TFrame", background=PALETA["panelSuave"])
    estilo.configure("Separador.TFrame", background=PALETA["borde"])

    estilo.configure("TLabel", background=PALETA["fondo"], foreground=PALETA["texto"])
    estilo.configure("Marca.TLabel", background=PALETA["panel"], foreground=PALETA["texto"], font=FUENTE_MARCA)
    estilo.configure("MarcaTenue.TLabel", background=PALETA["panel"], foreground=PALETA["textoTenue"], font=FUENTE_PEQUENA)
    estilo.configure("Titulo.TLabel", font=FUENTE_TITULO)
    estilo.configure("Subtitulo.TLabel", foreground=PALETA["textoTenue"], font=FUENTE_SUBTITULO)
    estilo.configure("Tenue.TLabel", foreground=PALETA["textoTenue"], font=FUENTE_PEQUENA)
    estilo.configure("Error.TLabel", foreground=PALETA["peligro"], font=FUENTE_PEQUENA)
    estilo.configure("Exito.TLabel", foreground=PALETA["exito"], font=FUENTE_PEQUENA)
    estilo.configure("Codigo.TLabel", foreground=PALETA["acento"], font=FUENTE_CODIGO)

    # Etiquetas dentro de tarjetas de resultado.
    estilo.configure("TituloTarjeta.TLabel", background=PALETA["panelSuave"], foreground=PALETA["texto"], font=(FAMILIA, 12, "bold"))
    estilo.configure("TextoTarjeta.TLabel", background=PALETA["panelSuave"], foreground=PALETA["texto"], font=FUENTE_NORMAL)
    estilo.configure("TenueTarjeta.TLabel", background=PALETA["panelSuave"], foreground=PALETA["textoTenue"], font=FUENTE_PEQUENA)
    estilo.configure("AdultoTarjeta.TLabel", background=PALETA["panelSuave"], foreground=PALETA["adulto"], font=(FAMILIA, 9, "bold"))

    estilo.configure(
        "Primario.TButton",
        background=PALETA["acento"],
        foreground="#ffffff",
        borderwidth=0,
        focuscolor=PALETA["acento"],
        padding=(16, 9),
        font=(FAMILIA, 10, "bold"),
    )
    estilo.map(
        "Primario.TButton",
        background=[("pressed", PALETA["acentoFuerte"]), ("active", PALETA["acentoFuerte"]), ("disabled", PALETA["borde"])],
        foreground=[("disabled", PALETA["textoTenue"])],
    )

    estilo.configure(
        "Secundario.TButton",
        background=PALETA["panelSuave"],
        foreground=PALETA["texto"],
        borderwidth=0,
        focuscolor=PALETA["panelSuave"],
        padding=(14, 8),
    )
    estilo.map(
        "Secundario.TButton",
        background=[("pressed", PALETA["borde"]), ("active", PALETA["borde"]), ("disabled", PALETA["panel"])],
        foreground=[("disabled", PALETA["textoTenue"])],
    )

    estilo.configure(
        "Peligro.TButton",
        background=PALETA["panelSuave"],
        foreground=PALETA["peligro"],
        borderwidth=0,
        focuscolor=PALETA["panelSuave"],
        padding=(14, 8),
    )
    estilo.map("Peligro.TButton", background=[("active", PALETA["borde"])])

    # Los botones de una tarjeta necesitan un fondo mas claro que la tarjeta
    # misma, si no se confunden con ella.
    estilo.configure(
        "TarjetaAccion.TButton",
        background=PALETA["borde"],
        foreground=PALETA["texto"],
        borderwidth=0,
        focuscolor=PALETA["borde"],
        padding=(13, 6),
    )
    estilo.map("TarjetaAccion.TButton", background=[("pressed", PALETA["acentoFuerte"]), ("active", PALETA["acento"])])

    estilo.configure(
        "TarjetaPeligro.TButton",
        background=PALETA["borde"],
        foreground=PALETA["peligro"],
        borderwidth=0,
        focuscolor=PALETA["borde"],
        padding=(13, 6),
    )
    estilo.map("TarjetaPeligro.TButton", background=[("active", PALETA["peligro"])], foreground=[("active", "#ffffff")])

    # Los enlaces viven dentro de los paneles, asi que copian su fondo para
    # que no se les vea el rectangulo del boton.
    estilo.configure(
        "Enlace.TButton",
        background=PALETA["panel"],
        foreground=PALETA["acento"],
        borderwidth=0,
        relief="flat",
        focuscolor=PALETA["panel"],
        padding=(2, 2),
        font=FUENTE_PEQUENA,
    )
    estilo.map(
        "Enlace.TButton",
        background=[("active", PALETA["panel"]), ("pressed", PALETA["panel"])],
        foreground=[("active", PALETA["texto"])],
    )

    estilo.configure(
        "TEntry",
        fieldbackground=PALETA["panelSuave"],
        background=PALETA["panelSuave"],
        foreground=PALETA["texto"],
        insertcolor=PALETA["texto"],
        bordercolor=PALETA["borde"],
        lightcolor=PALETA["borde"],
        darkcolor=PALETA["borde"],
        borderwidth=1,
        padding=8,
    )
    estilo.map("TEntry", bordercolor=[("focus", PALETA["acento"])], lightcolor=[("focus", PALETA["acento"])])

    estilo.configure(
        "Buscador.TEntry",
        fieldbackground=PALETA["panelSuave"],
        foreground=PALETA["texto"],
        insertcolor=PALETA["texto"],
        bordercolor=PALETA["borde"],
        lightcolor=PALETA["borde"],
        darkcolor=PALETA["borde"],
        borderwidth=1,
        padding=11,
    )
    estilo.map("Buscador.TEntry", bordercolor=[("focus", PALETA["acento"])], lightcolor=[("focus", PALETA["acento"])])

    estilo.configure(
        "TCheckbutton",
        background=PALETA["fondo"],
        foreground=PALETA["texto"],
        indicatorcolor=PALETA["panelSuave"],
        focuscolor=PALETA["fondo"],
    )
    estilo.map(
        "TCheckbutton",
        background=[("active", PALETA["fondo"])],
        indicatorcolor=[("selected", PALETA["acento"])],
    )

    estilo.configure(
        "Vertical.TScrollbar",
        background=PALETA["panelSuave"],
        troughcolor=PALETA["fondo"],
        bordercolor=PALETA["fondo"],
        arrowcolor=PALETA["textoTenue"],
        borderwidth=0,
    )
    estilo.map("Vertical.TScrollbar", background=[("active", PALETA["borde"])])

    return estilo


class EncabezadoBexar(ttk.Frame):
    """Barra superior con la marca Bexar. Va en todas las pantallas de la app."""

    def __init__(self, maestro: tk.Misc, subtitulo: str = "") -> None:
        super().__init__(maestro, style="Panel.TFrame")

        contenedor = ttk.Frame(self, style="Panel.TFrame")
        contenedor.pack(fill="x", padx=20, pady=12)

        marca = ttk.Frame(contenedor, style="Panel.TFrame")
        marca.pack(side="left")

        self._dibujarLogotipo(marca)
        ttk.Label(marca, text="Bexar", style="Marca.TLabel").pack(side="left", padx=(9, 0))
        if subtitulo:
            ttk.Label(marca, text=subtitulo, style="MarcaTenue.TLabel").pack(side="left", padx=(12, 0), pady=(4, 0))

        # Zona libre para que cada pantalla agregue sus botones a la derecha.
        self.zonaAcciones = ttk.Frame(contenedor, style="Panel.TFrame")
        self.zonaAcciones.pack(side="right")

        ttk.Frame(self, style="Separador.TFrame", height=1).pack(fill="x")

    def _dibujarLogotipo(self, maestro: tk.Misc) -> None:
        """Dibuja el cuadrado con la B del isotipo de la empresa."""
        lienzo = tk.Canvas(maestro, width=28, height=28, highlightthickness=0, bg=PALETA["panel"])
        lienzo.pack(side="left")
        lienzo.create_rectangle(2, 2, 26, 26, fill=PALETA["acento"], outline="")
        lienzo.create_text(14, 14, text="B", fill="#ffffff", font=(FAMILIA, 14, "bold"))


class MarcoDesplazable(ttk.Frame):
    """Area con barra de desplazamiento vertical; los hijos van dentro de .contenido."""

    def __init__(self, maestro: tk.Misc) -> None:
        super().__init__(maestro)

        self._lienzo = tk.Canvas(self, bg=PALETA["fondo"], highlightthickness=0, bd=0)
        barra = ttk.Scrollbar(self, orient="vertical", command=self._lienzo.yview, style="Vertical.TScrollbar")
        self._lienzo.configure(yscrollcommand=barra.set)

        barra.pack(side="right", fill="y")
        self._lienzo.pack(side="left", fill="both", expand=True)

        self.contenido = ttk.Frame(self._lienzo)
        self._ventana = self._lienzo.create_window((0, 0), window=self.contenido, anchor="nw")

        self.contenido.bind("<Configure>", self._alCambiarContenido)
        self._lienzo.bind("<Configure>", self._alCambiarLienzo)
        # La rueda solo se escucha mientras el puntero esta encima de esta area.
        self._lienzo.bind("<Enter>", lambda _evento: self._lienzo.bind_all("<MouseWheel>", self._alGirarRueda))
        self._lienzo.bind("<Leave>", lambda _evento: self._lienzo.unbind_all("<MouseWheel>"))

    def _alCambiarContenido(self, _evento: tk.Event) -> None:
        self._lienzo.configure(scrollregion=self._lienzo.bbox("all"))

    def _alCambiarLienzo(self, evento: tk.Event) -> None:
        # El contenido siempre ocupa el ancho disponible para que el texto se ajuste.
        self._lienzo.itemconfigure(self._ventana, width=evento.width)

    def _alGirarRueda(self, evento: tk.Event) -> None:
        self._lienzo.yview_scroll(int(-evento.delta / 120), "units")

    def irArriba(self) -> None:
        """Vuelve al principio de la lista, util al mostrar resultados nuevos."""
        self._lienzo.yview_moveto(0)

    def limpiar(self) -> None:
        """Borra todo lo que haya dentro del area desplazable."""
        for hijo in self.contenido.winfo_children():
            hijo.destroy()


def crearCampo(maestro: tk.Misc, etiqueta: str, oculto: bool = False, ancho: int = 34) -> ttk.Entry:
    """Crea una etiqueta con su campo de texto y devuelve el campo."""
    ttk.Label(maestro, text=etiqueta, style="Tenue.TLabel").pack(anchor="w", pady=(12, 4))
    campo = ttk.Entry(maestro, width=ancho, show="*" if oculto else "")
    campo.pack(fill="x")
    return campo
