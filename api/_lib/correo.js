// Envio del codigo de acceso por correo usando Resend.
//
// Mientras no exista RESEND_API_KEY, Bexar trabaja en "modo local" y muestra el
// codigo en pantalla. En cuanto la variable existe, el codigo deja de viajar al
// navegador y se manda de verdad por mail.

const URL_RESEND = 'https://api.resend.com/emails';

export const correoConfigurado = Boolean(process.env.RESEND_API_KEY);

// Resend deja usar onboarding@resend.dev para probar sin dominio propio.
const REMITENTE = process.env.BEXAR_REMITENTE || 'Bexar <onboarding@resend.dev>';

function cuerpoTexto(codigo, minutos) {
  return [
    'Hola,',
    '',
    'Tu codigo de acceso a Bexar es:',
    '',
    `    ${codigo}`,
    '',
    `Vence en ${minutos} minutos y solo se puede usar una vez.`,
    'Si no pediste este codigo, ignora este mensaje y cambia tu contrasena.',
    '',
    'Bexar',
  ].join('\n');
}

/**
 * Manda el codigo por correo.
 * Devuelve { enviado, mensaje }. Nunca lanza: quien llama decide que hacer.
 */
export async function enviarCodigo(destino, codigo, minutos) {
  if (!correoConfigurado) {
    return { enviado: false, mensaje: 'Modo local: no hay servicio de correo configurado.' };
  }

  try {
    const respuesta = await fetch(URL_RESEND, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${process.env.RESEND_API_KEY}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        from: REMITENTE,
        to: [destino],
        subject: 'Tu codigo de acceso a Bexar',
        text: cuerpoTexto(codigo, minutos),
      }),
    });

    if (respuesta.ok) return { enviado: true, mensaje: `Codigo enviado a ${destino}.` };

    const detalle = await respuesta.text();
    console.error('[Bexar] Resend respondio', respuesta.status, detalle);
    return {
      enviado: false,
      mensaje:
        'No se pudo enviar el correo. Revisa RESEND_API_KEY y el remitente, o quita esa variable para volver al modo local.',
    };
  } catch (error) {
    console.error('[Bexar] Fallo el envio de correo:', error);
    return {
      enviado: false,
      mensaje: 'No se pudo contactar al servicio de correo. Intenta de nuevo en un momento.',
    };
  }
}
