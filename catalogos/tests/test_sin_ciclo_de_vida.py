"""Vercel puede no ejecutar el ciclo de vida: el motor y el cliente se crean al primer uso."""

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.configuracion import Configuracion
from app.main import crear_app

CABECERAS = {"Cookie": "uc_access=vigente; rol=admin", "X-CSRF-TOKEN": "correcto"}


def test_catalogos_responde_sin_ejecutar_el_ciclo_de_vida():
    motor = (create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
             .execution_options(schema_translate_map={
                 'uc_identidad': None, 'uc_catalogos': None, 'uc_incidencias': None,
                 'uc_notificaciones': None, 'uc_auditoria': None, 'uc_integracion': None}))
    with motor.begin() as conexion:
        conexion.execute(text("CREATE TABLE configuraciones_sistema (id INTEGER PRIMARY KEY, "
                              "clave TEXT UNIQUE, valor TEXT NOT NULL, descripcion TEXT)"))
        conexion.execute(text("INSERT INTO configuraciones_sistema (clave, valor) VALUES "
                              "('UMBRAL_CONFIANZA_IA', '70')"))

    def identidad(_solicitud):
        return httpx.Response(200, json={"usuario": {"id": 3, "rol": "Administrador"}})

    cliente = TestClient(crear_app(Configuracion("sqlite://", "http://identidad:8006"),
                                   httpx.MockTransport(identidad), motor))   # sin "with"
    assert cliente.get("/administracion/configuracion", headers=CABECERAS).status_code == 200
    assert cliente.get("/administracion/configuracion", headers=CABECERAS).status_code == 200
