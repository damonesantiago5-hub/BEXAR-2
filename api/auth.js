// Acceso a Bexar: registro, ingreso, reenvio y verificacion del codigo.
// Todo entra por POST con un campo "accion" para no gastar una funcion serverless
// por cada paso.

import * as almacen from './_lib/almacen.js';
import * as seguridad from './_lib/seguridad.js';
import { correoConfigurado, enviarCodigo } from './_lib/correo.js';
import { ErrorBexar, conManejoDeErrores, leerCuerpo, responder } from './_lib/http.js';

// Sin servicio de correo configurado, el codigo se devuelve para mostrarlo en
// pantalla (modo local). Es comodo para arrancar, pero mientras este activo el
// segundo factor no agrega seguridad real: quien tenga la contrasena ve el codigo.
export const modoLocal = !correoConfigurado;

/** Valida el token de paso intermedio que se emite tras la contrasena. */
function leerPendiente(token) {
  const datos = seguridad.leerToken(token);
  if (!datos || datos.paso !== 'codigo') {
    throw new ErrorBexar('La sesion de ingreso vencio. Empeza de nuevo.', 401);
  }
  return datos;
}

/** Emite un codigo nuevo respetando el limite entre envios. */
async function emitirCodigo(usuarioId) {
  const ultimo = await almacen.ultimoCodigo(usuarioId);
  if (ultimo) {
    const transcurrido = (Date.now() - new Date(ultimo.creadoEn).getTime()) / 1000;
    const espera = Math.ceil(seguridad.SEGUNDOS_ENTRE_ENVIOS - transcurrido);
    if (espera > 0) {
      throw new ErrorBexar(`Espera ${espera} segundos antes de pedir otro codigo.`, 429);
    }
  }

  const codigo = seguridad.generarCodigo();
  const { hashCodigo, sal } = seguridad.hashearCodigo(codigo);
  const expiraEn = new Date(
    Date.now() + seguridad.MINUTOS_VIGENCIA_CODIGO * 60 * 1000
  ).toISOString();

  await almacen.guardarCodigo({ usuarioId, hashCodigo, sal, expiraEn });
  return codigo;
}

/**
 * Emite el codigo y lo hace llegar: por correo si hay servicio configurado, o
 * devolviendolo para mostrarlo en pantalla mientras se este en modo local.
 */
async function entregarCodigo(usuarioId, correo) {
  const codigo = await emitirCodigo(usuarioId);
  const minutos = seguridad.MINUTOS_VIGENCIA_CODIGO;

  if (modoLocal) return { minutos, modoLocal: true, codigo };

  const { enviado, mensaje } = await enviarCodigo(correo, codigo, minutos);
  // Si el correo falla no se devuelve el codigo: seria filtrar el segundo factor.
  if (!enviado) throw new ErrorBexar(mensaje, 502);
  return { minutos, modoLocal: false, mensaje };
}

// ---------------------------------------------------------------------- acciones

async function registrar(cuerpo) {
  const correo = seguridad.normalizarCorreo(cuerpo.correo);
  if (!seguridad.esCorreoValido(correo)) {
    throw new ErrorBexar('El correo no tiene un formato valido.');
  }

  const motivo = seguridad.validarContrasena(cuerpo.contrasena);
  if (motivo) throw new ErrorBexar(motivo);

  const fechaNacimiento = seguridad.parsearFechaNacimiento(cuerpo.fechaNacimiento);
  if (!fechaNacimiento) {
    throw new ErrorBexar('Escribi la fecha de nacimiento como DD/MM/AAAA.');
  }
  if (new Date(fechaNacimiento) > new Date()) {
    throw new ErrorBexar('La fecha de nacimiento no puede estar en el futuro.');
  }

  const edad = seguridad.calcularEdad(fechaNacimiento);
  if (edad < seguridad.EDAD_MINIMA_REGISTRO) {
    throw new ErrorBexar(
      `Hay que tener al menos ${seguridad.EDAD_MINIMA_REGISTRO} anios para crear una cuenta.`
    );
  }

  try {
    await almacen.crearUsuario({
      correo,
      hashContrasena: seguridad.hashearContrasena(cuerpo.contrasena),
      fechaNacimiento,
    });
  } catch (error) {
    if (error.duplicado) throw new ErrorBexar('Ya existe una cuenta con ese correo.', 409);
    throw error;
  }

  return { ok: true, mensaje: 'Cuenta creada. Ya podes entrar.' };
}

async function ingresar(cuerpo) {
  const correo = seguridad.normalizarCorreo(cuerpo.correo);
  const usuario = await almacen.buscarUsuarioPorCorreo(correo);

  // Mismo mensaje en ambos casos para no revelar que correos estan registrados.
  if (!usuario || !seguridad.verificarContrasena(cuerpo.contrasena, usuario.hashContrasena)) {
    throw new ErrorBexar('Correo o contrasena incorrectos.', 401);
  }

  const entrega = await entregarCodigo(usuario.id, usuario.correo);
  const pendiente = seguridad.crearToken(
    { usuarioId: usuario.id, correo: usuario.correo, paso: 'codigo' },
    0.25
  );

  return { ok: true, pendiente, correo: usuario.correo, ...entrega };
}

async function reenviar(cuerpo) {
  const datos = leerPendiente(cuerpo.pendiente);
  const entrega = await entregarCodigo(datos.usuarioId, datos.correo);
  return { ok: true, correo: datos.correo, ...entrega };
}

async function verificar(cuerpo) {
  const datos = leerPendiente(cuerpo.pendiente);
  const registro = await almacen.codigoPendiente(datos.usuarioId);

  if (!registro) throw new ErrorBexar('No hay ningun codigo pendiente. Pedi uno nuevo.');
  if (new Date() > new Date(registro.expiraEn)) {
    await almacen.marcarCodigoUsado(registro.id);
    throw new ErrorBexar('El codigo vencio. Pedi uno nuevo.');
  }
  if (registro.intentos >= seguridad.INTENTOS_MAXIMOS) {
    await almacen.marcarCodigoUsado(registro.id);
    throw new ErrorBexar('Se agotaron los intentos. Pedi un codigo nuevo.');
  }

  const ingresado = String(cuerpo.codigo || '').trim();
  if (!seguridad.verificarCodigo(ingresado, registro.hashCodigo, registro.sal)) {
    await almacen.sumarIntento(registro.id);
    const restantes = Math.max(seguridad.INTENTOS_MAXIMOS - (registro.intentos + 1), 0);
    throw new ErrorBexar(`Codigo incorrecto. Te quedan ${restantes} intentos.`);
  }

  await almacen.marcarCodigoUsado(registro.id);
  const usuario = await almacen.buscarUsuarioPorId(datos.usuarioId);
  const edad = seguridad.calcularEdad(usuario.fechaNacimiento);

  return {
    ok: true,
    token: seguridad.crearToken({ usuarioId: usuario.id, correo: usuario.correo, edad }),
    sesion: { correo: usuario.correo, edad, esAdulto: edad >= seguridad.EDAD_ADULTA },
  };
}

const ACCIONES = { registrar, ingresar, reenviar, verificar };

export default conManejoDeErrores(async (peticion, respuesta) => {
  if (peticion.method !== 'POST') {
    throw new ErrorBexar('Este endpoint solo acepta POST.', 405);
  }

  await almacen.inicializar();
  const cuerpo = await leerCuerpo(peticion);
  const accion = ACCIONES[cuerpo.accion];
  if (!accion) throw new ErrorBexar('Accion desconocida.', 400);

  responder(respuesta, 200, await accion(cuerpo));
});
