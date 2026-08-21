// Servidor de desarrollo: imita lo que hace Vercel (archivos estaticos en la raiz
// y funciones en /api) para poder probar Bexar en la maquina sin desplegar.
//
// Uso: npm run dev  ->  http://localhost:3000

import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PUERTO = Number(process.env.PORT || 3000);

const TIPOS = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
};

/** Sirve un archivo estatico desde la raiz del proyecto. */
async function servirEstatico(ruta, respuesta) {
  const relativa = ruta === '/' ? 'index.html' : ruta.slice(1);
  // Evita que un ".." en la URL saque archivos de fuera del proyecto.
  const destino = path.resolve(RAIZ, relativa);
  if (!destino.startsWith(RAIZ)) {
    respuesta.statusCode = 403;
    respuesta.end('Prohibido');
    return;
  }

  try {
    const contenido = await readFile(destino);
    respuesta.setHeader('Content-Type', TIPOS[path.extname(destino)] || 'application/octet-stream');
    respuesta.end(contenido);
  } catch {
    respuesta.statusCode = 404;
    respuesta.end('No encontrado');
  }
}

/** Busca el modulo de /api que corresponde y ejecuta su handler. */
async function servirApi(nombre, peticion, respuesta) {
  const archivo = path.resolve(RAIZ, 'api', `${nombre}.js`);
  if (!archivo.startsWith(path.resolve(RAIZ, 'api'))) {
    respuesta.statusCode = 403;
    respuesta.end('Prohibido');
    return;
  }

  try {
    const modulo = await import(pathToFileURL(archivo).href);
    await modulo.default(peticion, respuesta);
  } catch (error) {
    if (error?.code === 'ERR_MODULE_NOT_FOUND') {
      respuesta.statusCode = 404;
      respuesta.setHeader('Content-Type', 'application/json');
      respuesta.end(JSON.stringify({ error: `No existe /api/${nombre}` }));
      return;
    }
    console.error('[dev] Fallo la funcion:', error);
    respuesta.statusCode = 500;
    respuesta.setHeader('Content-Type', 'application/json');
    respuesta.end(JSON.stringify({ error: error.message }));
  }
}

const servidor = createServer(async (peticion, respuesta) => {
  const url = new URL(peticion.url, `http://localhost:${PUERTO}`);

  if (url.pathname.startsWith('/api/')) {
    await servirApi(url.pathname.slice(5), peticion, respuesta);
    return;
  }
  await servirEstatico(url.pathname, respuesta);
});

servidor.listen(PUERTO, () => {
  console.log(`Bexar en desarrollo: http://localhost:${PUERTO}`);
  console.log(process.env.DATABASE_URL ? 'Base de datos conectada.' : 'MODO DEMO (sin DATABASE_URL).');
});
