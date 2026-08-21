// Frontend de Bexar. Sin frameworks: solo modulos de JavaScript nativos.
//
// Nota de seguridad: el contenido de los documentos lo escriben las personas que
// usan Bexar, asi que SIEMPRE se inserta con textContent y nunca con innerHTML.

const $ = (id) => document.getElementById(id);

const estado = {
  token: sessionStorage.getItem('bexarToken') || null,
  sesion: JSON.parse(sessionStorage.getItem('bexarSesion') || 'null'),
  pendiente: null,
  viendoMisDocumentos: false,
};

// ------------------------------------------------------------------- utilidades

/** Llama a la API y devuelve el JSON; lanza Error con el mensaje del servidor. */
async function pedir(ruta, { metodo = 'GET', cuerpo } = {}) {
  const opciones = { method: metodo, headers: {} };
  if (cuerpo !== undefined) {
    opciones.headers['Content-Type'] = 'application/json';
    opciones.body = JSON.stringify(cuerpo);
  }
  if (estado.token) opciones.headers.Authorization = `Bearer ${estado.token}`;

  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new Error('No se pudo contactar al servidor de Bexar.');
  }

  let datos = {};
  try {
    datos = await respuesta.json();
  } catch {
    throw new Error(`El servidor respondio ${respuesta.status} sin datos.`);
  }

  if (!respuesta.ok) {
    // Una sesion vencida devuelve al acceso en vez de dejar la pantalla trabada.
    if (respuesta.status === 401 && estado.token) cerrarSesion();
    throw new Error(datos.error || `Error ${respuesta.status}`);
  }
  return datos;
}

function mensaje(elemento, texto, esExito = false) {
  elemento.textContent = texto;
  elemento.classList.toggle('exito', esExito);
}

function formatearFecha(iso) {
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return '';
  return fecha.toLocaleString('es-AR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

// -------------------------------------------------------------------- pantallas

function mostrarFormulario(cual) {
  for (const nombre of ['formIngreso', 'formRegistro', 'formCodigo']) {
    $(nombre).hidden = nombre !== cual;
  }
}

function mostrarAcceso() {
  $('pantallaAcceso').hidden = false;
  $('pantallaBuscador').hidden = true;
  $('acciones').hidden = true;
  $('subtitulo').textContent = 'Acceso seguro';
  document.title = 'Bexar';
  mostrarFormulario('formIngreso');
}

async function mostrarBuscador() {
  $('pantallaAcceso').hidden = true;
  $('pantallaBuscador').hidden = false;
  $('acciones').hidden = false;
  $('subtitulo').textContent = `Sesion de ${estado.sesion.correo}`;
  document.title = 'Bexar - Buscador';

  // El interruptor de +18 solo existe si la cuenta declara 18 anios o mas.
  $('casillaAdulto').hidden = !estado.sesion.esAdulto;
  $('notaEdad').hidden = estado.sesion.esAdulto;
  if (!estado.sesion.esAdulto) {
    $('notaEdad').textContent = `Cuenta de ${estado.sesion.edad} anios: el contenido +18 esta oculto.`;
  }
  $('crearAdulto').disabled = !estado.sesion.esAdulto;
  $('casillaCrearAdulto').hidden = !estado.sesion.esAdulto;
  $('notaCrearAdulto').hidden = estado.sesion.esAdulto;

  await cargarNovedades();
}

function guardarSesion(token, sesion) {
  estado.token = token;
  estado.sesion = sesion;
  sessionStorage.setItem('bexarToken', token);
  sessionStorage.setItem('bexarSesion', JSON.stringify(sesion));
}

function cerrarSesion() {
  estado.token = null;
  estado.sesion = null;
  estado.pendiente = null;
  sessionStorage.removeItem('bexarToken');
  sessionStorage.removeItem('bexarSesion');
  mostrarAcceso();
}

// ----------------------------------------------------------------- paso codigo

function mostrarCodigo(respuesta) {
  estado.pendiente = respuesta.pendiente || estado.pendiente;
  mostrarFormulario('formCodigo');
  $('ayudaCodigo').textContent = `Escribi el codigo de 6 digitos que generamos para ${respuesta.correo || estado.sesion?.correo || 'tu cuenta'}.`;
  $('codigoIngresado').value = '';
  mensaje($('msgCodigo'), '');

  if (respuesta.codigo) {
    // Modo local: el codigo se muestra aca porque todavia no hay servicio de correo.
    $('codigoLocal').hidden = false;
    $('codigoNumero').textContent = respuesta.codigo;
    $('codigoNota').textContent = `Modo local: vence en ${respuesta.minutos} minutos. Cuando conectes el correo, va a llegar al mail en vez de aparecer aca.`;
  } else {
    $('codigoLocal').hidden = true;
    mensaje($('msgCodigo'), `Te enviamos el codigo por correo. Vence en ${respuesta.minutos} minutos.`, true);
  }
  $('codigoIngresado').focus();
}

// ------------------------------------------------------------------ resultados

/** Crea la tarjeta de un resultado, armando los nodos a mano (nada de innerHTML). */
function crearTarjeta(resultado) {
  const tarjeta = document.createElement('article');
  tarjeta.className = 'tarjeta';

  const titulo = document.createElement('h3');
  const botonTitulo = document.createElement('button');
  botonTitulo.type = 'button';
  botonTitulo.textContent = resultado.titulo;
  botonTitulo.addEventListener('click', () => abrirLectura(resultado));
  titulo.append(botonTitulo);

  if (resultado.adulto) {
    const marca = document.createElement('span');
    marca.className = 'etiqueta-adulto';
    marca.textContent = '+18';
    titulo.append(marca);
  }

  const meta = document.createElement('p');
  meta.className = 'meta';
  let textoMeta = `${resultado.autorCorreo} · ${formatearFecha(resultado.actualizadoEn)}`;
  if (resultado.etiquetas) textoMeta += ` · ${resultado.etiquetas}`;
  meta.textContent = textoMeta;

  const fragmento = document.createElement('p');
  fragmento.className = 'fragmento';
  fragmento.textContent = resultado.fragmento;

  tarjeta.append(titulo, meta, fragmento);

  const acciones = document.createElement('div');
  acciones.className = 'acciones-tarjeta';

  const abrir = document.createElement('button');
  abrir.type = 'button';
  abrir.className = 'boton secundario';
  abrir.textContent = 'Abrir';
  abrir.addEventListener('click', () => abrirLectura(resultado));
  acciones.append(abrir);

  if (resultado.autorCorreo === estado.sesion?.correo) {
    const borrar = document.createElement('button');
    borrar.type = 'button';
    borrar.className = 'boton peligro';
    borrar.textContent = 'Borrar';
    borrar.addEventListener('click', () => borrarDocumento(resultado));
    acciones.append(borrar);
  }

  tarjeta.append(acciones);
  return tarjeta;
}

function pintarResultados(resultados, textoVacio) {
  const contenedor = $('resultados');
  contenedor.replaceChildren();

  if (!resultados.length) {
    const vacio = document.createElement('p');
    vacio.className = 'vacio';
    vacio.textContent = textoVacio;
    contenedor.append(vacio);
    return;
  }
  for (const resultado of resultados) contenedor.append(crearTarjeta(resultado));
}

function incluirAdulto() {
  return estado.sesion?.esAdulto && $('incluirAdulto').checked ? '1' : '0';
}

async function cargarNovedades() {
  estado.viendoMisDocumentos = false;
  $('btnMios').textContent = 'Mis documentos';
  $('campoBusqueda').value = '';
  try {
    const datos = await pedir(`/api/buscar?adulto=${incluirAdulto()}`);
    $('estadoBusqueda').textContent = `${datos.total} documentos .bex indexados. Ultimas novedades:`;
    pintarResultados(datos.resultados, 'Todavia no hay documentos. Crea el primero con Crear .Bex.');
  } catch (error) {
    $('estadoBusqueda').textContent = error.message;
    pintarResultados([], 'No se pudieron cargar las novedades.');
  }
}

async function buscar() {
  const termino = $('campoBusqueda').value.trim();
  if (!termino) return cargarNovedades();

  estado.viendoMisDocumentos = false;
  $('btnMios').textContent = 'Mis documentos';
  try {
    const datos = await pedir(
      `/api/buscar?q=${encodeURIComponent(termino)}&adulto=${incluirAdulto()}`
    );
    const cantidad = datos.resultados.length;
    $('estadoBusqueda').textContent =
      `${cantidad} ${cantidad === 1 ? 'resultado' : 'resultados'} para “${termino}”`;
    pintarResultados(datos.resultados, `No encontramos nada para “${termino}”.`);
  } catch (error) {
    $('estadoBusqueda').textContent = error.message;
  }
}

async function alternarMisDocumentos() {
  if (estado.viendoMisDocumentos) return cargarNovedades();

  try {
    const datos = await pedir('/api/documentos');
    estado.viendoMisDocumentos = true;
    $('btnMios').textContent = 'Volver al buscador';
    $('campoBusqueda').value = '';
    $('estadoBusqueda').textContent = `Tus documentos: ${datos.documentos.length}`;
    const resultados = datos.documentos.map((documento) => ({
      ...documento,
      fragmento: documento.contenido.slice(0, 220),
    }));
    pintarResultados(resultados, 'Todavia no creaste ningun documento .bex.');
  } catch (error) {
    $('estadoBusqueda').textContent = error.message;
  }
}

function refrescar() {
  if (estado.viendoMisDocumentos) {
    estado.viendoMisDocumentos = false;
    return alternarMisDocumentos();
  }
  return $('campoBusqueda').value.trim() ? buscar() : cargarNovedades();
}

async function borrarDocumento(resultado) {
  if (!confirm(`Borrar “${resultado.titulo}”?`)) return;
  try {
    await pedir(`/api/documentos?id=${resultado.id}`, { metodo: 'DELETE' });
    await refrescar();
  } catch (error) {
    alert(error.message);
  }
}

function abrirLectura(resultado) {
  $('lecturaTitulo').textContent = resultado.titulo;
  let meta = `${resultado.autorCorreo} · ${formatearFecha(resultado.actualizadoEn)}`;
  if (resultado.etiquetas) meta += ` · ${resultado.etiquetas}`;
  if (resultado.adulto) meta += ' · +18';
  $('lecturaMeta').textContent = meta;
  $('lecturaCuerpo').textContent = resultado.contenido || resultado.fragmento;
  $('dialogoLectura').showModal();
}

// ---------------------------------------------------------------------- eventos

$('formIngreso').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  mensaje($('msgIngreso'), '');
  try {
    const datos = await pedir('/api/auth', {
      metodo: 'POST',
      cuerpo: {
        accion: 'ingresar',
        correo: $('ingresoCorreo').value,
        contrasena: $('ingresoClave').value,
      },
    });
    estado.pendiente = datos.pendiente;
    mostrarCodigo(datos);
  } catch (error) {
    mensaje($('msgIngreso'), error.message);
  }
});

$('formRegistro').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  mensaje($('msgRegistro'), '');
  if ($('registroClave').value !== $('registroRepetir').value) {
    mensaje($('msgRegistro'), 'Las contrasenas no coinciden.');
    return;
  }
  try {
    await pedir('/api/auth', {
      metodo: 'POST',
      cuerpo: {
        accion: 'registrar',
        correo: $('registroCorreo').value,
        contrasena: $('registroClave').value,
        fechaNacimiento: $('registroFecha').value,
      },
    });
    mostrarFormulario('formIngreso');
    $('ingresoCorreo').value = $('registroCorreo').value;
    mensaje($('msgIngreso'), 'Cuenta creada. Ya podes entrar.', true);
  } catch (error) {
    mensaje($('msgRegistro'), error.message);
  }
});

$('formCodigo').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  mensaje($('msgCodigo'), '');
  try {
    const datos = await pedir('/api/auth', {
      metodo: 'POST',
      cuerpo: {
        accion: 'verificar',
        pendiente: estado.pendiente,
        codigo: $('codigoIngresado').value,
      },
    });
    guardarSesion(datos.token, datos.sesion);
    await mostrarBuscador();
  } catch (error) {
    mensaje($('msgCodigo'), error.message);
  }
});

$('reenviarCodigo').addEventListener('click', async () => {
  mensaje($('msgCodigo'), '');
  try {
    const datos = await pedir('/api/auth', {
      metodo: 'POST',
      cuerpo: { accion: 'reenviar', pendiente: estado.pendiente },
    });
    mostrarCodigo({ ...datos, correo: estado.sesion?.correo });
  } catch (error) {
    mensaje($('msgCodigo'), error.message);
  }
});

$('irARegistro').addEventListener('click', () => mostrarFormulario('formRegistro'));
$('volverAIngreso').addEventListener('click', () => mostrarFormulario('formIngreso'));
$('otraCuenta').addEventListener('click', () => {
  estado.pendiente = null;
  mostrarFormulario('formIngreso');
});

$('formBuscar').addEventListener('submit', (evento) => {
  evento.preventDefault();
  buscar();
});
$('btnLimpiar').addEventListener('click', cargarNovedades);
$('incluirAdulto').addEventListener('change', refrescar);
$('btnMios').addEventListener('click', alternarMisDocumentos);
$('btnCambiar').addEventListener('click', cerrarSesion);
$('btnSalir').addEventListener('click', () => {
  if (confirm('Cerrar la sesion actual?')) cerrarSesion();
});

$('btnCrear').addEventListener('click', () => {
  $('formCrear').reset();
  mensaje($('msgCrear'), '');
  $('dialogoCrear').showModal();
  $('crearTitulo').focus();
});
$('cancelarCrear').addEventListener('click', () => $('dialogoCrear').close());

$('formCrear').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  mensaje($('msgCrear'), '');
  try {
    await pedir('/api/documentos', {
      metodo: 'POST',
      cuerpo: {
        titulo: $('crearTitulo').value,
        contenido: $('crearContenido').value,
        etiquetas: $('crearEtiquetas').value,
        adulto: $('crearAdulto').checked,
      },
    });
    $('dialogoCrear').close();
    await refrescar();
  } catch (error) {
    mensaje($('msgCrear'), error.message);
  }
});

// ----------------------------------------------------------------------- inicio

/** Avisa en que modo esta corriendo la instalacion. */
async function revisarEstado() {
  try {
    const datos = await pedir('/api/estado');
    const aviso = $('avisoGlobal');
    const partes = [];

    if (datos.modoDemo) {
      partes.push(
        'MODO DEMO: no hay base de datos conectada, asi que los documentos y las cuentas se borran solos cada tanto. Conecta una base Postgres en Vercel (variable DATABASE_URL) para que sea permanente.'
      );
    }
    if (datos.modoLocal) {
      partes.push(
        'Los codigos se muestran en pantalla porque todavia no hay servicio de correo configurado.'
      );
    }

    if (partes.length) {
      aviso.textContent = partes.join(' ');
      aviso.hidden = false;
    }
  } catch {
    // Si el estado no responde, la aplicacion igual tiene que poder usarse.
  }
}

if (estado.token && estado.sesion) {
  mostrarBuscador();
} else {
  mostrarAcceso();
}
revisarEstado();
