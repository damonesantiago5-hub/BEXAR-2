// Prueba de extremo a extremo de la API de Bexar contra el servidor de desarrollo.
//
// Uso: npm run dev  (en una terminal)  y  node dev/prueba.js  (en otra)

const BASE = process.env.BEXAR_BASE || 'http://localhost:3000';

let fallos = 0;

function comprobar(condicion, descripcion, detalle = '') {
  if (condicion) {
    console.log(`  OK  ${descripcion}`);
  } else {
    fallos += 1;
    console.log(`FALLO ${descripcion} ${detalle}`);
  }
}

async function api(ruta, { metodo = 'GET', cuerpo, token } = {}) {
  const opciones = { method: metodo, headers: {} };
  if (cuerpo !== undefined) {
    opciones.headers['Content-Type'] = 'application/json';
    opciones.body = JSON.stringify(cuerpo);
  }
  if (token) opciones.headers.Authorization = `Bearer ${token}`;
  const respuesta = await fetch(`${BASE}${ruta}`, opciones);
  return { estado: respuesta.status, datos: await respuesta.json() };
}

const auth = (cuerpo) => api('/api/auth', { metodo: 'POST', cuerpo });

/** Crea una cuenta y la lleva hasta la sesion iniciada. */
async function entrar(correo, fechaNacimiento) {
  await auth({ accion: 'registrar', correo, contrasena: 'Clave1234', fechaNacimiento });
  const ingreso = await auth({ accion: 'ingresar', correo, contrasena: 'Clave1234' });
  const verificacion = await auth({
    accion: 'verificar',
    pendiente: ingreso.datos.pendiente,
    codigo: ingreso.datos.codigo,
  });
  return { token: verificacion.datos.token, sesion: verificacion.datos.sesion, ingreso };
}

console.log('\n== Registro y validaciones ==');
const sufijo = Date.now();
const correoAdulto = `adulto${sufijo}@bexar.com`;
const correoMenor = `menor${sufijo}@bexar.com`;

let r = await auth({ accion: 'registrar', correo: 'no-es-correo', contrasena: 'Clave1234', fechaNacimiento: '01/01/1990' });
comprobar(r.estado === 400 && /correo/i.test(r.datos.error), 'rechaza un correo invalido', r.datos.error);

r = await auth({ accion: 'registrar', correo: correoAdulto, contrasena: 'corta', fechaNacimiento: '01/01/1990' });
comprobar(r.estado === 400 && /8 caracteres/.test(r.datos.error), 'rechaza una contrasena corta', r.datos.error);

r = await auth({ accion: 'registrar', correo: correoAdulto, contrasena: 'Clave1234', fechaNacimiento: '31/02/1990' });
comprobar(r.estado === 400 && /DD\/MM/.test(r.datos.error), 'rechaza el 31 de febrero', r.datos.error);

r = await auth({ accion: 'registrar', correo: `bebe${sufijo}@bexar.com`, contrasena: 'Clave1234', fechaNacimiento: '01/01/2020' });
comprobar(r.estado === 400 && /13 anios/.test(r.datos.error), 'rechaza a menores de 13', r.datos.error);

r = await auth({ accion: 'registrar', correo: correoAdulto, contrasena: 'Clave1234', fechaNacimiento: '05/03/1998' });
comprobar(r.estado === 200, 'crea la cuenta adulta', JSON.stringify(r.datos));

r = await auth({ accion: 'registrar', correo: correoAdulto, contrasena: 'Clave1234', fechaNacimiento: '05/03/1998' });
comprobar(r.estado === 409, 'rechaza un correo duplicado', r.datos.error);

console.log('\n== Ingreso en dos pasos ==');
r = await auth({ accion: 'ingresar', correo: correoAdulto, contrasena: 'ClaveMala1' });
comprobar(r.estado === 401 && /incorrectos/.test(r.datos.error), 'rechaza la contrasena equivocada', r.datos.error);

const ingreso = await auth({ accion: 'ingresar', correo: correoAdulto, contrasena: 'Clave1234' });
const codigo = ingreso.datos.codigo;
comprobar(/^\d{6}$/.test(codigo || ''), 'emite un codigo de 6 digitos', String(codigo));
comprobar(Boolean(ingreso.datos.pendiente), 'devuelve el token del paso intermedio');

const malo = codigo === '000000' ? '111111' : '000000';
r = await auth({ accion: 'verificar', pendiente: ingreso.datos.pendiente, codigo: malo });
comprobar(r.estado === 400 && /intentos/.test(r.datos.error), 'rechaza un codigo incorrecto', r.datos.error);

r = await auth({ accion: 'verificar', pendiente: 'token.falsificado', codigo });
comprobar(r.estado === 401, 'rechaza un token de paso falsificado', r.datos.error);

const verificacion = await auth({ accion: 'verificar', pendiente: ingreso.datos.pendiente, codigo });
const tokenAdulto = verificacion.datos.token;
comprobar(Boolean(tokenAdulto), 'entrega el token de sesion');
comprobar(verificacion.datos.sesion.esAdulto === true, 'la sesion queda marcada como adulta');

r = await auth({ accion: 'verificar', pendiente: ingreso.datos.pendiente, codigo });
comprobar(r.estado === 400, 'un codigo usado no sirve dos veces', r.datos.error);

r = await auth({ accion: 'ingresar', correo: correoAdulto, contrasena: 'Clave1234' });
comprobar(r.estado === 429 && /segundos/.test(r.datos.error), 'limita el reenvio de codigos', r.datos.error);

console.log('\n== Sesion obligatoria ==');
r = await api('/api/buscar');
comprobar(r.estado === 401, 'el buscador exige sesion', r.datos.error);

r = await api('/api/buscar', { token: 'token.falso' });
comprobar(r.estado === 401, 'rechaza un token de sesion invalido', r.datos.error);

console.log('\n== Documentos ==');
r = await api('/api/documentos', {
  metodo: 'POST',
  token: tokenAdulto,
  cuerpo: { titulo: '', contenido: 'Sin titulo' },
});
comprobar(r.estado === 400 && /titulo/.test(r.datos.error), 'exige titulo', r.datos.error);

r = await api('/api/documentos', {
  metodo: 'POST',
  token: tokenAdulto,
  cuerpo: { titulo: 'Tratado de apicultura', contenido: 'Las abejas polinizan cultivos.', etiquetas: 'Ciencia, ciencia, naturaleza' },
});
comprobar(r.estado === 201, 'crea un documento', JSON.stringify(r.datos));
comprobar(r.datos.documento?.etiquetas === 'ciencia, naturaleza', 'normaliza y deduplica etiquetas', r.datos.documento?.etiquetas);
const idPropio = r.datos.documento.id;

r = await api('/api/documentos', {
  metodo: 'POST',
  token: tokenAdulto,
  cuerpo: { titulo: 'Guia para adultos', contenido: 'Material reservado para mayores.', adulto: true },
});
comprobar(r.estado === 201 && r.datos.documento.adulto === true, 'un adulto puede publicar +18');
const idAdulto = r.datos.documento.id;

console.log('\n== Buscador ==');
r = await api('/api/buscar?q=apicultura', { token: tokenAdulto });
comprobar(r.datos.resultados?.some((d) => d.id === idPropio), 'encuentra por palabra del titulo');

r = await api('/api/buscar?q=apicu', { token: tokenAdulto });
comprobar(r.datos.resultados?.some((d) => d.id === idPropio), 'encuentra por prefijo');

r = await api('/api/buscar?q=abejas', { token: tokenAdulto });
comprobar(r.datos.resultados?.some((d) => d.id === idPropio), 'encuentra por palabra del cuerpo');

for (const raro of ['*', '"', '()', '   ', 'AND OR']) {
  r = await api(`/api/buscar?q=${encodeURIComponent(raro)}`, { token: tokenAdulto });
  comprobar(r.estado === 200, `tolera la consulta rara ${JSON.stringify(raro)}`, r.datos.error);
}

console.log('\n== Filtro +18 ==');
r = await api('/api/buscar?q=reservado&adulto=1', { token: tokenAdulto });
comprobar(r.datos.resultados?.some((d) => d.id === idAdulto), 'el adulto ve el +18 cuando lo pide');

r = await api('/api/buscar?q=reservado&adulto=0', { token: tokenAdulto });
comprobar(!r.datos.resultados?.some((d) => d.id === idAdulto), 'el adulto no ve el +18 si no lo pide');

const menor = await entrar(correoMenor, '10/06/2011');
comprobar(menor.sesion.esAdulto === false, 'la cuenta menor no es adulta');

r = await api('/api/buscar?q=reservado&adulto=1', { token: menor.token });
comprobar(!r.datos.resultados?.some((d) => d.id === idAdulto), 'la cuenta menor no ve el +18 ni forzando adulto=1');

r = await api('/api/documentos', {
  metodo: 'POST',
  token: menor.token,
  cuerpo: { titulo: 'Intento', contenido: 'Texto', adulto: true },
});
comprobar(r.estado === 403, 'la cuenta menor no puede publicar +18', r.datos.error);

console.log('\n== Permisos y borrado ==');
r = await api(`/api/documentos?id=${idPropio}`, { metodo: 'DELETE', token: menor.token });
comprobar(r.estado === 404, 'no se puede borrar un documento ajeno', r.datos.error);

r = await api(`/api/documentos?id=${idPropio}`, { metodo: 'DELETE', token: tokenAdulto });
comprobar(r.estado === 200, 'el autor borra su documento', r.datos.error);

r = await api('/api/buscar?q=apicultura', { token: tokenAdulto });
comprobar(!r.datos.resultados?.some((d) => d.id === idPropio), 'el documento borrado desaparece del indice');

console.log('\n== Pagina ==');
const pagina = await fetch(`${BASE}/`);
const html = await pagina.text();
comprobar(pagina.status === 200, 'la pagina principal responde');
comprobar(html.includes('<title>Bexar</title>'), 'el titulo de la pagina es Bexar');
comprobar(html.includes('Crear .Bex'), 'la pagina incluye el boton Crear .Bex');

for (const recurso of ['/estilos.css', '/app.js']) {
  const res = await fetch(`${BASE}${recurso}`);
  comprobar(res.status === 200, `sirve ${recurso}`);
}

console.log(fallos === 0 ? '\nTODAS LAS PRUEBAS PASARON\n' : `\n${fallos} PRUEBAS FALLARON\n`);
process.exit(fallos === 0 ? 0 : 1);
