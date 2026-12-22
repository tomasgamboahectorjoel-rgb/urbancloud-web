import { rutasPorRol } from '../contexto/Sesion';

/** Tras iniciar sesión cada rol entra a su propio panel. */
export function destinoTrasEntrar(usuario) {
  return rutasPorRol[usuario.rol];
}
