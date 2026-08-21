// Primitivas de seguridad de Bexar: contrasenas, codigos de acceso y tokens de
// sesion. Todo con el modulo crypto de Node, sin dependencias externas.

import crypto from 'node:crypto';

const ITERACIONES_CONTRASENA = 200000;
const ITERACIONES_CODIGO = 100000;
const TAMANO_SAL = 16;
const LARGO_CLAVE = 32;

export const EDAD_MINIMA_REGISTRO = 13;
export const EDAD_ADULTA = 18;
export const MINUTOS_VIGENCIA_CODIGO = 10;
export const INTENTOS_MAXIMOS = 5;
export const SEGUNDOS_ENTRE_ENVIOS = 60;
export const LONGITUD_CODIGO = 6;

const PATRON_CORREO = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/;

// El secreto firma los tokens de sesion. En produccion conviene definir
// BEXAR_SECRETO; si falta, se genera uno al vuelo y las sesiones duran lo que
// dure la instancia.
const SECRETO = process.env.BEXAR_SECRETO || crypto.randomBytes(32).toString('hex');

export const secretoEsProvisorio = !process.env.BEXAR_SECRETO;

/** Deriva una clave con PBKDF2-HMAC-SHA256. */
function derivar(texto, sal, iteraciones) {
  return crypto.pbkdf2Sync(texto, sal, iteraciones, LARGO_CLAVE, 'sha256');
}

/** Devuelve el hash de una contrasena como algoritmo$iteraciones$sal$hash. */
export function hashearContrasena(contrasena) {
  const sal = crypto.randomBytes(TAMANO_SAL);
  const clave = derivar(contrasena, sal, ITERACIONES_CONTRASENA);
  return `pbkdf2_sha256$${ITERACIONES_CONTRASENA}$${sal.toString('base64')}$${clave.toString('base64')}`;
}

/** Compara una contrasena con su hash almacenado, en tiempo constante. */
export function verificarContrasena(contrasena, hashGuardado) {
  try {
    const [algoritmo, iteraciones, salTexto, hashTexto] = String(hashGuardado).split('$');
    if (algoritmo !== 'pbkdf2_sha256') return false;
    const esperado = Buffer.from(hashTexto, 'base64');
    const calculado = derivar(contrasena, Buffer.from(salTexto, 'base64'), Number(iteraciones));
    return esperado.length === calculado.length && crypto.timingSafeEqual(esperado, calculado);
  } catch {
    // Un hash malformado nunca debe validar ninguna contrasena.
    return false;
  }
}

/** Genera un codigo numerico con el generador criptografico del sistema. */
export function generarCodigo(longitud = LONGITUD_CODIGO) {
  let codigo = '';
  for (let i = 0; i < longitud; i += 1) codigo += String(crypto.randomInt(10));
  return codigo;
}

/** Devuelve { hashCodigo, sal } para no guardar nunca el codigo en claro. */
export function hashearCodigo(codigo) {
  const sal = crypto.randomBytes(TAMANO_SAL);
  const clave = derivar(codigo, sal, ITERACIONES_CODIGO);
  return { hashCodigo: clave.toString('base64'), sal: sal.toString('base64') };
}

/** Compara el codigo ingresado contra el hash emitido, en tiempo constante. */
export function verificarCodigo(codigo, hashGuardado, salGuardada) {
  try {
    const esperado = Buffer.from(hashGuardado, 'base64');
    const calculado = derivar(codigo, Buffer.from(salGuardada, 'base64'), ITERACIONES_CODIGO);
    return esperado.length === calculado.length && crypto.timingSafeEqual(esperado, calculado);
  } catch {
    return false;
  }
}

// ---------------------------------------------------------------- validaciones

export function normalizarCorreo(correo) {
  return String(correo || '').trim().toLowerCase();
}

export function esCorreoValido(correo) {
  return PATRON_CORREO.test(normalizarCorreo(correo));
}

/** Exige una contrasena manejable pero no trivial: 8+ con letra y numero. */
export function validarContrasena(contrasena) {
  const texto = String(contrasena || '');
  if (texto.length < 8) return 'La contrasena debe tener al menos 8 caracteres.';
  if (!/[a-zA-Z]/.test(texto)) return 'La contrasena debe incluir al menos una letra.';
  if (!/[0-9]/.test(texto)) return 'La contrasena debe incluir al menos un numero.';
  return null;
}

/** Interpreta DD/MM/AAAA o AAAA-MM-DD y devuelve AAAA-MM-DD, o null. */
export function parsearFechaNacimiento(texto) {
  const limpio = String(texto || '').trim();
  let anio;
  let mes;
  let dia;

  const conBarras = limpio.match(/^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$/);
  const iso = limpio.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);

  if (conBarras) {
    [, dia, mes, anio] = conBarras.map(Number);
  } else if (iso) {
    [, anio, mes, dia] = iso.map(Number);
  } else {
    return null;
  }

  const fecha = new Date(Date.UTC(anio, mes - 1, dia));
  // Rechaza fechas imposibles como 31/02: el Date las corre de mes.
  if (
    fecha.getUTCFullYear() !== anio ||
    fecha.getUTCMonth() !== mes - 1 ||
    fecha.getUTCDate() !== dia
  ) {
    return null;
  }
  const dosDigitos = (n) => String(n).padStart(2, '0');
  return `${anio}-${dosDigitos(mes)}-${dosDigitos(dia)}`;
}

/** Edad en anios cumplidos a partir de una fecha AAAA-MM-DD. */
export function calcularEdad(fechaIso, hoy = new Date()) {
  const [anio, mes, dia] = String(fechaIso).slice(0, 10).split('-').map(Number);
  let edad = hoy.getUTCFullYear() - anio;
  const mesActual = hoy.getUTCMonth() + 1;
  const diaActual = hoy.getUTCDate();
  // Todavia no cumplio anios este ano.
  if (mesActual < mes || (mesActual === mes && diaActual < dia)) edad -= 1;
  return edad;
}

// -------------------------------------------------------------------- sesiones

function base64url(buffer) {
  return Buffer.from(buffer).toString('base64url');
}

function firmar(carga) {
  return crypto.createHmac('sha256', SECRETO).update(carga).digest('base64url');
}

/** Crea un token de sesion firmado con HMAC-SHA256. */
export function crearToken(datos, horas = 12) {
  const carga = base64url(
    JSON.stringify({ ...datos, exp: Date.now() + horas * 3600 * 1000 })
  );
  return `${carga}.${firmar(carga)}`;
}

/** Valida la firma y el vencimiento de un token; devuelve los datos o null. */
export function leerToken(token) {
  if (typeof token !== 'string' || !token.includes('.')) return null;
  const [carga, firma] = token.split('.');
  const esperada = Buffer.from(firmar(carga));
  const recibida = Buffer.from(String(firma));
  if (esperada.length !== recibida.length || !crypto.timingSafeEqual(esperada, recibida)) {
    return null;
  }
  try {
    const datos = JSON.parse(Buffer.from(carga, 'base64url').toString('utf8'));
    if (!datos.exp || Date.now() > datos.exp) return null;
    return datos;
  } catch {
    return null;
  }
}

/** Lee el token del encabezado Authorization y devuelve la sesion, o null. */
export function sesionDesdePeticion(peticion) {
  const cabecera = peticion.headers?.authorization || '';
  const token = cabecera.startsWith('Bearer ') ? cabecera.slice(7) : '';
  const datos = leerToken(token);
  if (!datos) return null;
  return { ...datos, esAdulto: datos.edad >= EDAD_ADULTA };
}
