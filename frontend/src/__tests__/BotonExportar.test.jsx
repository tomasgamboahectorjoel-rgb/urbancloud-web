import { beforeEach, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { BotonExportar } from '../componentes/BotonExportar';

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:prueba');
  URL.revokeObjectURL = vi.fn();
});

it('descarga el archivo sin consultar ningún plan', async () => {
  const descargar = vi.fn().mockResolvedValue(new Blob(['a,b']));
  render(<BotonExportar descargar={descargar} archivo="incidencias.csv" etiqueta="Exportar incidencias (CSV)" />);
  fireEvent.click(screen.getByRole('button', { name: /Exportar incidencias/ }));
  await waitFor(() => expect(descargar).toHaveBeenCalledTimes(1));
  await waitFor(() => expect(URL.revokeObjectURL).toHaveBeenCalled());
  expect(screen.getByRole('button', { name: /Exportar incidencias/ }).disabled).toBe(false);
});

it('muestra el error si la descarga falla', async () => {
  const descargar = vi.fn().mockRejectedValue(new Error('No tienes permiso para realizar esta acción.'));
  render(<BotonExportar descargar={descargar} archivo="auditoria.csv" etiqueta="Exportar auditoría (CSV)" />);
  fireEvent.click(screen.getByRole('button', { name: /Exportar auditoría/ }));
  expect((await screen.findByRole('alert')).textContent).toBe('No tienes permiso para realizar esta acción.');
});
