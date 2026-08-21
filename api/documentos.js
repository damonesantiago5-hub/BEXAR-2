// Documentos .bex: crear, listar los propios y borrarlos.

import * as almacen from './_lib/almacen.js';
import { EDAD_ADULTA, sesionDesdePeticion } from './_lib/seguridad.js';
import { ErrorBexar, conManejoDeErrores, leerCuerpo, responder } from './_lib/http.js';

const LARGO_MAXIMO_TITULO = 160;
const LARGO_MAXIMO_CONTENIDO = 200000;

/** Ordena y deduplica las etiquetas separadas por coma, en minusculas. */
export function normalizarEtiquetas(texto) {
  const partes = String(texto || '')
    .replace(/#/g, '')
    .split(',')
    .map((parte) => parte.trim().toLowerCase())
    .filter(Boolean);
  return [...new Set(partes)].sort().join(', ');
}

/** Exige una sesion valida; corta con 401 si no la hay. */
function exigirSesion(peticion) {
  const sesion = sesionDesdePeticion(peticion);
  if (!sesion) throw new ErrorBexar('Tenes que iniciar sesion.', 401);
  return sesion;
}

async function crear(peticion, sesion) {
  const cuerpo = await leerCuerpo(peticion);
  const titulo = String(cuerpo.titulo || '').trim();
  const contenido = String(cuerpo.contenido || '').trim();
  const adulto = Boolean(cuerpo.adulto);

  if (!titulo) throw new ErrorBexar('El documento necesita un titulo.');
  if (titulo.length > LARGO_MAXIMO_TITULO) {
    throw new ErrorBexar(`El titulo no puede superar los ${LARGO_MAXIMO_TITULO} caracteres.`);
  }
  if (!contenido) throw new ErrorBexar('El documento necesita contenido.');
  if (contenido.length > LARGO_MAXIMO_CONTENIDO) {
    throw new ErrorBexar('El contenido supera el tamano maximo permitido.');
  }
  // Una cuenta menor de edad no puede publicar material para adultos.
  if (adulto && sesion.edad < EDAD_ADULTA) {
    throw new ErrorBexar('Tu cuenta es menor de 18: no podes publicar contenido +18.', 403);
  }

  const documento = await almacen.crearDocumento({
    usuarioId: sesion.usuarioId,
    autorCorreo: sesion.correo,
    titulo,
    contenido,
    etiquetas: normalizarEtiquetas(cuerpo.etiquetas),
    adulto,
  });

  return { ok: true, documento };
}

async function borrar(peticion, sesion) {
  const url = new URL(peticion.url, 'http://bexar.local');
  const id = Number(url.searchParams.get('id'));
  if (!Number.isInteger(id)) throw new ErrorBexar('Falta el id del documento.');

  const borrado = await almacen.eliminarDocumento(id, sesion.usuarioId);
  if (!borrado) {
    throw new ErrorBexar('No encontramos ese documento entre los tuyos.', 404);
  }
  return { ok: true };
}

export default conManejoDeErrores(async (peticion, respuesta) => {
  await almacen.inicializar();
  const sesion = exigirSesion(peticion);

  if (peticion.method === 'GET') {
    const documentos = await almacen.listarDocumentosDeUsuario(sesion.usuarioId);
    responder(respuesta, 200, { ok: true, documentos });
    return;
  }

  if (peticion.method === 'POST') {
    responder(respuesta, 201, await crear(peticion, sesion));
    return;
  }

  if (peticion.method === 'DELETE') {
    responder(respuesta, 200, await borrar(peticion, sesion));
    return;
  }

  throw new ErrorBexar('Metodo no permitido.', 405);
});
