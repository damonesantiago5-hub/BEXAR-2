// Estado de la instalacion. La pagina lo consulta al abrir para saber si tiene
// base de datos conectada y si los codigos van por correo o se muestran en pantalla.

import { modoDemo } from './_lib/almacen.js';
import { modoLocal } from './auth.js';
import { secretoEsProvisorio } from './_lib/seguridad.js';
import { conManejoDeErrores, responder } from './_lib/http.js';

export default conManejoDeErrores(async (peticion, respuesta) => {
  responder(respuesta, 200, {
    ok: true,
    modoDemo,
    modoLocal,
    secretoEsProvisorio,
    version: '1.0.0',
  });
});
