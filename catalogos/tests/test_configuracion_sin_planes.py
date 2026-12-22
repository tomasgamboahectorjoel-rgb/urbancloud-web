"""La configuración avanzada es del administrador; no depende de ningún plan."""

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.configuracion import Configuracion
from app.main import crear_app

CABECERAS = {"Cookie": "uc_access=vigente; rol=admin", "X-CSRF-TOKEN": "correcto"}


def _motor():
    motor = (create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool,
    ).execution_options(schema_translate_map={
        'uc_identidad': None, 'uc_catalogos': None, 'uc_incidencias': None,
        'uc_notificaciones': None, 'uc_auditoria': None, 'uc_integracion': None}))
    with motor.begin() as conexion:
        conexion.execute(text("CREATE TABLE configuraciones_sistema (id INTEGER PRIMARY KEY, "
                              "clave TEXT UNIQUE, valor TEXT NOT NULL, descripcion TEXT)"))
        conexion.execute(text("INSERT INTO configuraciones_sistema (clave, valor) VALUES "
                              "('UMBRAL_CONFIANZA_IA', '70'), ('ALERTAS_DUPLICADOS_ACTIVAS', 'true')"))
    return motor


def _cliente(rol="Administrador"):
    def identidad(_solicitud):
        return httpx.Response(200, json={"usuario": {"id": 3, "rol": rol}})

    return TestClient(crear_app(
        Configuracion("sqlite://", "http://identidad:8006"),
        httpx.MockTransport(identidad), _motor()))


def test_el_administrador_lee_la_configuracion_sin_planes():
    with _cliente() as cliente:
        assert cliente.get("/administracion/configuracion", headers=CABECERAS).status_code == 200


def test_quien_no_es_administrador_no_ve_la_configuracion():
    with _cliente(rol="Supervisor") as cliente:
        assert cliente.get("/administracion/configuracion", headers=CABECERAS).status_code == 403
