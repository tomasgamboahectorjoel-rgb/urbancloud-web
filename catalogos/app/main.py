"""HTTP de Catálogos; la validación de sesión pertenece a Identidad."""
# Se despliega desde Git en el proyecto de Vercel urbancloud-web-catalogos.

import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import SQLAlchemyError

from .configuracion import Configuracion, configurar
from .configuraciones import ConfiguracionNueva
from . import configuraciones, institucion
from .consultas import obtener_catalogos
from .esquemas import Catalogos

registro = logging.getLogger(__name__)


def crear_app(
    configuracion: Configuracion | None = None,
    transporte_autenticacion: httpx.AsyncBaseTransport | None = None,
    motor_bd: Engine | None = None,
) -> FastAPI:
    config = configuracion or configurar()

    def preparar(aplicacion: FastAPI) -> None:
        """Vercel puede no ejecutar el ciclo de vida: el estado se crea la primera vez que hace falta."""
        if getattr(aplicacion.state, "motor", None) is None:
            opciones = {"pool_pre_ping": True}
            if config.database_url.startswith("postgresql+psycopg://"):
                opciones["connect_args"] = {"prepare_threshold": None}
                opciones.update(pool_size=2, max_overflow=3)   # pocas conexiones por instancia
            aplicacion.state.motor = motor_bd or create_engine(config.database_url, **opciones)
        if getattr(aplicacion.state, "autenticacion", None) is None:
            aplicacion.state.autenticacion = httpx.AsyncClient(
                transport=transporte_autenticacion,
                timeout=config.timeout_autenticacion,
                trust_env=False,
                follow_redirects=False,
            )

    @asynccontextmanager
    async def ciclo_vida(aplicacion: FastAPI):
        preparar(aplicacion)
        try:
            yield
        finally:
            await aplicacion.state.autenticacion.aclose()
            aplicacion.state.autenticacion = None
            if motor_bd is None:
                aplicacion.state.motor.dispose()
                aplicacion.state.motor = None

    async def asegurar_estado(solicitud: Request) -> None:
        preparar(solicitud.app)

    app = FastAPI(
        title="UrbanCloud AI - Catálogos",
        version="0.1.0",
        lifespan=ciclo_vida,
        dependencies=[Depends(asegurar_estado)],
    )

    @app.exception_handler(HTTPException)
    async def error_http(_solicitud: Request, error: HTTPException):
        return JSONResponse({"mensaje": str(error.detail)},
                            status_code=error.status_code)

    @app.get("/health", tags=["Operación"])
    def salud():
        return {"estado": "ok", "componente": "catalogos",
                "base_verificada": False, "autenticacion_verificada": False}

    async def exigir_sesion(solicitud: Request):
        cookie = solicitud.headers.get("cookie")
        if not cookie:
            return JSONResponse(
                {"mensaje": "Tu sesión terminó. Inicia sesión nuevamente."},
                status_code=401,
            )
        try:
            respuesta = await solicitud.app.state.autenticacion.get(
                f"{config.identidad_url}/dashboard",
                headers={"Cookie": cookie},
            )
        except httpx.RequestError:
            registro.warning("Servicio de Identidad no disponible.")
            return JSONResponse(
                {"mensaje": "El servidor no está disponible."}, status_code=503,
            )
        if respuesta.status_code != 200:
            return Response(
                content=respuesta.content,
                status_code=respuesta.status_code,
                headers={"Content-Type": respuesta.headers.get(
                    "content-type", "application/json",
                )},
            )
        return None

    @app.get("/catalogos", response_model=Catalogos, tags=["Catálogos"])
    async def listar(solicitud: Request, _sesion=Depends(exigir_sesion)):
        if isinstance(_sesion, Response):
            return _sesion
        try:
            # Consulta síncrona: se ejecuta en un hilo para no bloquear el bucle de eventos.
            return await run_in_threadpool(obtener_catalogos, solicitud.app.state.motor)
        except SQLAlchemyError:
            registro.exception("La lectura de catálogos falló.")
            return JSONResponse(
                {"mensaje": "El servidor no está disponible."}, status_code=503,
            )

    async def exigir_administrador(solicitud: Request) -> int:
        cookie = solicitud.headers.get("cookie")
        if not cookie:
            raise HTTPException(401, "Tu sesión terminó. Inicia sesión nuevamente.")
        escritura = solicitud.method == "PATCH"
        ruta = "/sesion/validar" if escritura else "/dashboard"
        cabeceras = {"Cookie": cookie}
        if escritura:
            cabeceras["X-CSRF-TOKEN"] = solicitud.headers.get("X-CSRF-TOKEN", "")
        try:
            respuesta = await solicitud.app.state.autenticacion.request(
                "POST" if escritura else "GET",
                config.identidad_url + ruta,
                headers=cabeceras,
            )
        except httpx.TimeoutException:
            raise HTTPException(504, "El servidor tardó demasiado en responder.") from None
        except httpx.RequestError:
            raise HTTPException(503, "El servidor no está disponible.") from None
        if respuesta.status_code != 200:
            raise HTTPException(respuesta.status_code,
                                respuesta.json().get("mensaje", "Sesión no válida."))
        usuario = respuesta.json()["usuario"]
        if usuario["rol"] != "Administrador":
            raise HTTPException(403, "No tienes permiso para realizar esta acción.")
        return int(usuario["id"])

    @app.get("/administracion/configuracion", tags=["Configuración"])
    def leer_configuracion(solicitud: Request,
                          _actor: int = Depends(exigir_administrador)):
        try:
            return configuraciones.listar(solicitud.app.state.motor)
        except SQLAlchemyError:
            registro.exception("No se pudo leer la configuración.")
            raise HTTPException(503, "El servidor no está disponible.") from None

    @app.patch("/administracion/configuracion", tags=["Configuración"])
    def guardar_configuracion(solicitud: Request, datos: ConfiguracionNueva,
                             actor: int = Depends(exigir_administrador)):
        try:
            return configuraciones.guardar(solicitud.app.state.motor, actor, datos)
        except SQLAlchemyError:
            registro.exception("No se pudo guardar la configuración.")
            raise HTTPException(503, "El servidor no está disponible.") from None

    @app.get("/institucion", tags=["Institución"])
    def institucion_publica(solicitud: Request):
        # Pública: la portada la necesita antes de iniciar sesión.
        try:
            return institucion.leer(solicitud.app.state.motor)
        except SQLAlchemyError:
            registro.exception("No se pudo leer la institución.")
            raise HTTPException(503, "El servidor no está disponible.") from None

    @app.get("/administracion/institucion", tags=["Institución"])
    def leer_institucion(solicitud: Request, _actor: int = Depends(exigir_administrador)):
        try:
            return institucion.leer(solicitud.app.state.motor)
        except SQLAlchemyError:
            registro.exception("No se pudo leer la institución.")
            raise HTTPException(503, "El servidor no está disponible.") from None

    @app.patch("/administracion/institucion", tags=["Institución"])
    def guardar_institucion(solicitud: Request, datos: institucion.InstitucionNueva,
                            actor: int = Depends(exigir_administrador)):
        try:
            return institucion.guardar(solicitud.app.state.motor, actor, datos)
        except SQLAlchemyError:
            registro.exception("No se pudo guardar la institución.")
            raise HTTPException(503, "El servidor no está disponible.") from None

    return app


app = crear_app()
