from typing import Annotated
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.dependencies import get_current_user, require_role
from app.models.member import Member
from app.schemas.member import MemberUpdate, MemberResponse, PasswordChange
from app.services.member import member_service
from app.core.enums import RoleType

router = APIRouter(
    prefix="/members",
    tags=["Usuarios"]
)


@router.get(
    "/me",
    response_model=MemberResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener mi perfil",
    description="""
    Obtiene la información del usuario autenticado.
    
    **Requiere:** Token JWT válido
    
    **Devuelve:** Información completa del usuario actual
    """
)
def get_my_profile(
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Endpoint conveniente para obtener tu propio perfil.

    Equivalente a GET /members/{tu_id} pero más simple para el cliente.
    """
    return member_service.get_by_id(db, current_user.id, current_user)


@router.get(
    "/{user_id}",
    response_model=MemberResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener usuario por ID",
    description="""
    Obtiene información de un usuario específico.
    
    **Permisos:**
    - ADMIN: puede ver cualquier usuario
    - MANAGER: puede ver cualquier usuario
    - MEMBER: solo puede ver su propio perfil
    
    **Requiere:** Token JWT válido
    
    **Devuelve:** Información del usuario solicitado
    
    **Errores comunes:**
    - 404: Usuario no encontrado
    - 403: Sin permisos para ver este usuario
    """
)
def get_user_by_id(
    user_id: int,
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Obtiene un usuario específico por ID con validación RBAC.
    """
    return member_service.get_by_id(db, user_id, current_user)


@router.get(
    "/",
    response_model=list[MemberResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar usuarios",
    description="""
    Obtiene lista de usuarios con paginación.
    
    **Permisos:**
    - ADMIN: puede listar todos los usuarios
    - MANAGER: puede listar todos los usuarios
    - MEMBER: NO tiene permiso (debe usar /members/me)
    
    **Requiere:** Token JWT válido (ADMIN o MANAGER)
    
    **Parámetros de paginación:**
    - skip: número de registros a saltar (default: 0)
    - limit: número máximo de registros (default: 100, max: 100)
    
    **Devuelve:** Lista de usuarios
    
    **Errores comunes:**
    - 403: Members no pueden listar usuarios
    """
)
def list_users(
    current_user: Annotated[Member, Depends(require_role(RoleType.ADMIN, RoleType.MANAGER))],
    db: Annotated[Session, Depends(get_db)],
    skip: int = Query(0, ge=0, description="Registros a saltar"),
    limit: int = Query(
        100, ge=1, le=100, description="Número máximo de registros")
):
    """
    Lista usuarios con paginación.

    require_role asegura que solo ADMIN y MANAGER puedan acceder.
    """
    return member_service.get_all(db, current_user, skip=skip, limit=limit)


@router.patch(
    "/{user_id}",
    response_model=MemberResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar usuario",
    description="""
    Actualiza información de un usuario.
    
    **Permisos:**
    - ADMIN: puede actualizar cualquier usuario, incluyendo cambiar roles
    - MANAGER: puede actualizar cualquier usuario, pero NO puede cambiar roles
    - MEMBER: solo puede actualizar su propio perfil (sin cambiar rol ni is_active)
    
    **Campos actualizables:**
    - full_name, email, phone: todos los roles
    - is_active: solo ADMIN y MANAGER
    - role_id: solo ADMIN
    
    **Nota:** No se puede cambiar username por razones de auditoría.
    Para cambiar password, usar endpoint separado (no implementado aún).
    
    **Requiere:** Token JWT válido
    
    **Devuelve:** Usuario actualizado
    
    **Errores comunes:**
    - 404: Usuario no encontrado
    - 403: Sin permisos para actualizar este usuario o estos campos
    - 400: Email ya en uso
    """
)
def update_user(
    user_id: int,
    user_data: MemberUpdate,
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Actualiza un usuario con validación RBAC compleja.

    Las reglas de qué campos puede cambiar quién están en el service.
    """
    return member_service.update(db, user_id, user_data, current_user)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_200_OK,
    summary="Eliminar usuario",
    description="""
    Elimina un usuario del sistema (soft delete).
    
    **Permisos:**
    - ADMIN: puede eliminar cualquier usuario excepto a sí mismo
    - MANAGER: NO puede eliminar usuarios
    - MEMBER: NO puede eliminar usuarios
    
    **Importante:** 
    - La eliminación es lógica (soft delete), no física
    - No puedes eliminarte a ti mismo
    - Las tareas del usuario eliminado persisten
    
    **Requiere:** Token JWT válido (ADMIN)
    
    **Devuelve:** Mensaje de confirmación
    
    **Errores comunes:**
    - 404: Usuario no encontrado
    - 403: Solo admins pueden eliminar usuarios
    - 400: Intento de auto-eliminación
    """
)
def delete_user(
    user_id: int,
    current_user: Annotated[Member, Depends(require_role(RoleType.ADMIN))],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Elimina un usuario (soft delete) - solo ADMIN.
    """
    return member_service.delete(db, user_id, current_user)


@router.post(
    "/{user_id}/change-password",
    status_code=status.HTTP_200_OK,
    summary="Cambiar contraseña",
    description="""
    Cambia la contraseña de un usuario.
    
    **Reglas de seguridad:**
    - Solo puedes cambiar tu propia contraseña
    - Debes proporcionar tu contraseña actual correcta
    - La nueva contraseña debe ser diferente de la actual
    - La nueva contraseña debe cumplir los requisitos de complejidad
    
    **Ni siquiera Admin puede cambiar contraseñas de otros usuarios.**
    Esto previene abuse de privilegios. Si Admin necesita dar acceso
    a una cuenta, debe usar funcionalidad de "reset password" (no implementado).
    
    **Requiere:** Token JWT válido
    
    **Campos requeridos:**
    - current_password: Tu contraseña actual
    - new_password: Nueva contraseña (mínimo 8 caracteres, al menos 1 letra y 1 número)
    - confirm_password: Confirmación de la nueva contraseña
    
    **Devuelve:** Mensaje de confirmación
    
    **Errores comunes:**
    - 403: Intento de cambiar contraseña de otro usuario
    - 401: Contraseña actual incorrecta
    - 400: Nueva contraseña igual a la actual
    - 422: Contraseñas no coinciden o no cumplen requisitos
    """
)
def change_password(
    user_id: int,
    password_data: PasswordChange,
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Cambia la contraseña del usuario autenticado.

    Solo el usuario puede cambiar su propia contraseña.
    """
    return member_service.change_password(db, user_id, password_data, current_user)
