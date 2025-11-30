import os
import logging
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.logging_config import setup_logging
from app.api.routes import auth, members, tasks
from app.middleware.security_headers import SecurityHeadersMiddleware


# Configuración de loggin
setup_logging(settings.ENVIRONMENT)

logger = logging.getLogger("kairo.api")

# Crear instancia de FastAPI con metadata
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="""
    API de gestión de tareas con autenticación JWT y RBAC.
    
    ## Características principales:
    
    * **Autenticación JWT**: Registro y login de usuarios con tokens seguros
    * **RBAC Nivel 1**: Control de acceso basado en roles (Admin, Manager, Member)
    * **Gestión de tareas**: CRUD completo con asignaciones y estados
    * **Soft delete**: Auditoría completa sin pérdida de datos
    * **Arquitectura SOLID**: Código mantenible y escalable
    
    ## Roles y permisos:
    
    ### Admin
    - Control total del sistema
    - Puede gestionar usuarios y roles
    - Puede crear, modificar y eliminar cualquier tarea
    
    ### Manager
    - Puede crear y asignar tareas
    - Puede ver todas las tareas
    - Puede modificar cualquier tarea
    - Puede eliminar solo las tareas que creó
    - Puede ver usuarios pero no modificarlos (excepto cambiar roles)
    
    ### Member
    - Puede ver tareas asignadas a él o que creó
    - Puede cambiar el estado de tareas asignadas a él
    - No puede crear ni eliminar tareas
    - Solo puede ver su propio perfil
    
    ## Autenticación:
    
    1. Registrarse en `/api/v1/auth/register` o hacer login en `/api/v1/auth/login`
    2. Copiar el token JWT de la respuesta
    3. Hacer clic en el botón "Authorize" arriba a la derecha
    4. Pegar el token en el campo de texto
    5. Ahora puedes usar todos los endpoints protegidos
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json"
)

# State del limiter para rate limit de los login
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middleware de security headers
app.add_middleware(SecurityHeadersMiddleware)

# Configurar CORS
# CORS (Cross-Origin Resource Sharing) permite que tu frontend en otro dominio
# pueda hacer requests a esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,  # Dominios permitidos
    allow_credentials=True,  # Permite cookies y headers de autenticación
    # Permite los métodos HTTP (GET, POST, etc.)
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    # Permite todos los headers
    allow_headers=["content-type", "authorization"],
    max_age=600,  # Cache preflight por 10 minutos
)


if os.getenv("ENVIRONMENT") == "production":
    app.add_middleware(HTTPSRedirectMiddleware)
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[
            "kairo.rodriguezalberto.com",
            "www.kairo.rodriguezalberto.com"
        ]
    )


# Incluir routers
# Cada router maneja un grupo de endpoints relacionados
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(members.router, prefix=settings.API_V1_PREFIX)
app.include_router(tasks.router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["Root"])
def read_root():
    """
    Endpoint raíz de la API.

    Devuelve información básica sobre la API y enlaces útiles.
    """
    return {
        "message": f"Bienvenido a {settings.PROJECT_NAME}",
        "version": settings.VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health"
    }


@app.get("/health", tags=["Health"])
def health_check():
    """
    Health check endpoint.

    Útil para monitoreo y verificar que la API está funcionando.
    En producción, este endpoint puede verificar conexiones a base de datos,
    servicios externos, etc.
    """
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION
    }


# Event handlers para startup y shutdown
@app.on_event("startup")
async def startup_event():
    """
    Se ejecuta cuando la aplicación inicia.

    Aquí puedes inicializar conexiones, cargar datos, etc.
    Por ahora solo imprimimos un mensaje.
    """
    logger.info(
        "%s v%s iniciado", settings.PROJECT_NAME, settings.VERSION,
        extra={
            "environment": settings.ENVIRONMENT,
            "api_version": settings.VERSION
        }
    )

    print(f"🚀 {settings.PROJECT_NAME} v{settings.VERSION} iniciado")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Se ejecuta cuando la aplicación se cierra.

    Aquí puedes cerrar conexiones, guardar estado, etc.
    """
    print(f"👋 {settings.PROJECT_NAME} detenido")


# Manejador global de excepciones (opcional pero recomendado)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Manejador personalizado para errores de validación de Pydantic.

    Devuelve mensajes de error más amigables que los defaults de FastAPI.
    """
    errors = []
    for error in exc.errors():
        errors.append({
            "field": " -> ".join(str(x) for x in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Error de validación",
            "errors": errors
        }
    )


# Manejador de errores de base de datos
@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    """
    Manejador para errores de base de datos.

    En desarrollo, muestra el error completo.
    En producción, muestra mensaje genérico para no revelar estructura de BD.
    """

    # Loggear el error completo (para debugging)
    logger.error("Database error: %s", str(exc), exc_info=True)

    # En producción, mensaje genérico
    if os.getenv("ENVIRONMENT") == "production":
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "Error interno del servidor. Por favor contacta al administrador.",
                "error_id": "DB_ERROR"  # ID para correlacionar con logs
            }
        )

    # En desarrollo, mostrar detalles
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Error de base de datos",
            "error": str(exc),
            "type": type(exc).__name__
        }
    )


# Manejador genérico de excepciones
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Manejador de último recurso para excepciones no capturadas.

    Previene que stack traces completos se envíen al cliente en producción.
    """

    # Loggear error completo
    logger.error(
        "Unhandled exception: %s", str(exc),
        exc_info=True,
        extra={
            "path": request.url.path,
            "method": request.method,
            "client": request.client.host if request.client else None
        }
    )

    # En producción, mensaje genérico
    if os.getenv("ENVIRONMENT") == "production":
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "Error interno del servidor. Por favor contacta al administrador."
            }
        )

    # En desarrollo, mostrar detalles
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Error no manejado",
            "error": str(exc),
            "type": type(exc).__name__
        }
    )
