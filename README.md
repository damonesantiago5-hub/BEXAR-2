# Bexar

Buscador con documentos `.bex`, acceso en dos pasos y filtro de contenido +18.

Hay **dos versiones** en este repositorio:

| Versión | Dónde está | Para qué sirve |
|---|---|---|
| **Web** | la raíz (`index.html`, `api/`) | Se sube a Vercel y queda una URL que le podés pasar a cualquiera |
| **Escritorio** | [`escritorio/`](escritorio/) | Programa de Windows en Python, sin navegador ni servidor |

![Pantalla de acceso](capturas/01-acceso.png)

---

## Poner Bexar online en Vercel

Estos pasos dejan la URL funcionando. Los primeros cuatro alcanzan para verla andando.

### 1. Importar el repositorio

1. Entrá a [vercel.com/new](https://vercel.com/new).
2. Elegí este repositorio de GitHub e importalo.
3. **No toques ninguna opción de build.** Bexar no necesita compilarse: Vercel sirve
   el `index.html` de la raíz y convierte cada archivo de `api/` en una función.
4. Apretá **Deploy**.

Cuando termina, la URL ya abre y se puede usar. Va a mostrar un cartel amarillo
avisando que está en **modo demo**.

### 2. Qué es el modo demo

Sin base de datos conectada, Bexar guarda todo en la memoria del servidor. Sirve
para probar, pero:

- las cuentas y los documentos **se borran solos** cada tanto;
- dos personas pueden no ver lo mismo, porque Vercel levanta varias instancias.

Para que sea de verdad, seguí con el paso 3.

### 3. Conectar la base de datos (gratis)

1. En tu proyecto de Vercel entrá a la pestaña **Storage**.
2. **Create Database** → elegí **Neon** (Postgres) → plan gratuito.
3. Conectala al proyecto. Vercel crea sola la variable `DATABASE_URL`.
4. Andá a **Deployments**, abrí el último y tocá **Redeploy**.

Listo: el cartel de modo demo desaparece y los documentos quedan guardados para
siempre y compartidos por todas las personas que entren. Las tablas y el índice
de búsqueda se crean solos la primera vez.

### 4. Fijar el secreto de las sesiones

En **Settings → Environment Variables** agregá:

| Variable | Valor |
|---|---|
| `BEXAR_SECRETO` | cualquier texto largo y al azar (40+ caracteres) |

Sin esta variable Bexar igual funciona, pero genera un secreto nuevo cada vez que
el servidor se reinicia y las sesiones abiertas se cierran solas. Volvé a hacer
**Redeploy** después de agregarla.

### 5. (Opcional) Que los códigos lleguen por mail

Mientras no configures esto, el código aparece **en la pantalla**. Es cómodo para
arrancar, pero ojo: mientras esté así, el código no agrega seguridad real, porque
quien tenga la contraseña lo ve igual.

Para mandarlos por correo:

1. Creá una cuenta gratis en [resend.com](https://resend.com) (100 mails por día).
2. Generá una API key.
3. En Vercel agregá la variable `RESEND_API_KEY` con esa clave.
4. Redeploy.

Desde ahí el código deja de mostrarse y llega al mail de cada persona. Si algo
falla en el envío, Bexar **no** muestra el código igual: devuelve un error claro.
Para volver al modo anterior, borrá la variable.

Si tenés dominio propio y lo verificás en Resend, agregá también
`BEXAR_REMITENTE` con algo como `Bexar <hola@tudominio.com>`.

---

## Variables de entorno

| Variable | Obligatoria | Para qué |
|---|---|---|
| `DATABASE_URL` | No, pero sí para guardar de verdad | Postgres de Neon. Sin ella, modo demo en memoria |
| `BEXAR_SECRETO` | Recomendada | Firma los tokens de sesión |
| `RESEND_API_KEY` | No | Envía los códigos por correo en vez de mostrarlos |
| `BEXAR_REMITENTE` | No | Remitente de los mails. Por defecto usa el de pruebas de Resend |

---

## Cómo se usa

![Buscador](capturas/03-buscador.png)

1. **Crear cuenta** con correo, contraseña y fecha de nacimiento.
2. **Entrar**: primero la contraseña, después el código de 6 dígitos.
3. **Crear .Bex**: escribís un documento con título, etiquetas y contenido. Queda
   indexado y cualquiera lo puede encontrar.
4. **Buscar**: escribís y Bexar ordena por relevancia.

![Crear .Bex](capturas/04-crear.png)

### El filtro +18

Google **no** comparte la edad de una cuenta con aplicaciones de terceros. Por eso
Bexar pide la fecha de nacimiento al registrarse y trabaja con ese dato:

- menos de 13 años: no se puede crear la cuenta;
- menos de 18: el contenido +18 no aparece y no se puede publicar;
- 18 o más: aparece la casilla *Incluir contenido +18*, apagada por defecto.

El filtro se aplica en la consulta SQL del servidor, no escondiendo cosas en el
navegador: un documento +18 nunca sale del servidor para una cuenta menor de edad,
ni aunque alguien manipule la dirección.

---

## Cómo funciona por dentro

- **Contraseñas**: PBKDF2-HMAC-SHA256, 200.000 iteraciones, sal distinta por
  usuario. Nunca se guardan en claro.
- **Códigos**: 6 dígitos generados con el generador criptográfico del sistema
  (`crypto.randomInt`). En la base solo queda el hash. Vencen a los 10 minutos,
  admiten 5 intentos, son de un solo uso y hay 60 segundos entre envíos.
- **Sesiones**: token firmado con HMAC-SHA256, sin estado en el servidor.
- **Buscador**: índice de texto completo de Postgres, con más peso en el título
  que en las etiquetas, y más en las etiquetas que en el cuerpo. Busca por
  prefijo (`coci` encuentra `cocina`) e ignora acentos.
- **Contenido de terceros**: todo lo que escriben las personas se inserta en la
  página con `textContent`, nunca con `innerHTML`.

### Estructura

```
index.html          la aplicación web entera (una sola página)
estilos.css
app.js
api/
  auth.js           registro, ingreso, reenvío y verificación del código
  documentos.js     crear, listar y borrar documentos .bex
  buscar.js         búsqueda y novedades, con el filtro +18
  estado.js         informa si hay base de datos y correo configurados
  _lib/             seguridad, acceso a datos, correo y utilidades HTTP
dev/                servidor y pruebas para trabajar en la máquina
escritorio/         la versión de escritorio en Python
```

---

## Trabajar en la máquina

No hace falta instalar nada para el modo demo:

```bash
npm run dev          # http://localhost:3000
node dev/prueba.js   # 42 pruebas de la API de punta a punta
```

Para probar contra una base real, definí `DATABASE_URL` antes de levantar el
servidor (y ahí sí corré `npm install`).

---

## La versión de escritorio

En [`escritorio/`](escritorio/) está Bexar como programa de Windows: Python +
Tkinter, sin navegador ni servidor, arranca en un segundo y usa unos 60 MB de
memoria. Guarda todo en su propia carpeta `datos/`. Las instrucciones están en
[`escritorio/README.md`](escritorio/README.md).

Las dos versiones comparten las mismas reglas: el mismo acceso en dos pasos, el
mismo formato `.bex` y el mismo filtro +18.
