// Buscador de Bexar. Devuelve resultados por relevancia, o las novedades cuando
// no se busca nada. El filtro +18 se resuelve aca, no en el navegador: un
// documento para adultos nunca sale del servidor para una cuenta menor de edad.

import * as almacen from './_lib/almacen.js';
import { EDAD_ADULTA, sesionDesdePeticion } from './_lib/seguridad.js';
import { ErrorBexar, conManejoDeErrores, responder } from './_lib/http.js';

const LARGO_FRAGMENTO = 220;

/** Resumen de una linea para la lista de resultados. */
function recortar(texto) {
  const limpio = String(texto || '').replace(/\s+/g, ' ').trim();
  return limpio.length <= LARGO_FRAGMENTO
    ? limpio
    : `${limpio.slice(0, LARGO_FRAGMENTO).trimEnd()}...`;
}

/** Deja cada documento listo para mostrarse, sin mandar el cuerpo entero. */
function aResultado(documento) {
  return {
    id: documento.id,
    titulo: documento.titulo,
    autorCorreo: documento.autorCorreo,
    etiquetas: documento.etiquetas,
    adulto: documento.adulto,
    fragmento: recortar(documento.contenido),
    contenido: documento.contenido,
    actualizadoEn: documento.actualizadoEn,
  };
}

export default conManejoDeErrores(async (peticion, respuesta) => {
  if (peticion.method !== 'GET') throw new ErrorBexar('Metodo no permitido.', 405);

  await almacen.inicializar();
  const sesion = sesionDesdePeticion(peticion);
  if (!sesion) throw new ErrorBexar('Tenes que iniciar sesion.', 401);

  const url = new URL(peticion.url, 'http://bexar.local');
  const termino = (url.searchParams.get('q') || '').trim();
  // Solo se incluye material +18 si la cuenta es adulta Y lo pidio expresamente.
  const incluirAdulto = sesion.edad >= EDAD_ADULTA && url.searchParams.get('adulto') === '1';

  if (!termino) {
    const [documentos, total] = await Promise.all([
      almacen.documentosRecientes(incluirAdulto),
      almacen.contarDocumentos(incluirAdulto),
    ]);
    responder(respuesta, 200, {
      ok: true,
      modo: 'novedades',
      total,
      resultados: documentos.map(aResultado),
    });
    return;
  }

  const documentos = await almacen.buscarDocumentos(termino, incluirAdulto);
  responder(respuesta, 200, {
    ok: true,
    modo: 'busqueda',
    termino,
    resultados: documentos.map(aResultado),
  });
});
