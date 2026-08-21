// Ayudantes comunes para las funciones de la API: leer el cuerpo, responder JSON
// y envolver los handlers con control de errores.

/**
 * Devuelve el cuerpo de la peticion ya convertido a objeto.
 * Vercel suele entregarlo parseado en req.body; el servidor de desarrollo no,
 * asi que aca se contemplan los dos casos.
 */
export async function leerCuerpo(peticion) {
  if (peticion.body && typeof peticion.body === 'object') return peticion.body;
  if (typeof peticion.body === 'string' && peticion.body.length > 0) {
    try {
      return JSON.parse(peticion.body);
    } catch {
      return {};
    }
  }

  const trozos = [];
  for await (const trozo of peticion) trozos.push(trozo);
  if (trozos.length === 0) return {};
  try {
    return JSON.parse(Buffer.concat(trozos).toString('utf8'));
  } catch {
    return {};
  }
}

/** Responde en JSON con el codigo de estado indicado. */
export function responder(respuesta, estado, datos) {
  respuesta.statusCode = estado;
  respuesta.setHeader('Content-Type', 'application/json; charset=utf-8');
  // La API no debe cachearse: el contenido depende de quien la consulta.
  respuesta.setHeader('Cache-Control', 'no-store');
  respuesta.end(JSON.stringify(datos));
}

/** Error de negocio: su mensaje si se le muestra a la persona que usa Bexar. */
export class ErrorBexar extends Error {
  constructor(mensaje, estado = 400) {
    super(mensaje);
    this.estado = estado;
  }
}

/**
 * Envuelve un handler para que cualquier excepcion termine en una respuesta
 * JSON limpia en vez de en un error 500 sin explicacion.
 */
export function conManejoDeErrores(handler) {
  return async (peticion, respuesta) => {
    try {
      await handler(peticion, respuesta);
    } catch (error) {
      if (error instanceof ErrorBexar) {
        responder(respuesta, error.estado, { error: error.message });
        return;
      }
      console.error('[Bexar] Error inesperado:', error);
      const detalle = error?.message || 'Error desconocido';
      // Sin base de datos configurada el fallo tipico es de conexion: conviene
      // decirlo con todas las letras en vez de devolver un 500 mudo.
      responder(respuesta, 500, {
        error: 'Hubo un problema en el servidor de Bexar.',
        detalle,
      });
    }
  };
}
