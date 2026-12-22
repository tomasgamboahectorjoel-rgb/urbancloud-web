import { useState } from 'react';
import { Download } from 'lucide-react';

function guardarArchivo(contenido, nombre) {
  const direccion = URL.createObjectURL(contenido);
  const enlace = document.createElement('a');
  enlace.href = direccion;
  enlace.download = nombre;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(direccion);
}

/** Botón que descarga un archivo CSV y muestra el error si la descarga falla. */
export function BotonExportar({ descargar, archivo, etiqueta }) {
  const [trabajando, establecerTrabajando] = useState(false);
  const [mensaje, establecerMensaje] = useState('');
  async function exportar() {
    establecerTrabajando(true);
    establecerMensaje('');
    try { guardarArchivo(await descargar(), archivo); }
    catch (fallo) { establecerMensaje(fallo.message); }
    finally { establecerTrabajando(false); }
  }
  return <span className="exportar-bloqueado">
    <button type="button" className="btn btn-secondary" onClick={exportar} disabled={trabajando}>
      <Download size={16} aria-hidden="true" />{trabajando ? 'Preparando…' : etiqueta}</button>
    {mensaje && <small role="alert">{mensaje}</small>}</span>;
}
