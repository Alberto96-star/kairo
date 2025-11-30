from datetime import timedelta
from typing import Annotated
from fastapi import APIRouter, Depends, status, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.schemas.member import MemberCreate, MemberLogin, TokenResponse
from app.services.auth import auth_service
from app.core.rate_limit import limiter
from app.core.security import create_access_token
from app.core.config import settings

router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"]
)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo usuario",
    description="""
    Registra un nuevo usuario en el sistema.
    
    **Requiere:**
    - Username único
    - Email único (opcional pero si se proporciona debe ser único)
    - Password con mínimo 8 caracteres, al menos una letra y un número
    - Role ID válido
    
    **Devuelve:**
    - Token JWT para autenticación inmediata
    - Información del usuario creado (sin password)
    
    **Errores comunes:**
    - 400: Username o email ya existe
    - 404: El rol especificado no existe
    """
)
@limiter.limit("2/hour")
def register(
    request: Request,
    user_data: MemberCreate,
    db: Annotated[Session, Depends(get_db)]
):
    """
    Endpoint de registro de usuarios.

    Este endpoint permite registrar nuevos usuarios y automáticamente
    los autentica devolviendo un token JWT.
    """
    # Registramos el usuario
    new_user = auth_service.register(db, user_data)

    # Generamos el token directamente usando la información del usuario recién creado
    # En lugar de volver a buscar el usuario en la base de datos

    access_token_expires = timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={
            "sub": str(new_user.id),
            "username": new_user.username,
            "role": new_user.role_name
        },
        expires_delta=access_token_expires
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=new_user
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión",
    description="""
    Autentica un usuario y devuelve un token JWT.
    
    **Requiere:**
    - Username válido
    - Password correcto
    
    **Devuelve:**
    - Token JWT con expiración configurada en settings
    - Información del usuario autenticado
    
    **Errores comunes:**
    - 401: Credenciales incorrectas (username o password inválido)
    - 403: Usuario inactivo
    
    **Nota de seguridad:**
    El mensaje de error es genérico para no revelar si el username existe o no.
    """
)
@limiter.limit("5/minute")
def login(
    request: Request,
    credentials: MemberLogin,
    db: Annotated[Session, Depends(get_db)]
):
    """
    Endpoint de login.

    Valida credenciales y devuelve token JWT si son correctas.
    """
    return auth_service.login(db, credentials)


@router.get(
    "/check-username/{username}",
    status_code=status.HTTP_200_OK,
    summary="Verificar disponibilidad de username"
)
@limiter.limit("30/minute")
async def check_username(
    request: Request,
    username: str,
    db: Annotated[Session, Depends(get_db)]
):
    """
    Verifica si un username está disponible.

    Útil para validación en tiempo real en el frontend.
    """
    from app.repositories.member import member_repository

    exists = member_repository.username_exists(db, username)

    return {
        "username": username,
        "available": not exists
    }
