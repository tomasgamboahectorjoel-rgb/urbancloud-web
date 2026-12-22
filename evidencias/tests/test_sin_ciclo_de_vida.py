"""Vercel puede no ejecutar el ciclo de vida: el cliente y el disco se crean al primer uso."""

import uuid

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.configuracion import Configuracion
from app.main import crear_app

INCIDENCIA = uuid.uuid4()
EVIDENCIA = uuid.uuid4()


def test_evidencias_sirve_la_foto_sin_ejecutar_el_ciclo_de_vida(tmp_path):
    archivo = tmp_path / "reportes/2026/12/foto.jpg"
    archivo.parent.mkdir(parents=True)
    archivo.write_bytes(b"\xff\xd8foto")
    autorizador = FastAPI()

    @autorizador.get("/interno/evidencias/{incidencia_id}/{evidencia_id}")
    def resolver(incidencia_id: uuid.UUID, evidencia_id: uuid.UUID):
        return {"clave": "reportes/2026/12/foto.jpg"}

    config = Configuracion("http://monolito.interno", "secreto-de-prueba", "local", str(tmp_path), "", "")
    cliente = TestClient(crear_app(config, httpx.ASGITransport(app=autorizador)))   # sin "with"
    ruta = f"/incidencias/{INCIDENCIA}/evidencias/{EVIDENCIA}/ver"
    respuesta = cliente.get(ruta, headers={"Cookie": "uc_access=propietario"})
    assert respuesta.status_code == 200
    assert respuesta.content == b"\xff\xd8foto"
