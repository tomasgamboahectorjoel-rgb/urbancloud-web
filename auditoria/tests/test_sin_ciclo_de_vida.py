"""Vercel puede no ejecutar el ciclo de vida: el motor y el cliente se crean al primer uso."""

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.configuracion import Configuracion
from app.main import crear_app
from app.modelos import metadatos


def test_auditoria_responde_sin_ejecutar_el_ciclo_de_vida():
    motor = (create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
             .execution_options(schema_translate_map={
                 'uc_identidad': None, 'uc_catalogos': None, 'uc_incidencias': None,
                 'uc_notificaciones': None, 'uc_auditoria': None, 'uc_integracion': None}))
    metadatos.create_all(motor)

    def identidad(_solicitud):
        return httpx.Response(200, json={"usuario": {"id": 1, "rol": "Administrador"}})

    config = Configuracion("sqlite://", "http://monolito.interno", "secreto-prueba")
    cliente = TestClient(crear_app(config, httpx.MockTransport(identidad), motor))   # sin "with"
    cliente.cookies.set("uc_access", "admin")
    assert cliente.get("/administracion/auditoria").status_code == 200
    assert cliente.get("/administracion/auditoria").status_code == 200
