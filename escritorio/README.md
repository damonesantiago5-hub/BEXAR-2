# Bexar

Buscador de escritorio con documentos `.bex`, acceso por código enviado al correo y
filtro de contenido +18. **No es una web**: es una aplicación de Windows hecha con
Python y Tkinter, sin navegador, sin servidor y sin dependencias externas.

## Requisitos

- Python 3.10 o superior (probado en 3.12).
- Nada más. Todo sale de la librería estándar: `tkinter` para la interfaz,
  `sqlite3` para el índice y `smtplib` para el correo.

## Cómo se ejecuta

Doble clic en `iniciar.bat`, o desde una consola:

```
python main.py
```

## Cómo funciona el acceso

El ingreso tiene dos pasos:

1. **Correo y contraseña.** La contraseña se guarda con PBKDF2-HMAC-SHA256
   (200.000 iteraciones y sal aleatoria por usuario). Nunca se guarda en claro.
2. **Código de un solo uso.** Se generan 6 dígitos con el generador criptográfico
   del sistema, se envían al correo de la cuenta y solo se guarda su hash.
   El código vence a los 10 minutos, admite 5 intentos, se anula al usarse y
   pedir uno nuevo invalida el anterior. Entre envío y envío hay que esperar 60
   segundos.

### Modo local

Si todavía no cargaste un servidor de correo, Bexar arranca en **modo local**:
el código aparece en la propia pantalla en vez de viajar por mail. Sirve para
usar la aplicación desde el primer minuto y para probar sin conexión.

### Enviar los códigos por Gmail

En la pantalla de acceso, botón **Configurar correo**:

| Campo | Valor para Gmail |
|---|---|
| Servidor SMTP | `smtp.gmail.com` |
| Puerto | `587` |
| Usuario | tu dirección de Gmail |
| Contraseña | una **contraseña de aplicación**, no la de tu cuenta |
| STARTTLS | activado |

La contraseña de aplicación se saca en *Cuenta de Google → Seguridad →
Verificación en dos pasos → Contraseñas de aplicaciones*. Google no acepta la
contraseña normal desde programas externos.

## El filtro +18

Google **no** comparte la edad de una cuenta con aplicaciones de terceros, así que
Bexar pide la fecha de nacimiento al registrarse y trabaja con ese dato:

- Menos de 13 años: no se puede crear la cuenta.
- Menos de 18: el contenido marcado +18 no aparece en las búsquedas ni en las
  novedades, y la opción de publicarlo queda bloqueada en el editor.
- 18 o más: aparece la casilla *Incluir contenido +18*, apagada por defecto.

El filtro se aplica en la consulta SQL, no ocultando resultados en pantalla: un
documento +18 nunca sale de la base para una cuenta menor de edad.

## Documentos `.bex`

Cada documento que alguien publica se guarda de dos formas:

- Un archivo `datos/documentos/<id>.bex`, que es JSON y se puede compartir suelto.
- Una fila en SQLite que alimenta el índice de búsqueda.

Formato del archivo:

```json
{
  "formato": "Bex",
  "version": 1,
  "id": "2704882abc4d4f0ea52bf4012863e43c",
  "titulo": "Historia del ajedrez",
  "autor": "sofia@bexar.com",
  "etiquetas": ["historia", "juegos"],
  "adulto": false,
  "creadoEn": "2026-08-21T20:25:11+00:00",
  "actualizadoEn": "2026-08-21T20:25:11+00:00",
  "contenido": "El ajedrez nació en la India..."
}
```

Desde **Crear .Bex** también se puede **Importar .bex** para meter al buscador un
archivo que te hayan pasado.

## El buscador

Usa el índice de texto completo FTS5 de SQLite:

- Ordena por relevancia con bm25, dándole más peso al título (×10) y a las
  etiquetas (×5) que al cuerpo del texto.
- Busca por prefijo: escribir `coci` encuentra `cocina`.
- Ignora acentos y mayúsculas.
- Cada palabra que escribís se entrecomilla antes de consultar, así que ningún
  símbolo raro rompe la consulta.
- Si el SQLite de la máquina no trajera FTS5, cae solo a una búsqueda con `LIKE`.

## Estructura

```
bexar/
  main.py                    punto de entrada
  iniciar.bat                lanzador sin consola
  bexar/
    config.py                rutas y configuración SMTP
    seguridad.py             hashing, códigos, validaciones
    db.py                    esquema SQLite e índice FTS5
    correo.py                envío por SMTP
    cuentas.py               registro, login y sesión
    documentos.py            formato .bex
    buscador.py              consultas y filtro +18
    ui/
      base.py                paleta, estilos y widgets comunes
      app.py                 ventana principal y navegación
      pantalla_acceso.py     ingreso, registro y código
      pantalla_buscador.py   buscador y lector de documentos
      pantalla_crear.py      editor Crear .Bex
  datos/                     se crea sola al primer arranque
    bexar.db                 usuarios, códigos e índice
    config.json              credenciales SMTP
    documentos/              los archivos .bex
```

## Alcance actual

Bexar guarda todo en la carpeta `datos/` de esta máquina. Varias personas pueden
tener su cuenta y ver los documentos de las demás **si comparten esa carpeta**
(la misma PC, o una carpeta de red). Para que sea público de verdad entre
computadoras distintas haría falta un servidor central, que es el paso siguiente
y no está incluido acá.

Un detalle a tener en cuenta: `datos/config.json` guarda la contraseña de
aplicación del SMTP en texto plano, como hace cualquier cliente de correo de
escritorio. No compartas esa carpeta si tiene tus credenciales cargadas.

## Capturas

| Acceso | Código de un solo uso |
|---|---|
| ![Acceso](capturas/01-acceso.png) | ![Código](capturas/02-codigo.png) |

| Buscador | Crear .Bex |
|---|---|
| ![Buscador](capturas/03-buscador.png) | ![Crear .Bex](capturas/04-crear.png) |
