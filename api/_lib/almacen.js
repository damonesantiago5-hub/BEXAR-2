// Capa de datos de Bexar.
//
// Con DATABASE_URL definida guarda todo en Postgres (Neon) y los documentos son
// compartidos por todas las personas. Sin esa variable arranca en MODO DEMO: los
// datos viven en memoria, con ejemplos ya cargados, para que el sitio funcione
// apenas se despliega y se pueda probar antes de conectar la base.

export const modoDemo = !process.env.DATABASE_URL;

let sql = null;
let esquemaListo = false;

/** Conexion perezosa: el driver solo se carga si de verdad hay base. */
async function conectar() {
  if (sql) return sql;
  const { neon } = await import('@neondatabase/serverless');
  sql = neon(process.env.DATABASE_URL);
  return sql;
}

/** Crea las tablas y el indice de busqueda la primera vez que hace falta. */
async function prepararEsquema() {
  if (esquemaListo) return;
  const db = await conectar();

  await db`CREATE TABLE IF NOT EXISTS usuarios (
    id               SERIAL PRIMARY KEY,
    correo           TEXT UNIQUE NOT NULL,
    hash_contrasena  TEXT NOT NULL,
    fecha_nacimiento DATE NOT NULL,
    creado_en        TIMESTAMPTZ NOT NULL DEFAULT now()
  )`;

  await db`CREATE TABLE IF NOT EXISTS codigos (
    id         SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    hash_codigo TEXT NOT NULL,
    sal        TEXT NOT NULL,
    creado_en  TIMESTAMPTZ NOT NULL DEFAULT now(),
    expira_en  TIMESTAMPTZ NOT NULL,
    intentos   INTEGER NOT NULL DEFAULT 0,
    usado      BOOLEAN NOT NULL DEFAULT false
  )`;

  await db`CREATE TABLE IF NOT EXISTS documentos (
    id            SERIAL PRIMARY KEY,
    usuario_id    INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    autor_correo  TEXT NOT NULL,
    titulo        TEXT NOT NULL,
    contenido     TEXT NOT NULL,
    etiquetas     TEXT NOT NULL DEFAULT '',
    adulto        BOOLEAN NOT NULL DEFAULT false,
    creado_en     TIMESTAMPTZ NOT NULL DEFAULT now(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT now()
  )`;

  // Indice de texto completo en espanol, con el mismo criterio de pesos que la
  // version de escritorio: titulo primero, despues etiquetas, despues cuerpo.
  await db`CREATE INDEX IF NOT EXISTS idx_documentos_texto ON documentos USING GIN (
    setweight(to_tsvector('spanish', titulo), 'A') ||
    setweight(to_tsvector('spanish', etiquetas), 'B') ||
    setweight(to_tsvector('spanish', contenido), 'C')
  )`;

  esquemaListo = true;
}

// ------------------------------------------------------------ almacen en memoria

const memoria = {
  usuarios: [],
  codigos: [],
  documentos: [],
  siguienteId: 1,
};

const EJEMPLOS = [
  {
    titulo: 'Historia del ajedrez',
    contenido:
      'El ajedrez nacio en la India con el nombre de chaturanga y llego a Europa a traves de Persia y el mundo arabe. Las reglas modernas se fijaron en el siglo XV, cuando la dama paso a ser la pieza mas poderosa del tablero.',
    etiquetas: 'historia, juegos',
  },
  {
    titulo: 'Como armar una PC economica',
    contenido:
      'Guia para elegir procesador, memoria y almacenamiento sin gastar de mas. Con 8 GB de RAM alcanza para trabajar comodo si el sistema esta limpio, y pasar a un disco solido se nota mas que subir de procesador.',
    etiquetas: 'guias, hardware',
  },
  {
    titulo: 'Apuntes de astronomia',
    contenido:
      'Jupiter es el planeta mas grande del sistema solar y tiene mas de noventa lunas confirmadas. Su mancha roja es una tormenta que lleva siglos girando.',
    etiquetas: 'ciencia, espacio',
  },
  {
    titulo: 'Recetas rapidas de cocina',
    contenido:
      'Fideos con salsa de tomate casera en quince minutos: sofreir ajo, agregar tomate triturado, sal y albahaca fresca al final.',
    etiquetas: 'cocina, recetas',
  },
];

/** Carga los documentos de ejemplo del modo demo una sola vez. */
function sembrarDemo() {
  if (memoria.documentos.length > 0) return;
  const ahora = new Date().toISOString();
  for (const ejemplo of EJEMPLOS) {
    memoria.documentos.push({
      id: memoria.siguienteId++,
      usuarioId: 0,
      autorCorreo: 'equipo@bexar.com',
      adulto: false,
      creadoEn: ahora,
      actualizadoEn: ahora,
      ...ejemplo,
    });
  }
}

export async function inicializar() {
  if (modoDemo) {
    sembrarDemo();
    return;
  }
  await prepararEsquema();
}

// ------------------------------------------------------------------- usuarios

export async function crearUsuario({ correo, hashContrasena, fechaNacimiento }) {
  if (modoDemo) {
    if (memoria.usuarios.some((u) => u.correo === correo)) {
      const error = new Error('duplicado');
      error.duplicado = true;
      throw error;
    }
    const usuario = {
      id: memoria.siguienteId++,
      correo,
      hashContrasena,
      fechaNacimiento,
    };
    memoria.usuarios.push(usuario);
    return usuario;
  }

  const db = await conectar();
  try {
    const filas = await db`
      INSERT INTO usuarios (correo, hash_contrasena, fecha_nacimiento)
      VALUES (${correo}, ${hashContrasena}, ${fechaNacimiento})
      RETURNING id, correo, fecha_nacimiento AS "fechaNacimiento"`;
    return filas[0];
  } catch (error) {
    // 23505 = violacion de restriccion unica en Postgres.
    if (error?.code === '23505') {
      const propio = new Error('duplicado');
      propio.duplicado = true;
      throw propio;
    }
    throw error;
  }
}

export async function buscarUsuarioPorCorreo(correo) {
  if (modoDemo) return memoria.usuarios.find((u) => u.correo === correo) || null;

  const db = await conectar();
  const filas = await db`
    SELECT id, correo, hash_contrasena AS "hashContrasena",
           to_char(fecha_nacimiento, 'YYYY-MM-DD') AS "fechaNacimiento"
    FROM usuarios WHERE correo = ${correo}`;
  return filas[0] || null;
}

export async function buscarUsuarioPorId(id) {
  if (modoDemo) return memoria.usuarios.find((u) => u.id === id) || null;

  const db = await conectar();
  const filas = await db`
    SELECT id, correo, to_char(fecha_nacimiento, 'YYYY-MM-DD') AS "fechaNacimiento"
    FROM usuarios WHERE id = ${id}`;
  return filas[0] || null;
}

// -------------------------------------------------------------------- codigos

export async function ultimoCodigo(usuarioId) {
  if (modoDemo) {
    const propios = memoria.codigos.filter((c) => c.usuarioId === usuarioId);
    return propios.length ? propios[propios.length - 1] : null;
  }

  const db = await conectar();
  const filas = await db`
    SELECT id, hash_codigo AS "hashCodigo", sal, intentos, usado,
           creado_en AS "creadoEn", expira_en AS "expiraEn"
    FROM codigos WHERE usuario_id = ${usuarioId} ORDER BY id DESC LIMIT 1`;
  return filas[0] || null;
}

export async function codigoPendiente(usuarioId) {
  if (modoDemo) {
    const propios = memoria.codigos.filter((c) => c.usuarioId === usuarioId && !c.usado);
    return propios.length ? propios[propios.length - 1] : null;
  }

  const db = await conectar();
  const filas = await db`
    SELECT id, hash_codigo AS "hashCodigo", sal, intentos,
           creado_en AS "creadoEn", expira_en AS "expiraEn"
    FROM codigos WHERE usuario_id = ${usuarioId} AND usado = false
    ORDER BY id DESC LIMIT 1`;
  return filas[0] || null;
}

export async function guardarCodigo({ usuarioId, hashCodigo, sal, expiraEn }) {
  if (modoDemo) {
    // Un codigo nuevo anula los pendientes: siempre hay uno solo valido.
    for (const c of memoria.codigos) if (c.usuarioId === usuarioId) c.usado = true;
    const registro = {
      id: memoria.siguienteId++,
      usuarioId,
      hashCodigo,
      sal,
      intentos: 0,
      usado: false,
      creadoEn: new Date().toISOString(),
      expiraEn,
    };
    memoria.codigos.push(registro);
    return registro;
  }

  const db = await conectar();
  await db`UPDATE codigos SET usado = true WHERE usuario_id = ${usuarioId} AND usado = false`;
  const filas = await db`
    INSERT INTO codigos (usuario_id, hash_codigo, sal, expira_en)
    VALUES (${usuarioId}, ${hashCodigo}, ${sal}, ${expiraEn})
    RETURNING id`;
  return filas[0];
}

export async function marcarCodigoUsado(id) {
  if (modoDemo) {
    const registro = memoria.codigos.find((c) => c.id === id);
    if (registro) registro.usado = true;
    return;
  }
  const db = await conectar();
  await db`UPDATE codigos SET usado = true WHERE id = ${id}`;
}

export async function sumarIntento(id) {
  if (modoDemo) {
    const registro = memoria.codigos.find((c) => c.id === id);
    if (registro) registro.intentos += 1;
    return;
  }
  const db = await conectar();
  await db`UPDATE codigos SET intentos = intentos + 1 WHERE id = ${id}`;
}

// ------------------------------------------------------------------ documentos

export async function crearDocumento({
  usuarioId,
  autorCorreo,
  titulo,
  contenido,
  etiquetas,
  adulto,
}) {
  if (modoDemo) {
    const ahora = new Date().toISOString();
    const documento = {
      id: memoria.siguienteId++,
      usuarioId,
      autorCorreo,
      titulo,
      contenido,
      etiquetas,
      adulto,
      creadoEn: ahora,
      actualizadoEn: ahora,
    };
    memoria.documentos.push(documento);
    return documento;
  }

  const db = await conectar();
  const filas = await db`
    INSERT INTO documentos (usuario_id, autor_correo, titulo, contenido, etiquetas, adulto)
    VALUES (${usuarioId}, ${autorCorreo}, ${titulo}, ${contenido}, ${etiquetas}, ${adulto})
    RETURNING id, autor_correo AS "autorCorreo", titulo, contenido, etiquetas, adulto,
              creado_en AS "creadoEn", actualizado_en AS "actualizadoEn"`;
  return filas[0];
}

export async function listarDocumentosDeUsuario(usuarioId) {
  if (modoDemo) {
    return memoria.documentos
      .filter((d) => d.usuarioId === usuarioId)
      .sort((a, b) => b.actualizadoEn.localeCompare(a.actualizadoEn));
  }

  const db = await conectar();
  return db`
    SELECT id, autor_correo AS "autorCorreo", titulo, contenido, etiquetas, adulto,
           creado_en AS "creadoEn", actualizado_en AS "actualizadoEn"
    FROM documentos WHERE usuario_id = ${usuarioId} ORDER BY actualizado_en DESC`;
}

export async function eliminarDocumento(id, usuarioId) {
  if (modoDemo) {
    const indice = memoria.documentos.findIndex((d) => d.id === id && d.usuarioId === usuarioId);
    if (indice === -1) return false;
    memoria.documentos.splice(indice, 1);
    return true;
  }

  const db = await conectar();
  const filas = await db`
    DELETE FROM documentos WHERE id = ${id} AND usuario_id = ${usuarioId} RETURNING id`;
  return filas.length > 0;
}

/** Separa el texto buscado en palabras utiles, sin simbolos. */
function extraerPalabras(termino) {
  return String(termino || '')
    .toLowerCase()
    .match(/[\p{L}\p{N}]+/gu) || [];
}

export async function buscarDocumentos(termino, incluirAdulto, limite = 50) {
  const palabras = extraerPalabras(termino);
  if (palabras.length === 0) return [];

  if (modoDemo) {
    // Puntaje simple que imita los pesos del indice: titulo, etiquetas, cuerpo.
    const visibles = memoria.documentos.filter((d) => incluirAdulto || !d.adulto);
    return visibles
      .map((documento) => {
        let puntaje = 0;
        for (const palabra of palabras) {
          if (documento.titulo.toLowerCase().includes(palabra)) puntaje += 10;
          if (documento.etiquetas.toLowerCase().includes(palabra)) puntaje += 5;
          if (documento.contenido.toLowerCase().includes(palabra)) puntaje += 1;
        }
        return { documento, puntaje };
      })
      .filter((fila) => fila.puntaje > 0)
      .sort((a, b) => b.puntaje - a.puntaje)
      .slice(0, limite)
      .map((fila) => fila.documento);
  }

  // Las palabras ya vienen limpias, asi que se pueden componer en un tsquery
  // con busqueda por prefijo sin riesgo de inyeccion.
  const consulta = palabras.map((palabra) => `${palabra}:*`).join(' & ');
  const db = await conectar();
  return db`
    SELECT id, autor_correo AS "autorCorreo", titulo, contenido, etiquetas, adulto,
           creado_en AS "creadoEn", actualizado_en AS "actualizadoEn"
    FROM documentos
    WHERE (${incluirAdulto} OR adulto = false)
      AND (
        setweight(to_tsvector('spanish', titulo), 'A') ||
        setweight(to_tsvector('spanish', etiquetas), 'B') ||
        setweight(to_tsvector('spanish', contenido), 'C')
      ) @@ to_tsquery('spanish', ${consulta})
    ORDER BY ts_rank(
      setweight(to_tsvector('spanish', titulo), 'A') ||
      setweight(to_tsvector('spanish', etiquetas), 'B') ||
      setweight(to_tsvector('spanish', contenido), 'C'),
      to_tsquery('spanish', ${consulta})
    ) DESC
    LIMIT ${limite}`;
}

export async function documentosRecientes(incluirAdulto, limite = 20) {
  if (modoDemo) {
    return memoria.documentos
      .filter((d) => incluirAdulto || !d.adulto)
      .sort((a, b) => b.actualizadoEn.localeCompare(a.actualizadoEn))
      .slice(0, limite);
  }

  const db = await conectar();
  return db`
    SELECT id, autor_correo AS "autorCorreo", titulo, contenido, etiquetas, adulto,
           creado_en AS "creadoEn", actualizado_en AS "actualizadoEn"
    FROM documentos WHERE (${incluirAdulto} OR adulto = false)
    ORDER BY actualizado_en DESC LIMIT ${limite}`;
}

export async function contarDocumentos(incluirAdulto) {
  if (modoDemo) {
    return memoria.documentos.filter((d) => incluirAdulto || !d.adulto).length;
  }

  const db = await conectar();
  const filas = await db`
    SELECT COUNT(*)::int AS total FROM documentos WHERE (${incluirAdulto} OR adulto = false)`;
  return filas[0].total;
}
