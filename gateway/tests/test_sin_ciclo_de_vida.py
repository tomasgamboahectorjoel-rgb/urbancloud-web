"""Vercel puede no ejecutar el ciclo de vida: el gateway debe funcionar igual."""

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.configuracion import Configuracion
from app.main import crear_app


def test_el_gateway_enruta_sin_ejecutar_el_ciclo_de_vida():
    destinos = FastAPI()

    @destinos.get("/catalogos")
    async def catalogos():
        return {"origen": "catalogos"}

    config = Configuracion(1, 1, catalogos_url="http://catalogos:8002")
    cliente = TestClient(crear_app(config, httpx.ASGITransport(app=destinos)))   # sin "with": no hay ciclo de vida
    primera = cliente.get("/catalogos")
    segunda = cliente.get("/catalogos")
    assert primera.status_code == 200 and primera.json() == {"origen": "catalogos"}
    assert segunda.status_code == 200
