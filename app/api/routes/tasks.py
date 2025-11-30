from typing import Annotated
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.dependencies import get_current_user, require_role
from app.models.member import Member
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskListResponse
from app.services.task import task_service
from app.core.enums import RoleType, TaskStatus

router = APIRouter(
    prefix="/tasks",
    tags=["Tareas"]
)


@router.post(
    "/",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear tarea",
    description="""
    Crea una nueva tarea.
    
    **Permisos:**
    - ADMIN: puede crear tareas
    - MANAGER: puede crear tareas
    - MEMBER: NO puede crear tareas
    
    **Campos:**
    - title: obligatorio
    - description: opcional
    - due_date: opcional
    - assigned_to: opcional (ID del usuario a asignar)
    
    **Notas:**
    - El estado siempre inicia como PENDING
    - El created_by se establece automáticamente al usuario autenticado
    
    **Requiere:** Token JWT válido (ADMIN o MANAGER)
    
    **Devuelve:** Tarea creada con información completa
    
    **Errores comunes:**
    - 403: Members no pueden crear tareas
    - 404: Usuario asignado no existe
    - 400: Usuario asignado está inactivo
    """
)
def create_task(
    task_data: TaskCreate,
    current_user: Annotated[Member, Depends(require_role(RoleType.ADMIN, RoleType.MANAGER))],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Crea una nueva tarea - solo ADMIN y MANAGER.
    """
    return task_service.create(db, task_data, current_user)


@router.get(
    "/my-tasks",
    response_model=TaskListResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener mis tareas",
    description="""
    Obtiene las tareas del usuario autenticado.
    
    **Para cada rol:**
    - MEMBER: tareas asignadas a él o creadas por él
    - MANAGER: todas sus tareas (mejor usar /tasks con filtros)
    - ADMIN: todas sus tareas (mejor usar /tasks con filtros)
    
    **Parámetros de paginación:**
    - skip: número de registros a saltar (default: 0)
    - limit: número máximo de registros (default: 100, max: 100)
    
    **Requiere:** Token JWT válido
    
    **Devuelve:** Lista de tareas del usuario con metadatos de paginación
    """
)
def get_my_tasks(
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    skip: int = Query(0, ge=0, description="Registros a saltar"),
    limit: int = Query(100, ge=1, le=100,
                       description="Número máximo de registros")
):
    """
    Endpoint conveniente para obtener tus propias tareas.
    """
    return task_service.get_my_tasks(db, current_user, skip=skip, limit=limit)


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener tarea por ID",
    description="""
    Obtiene información de una tarea específica.
    
    **Permisos:**
    - ADMIN: puede ver cualquier tarea
    - MANAGER: puede ver cualquier tarea
    - MEMBER: solo puede ver tareas asignadas a él o creadas por él
    
    **Requiere:** Token JWT válido
    
    **Devuelve:** Información completa de la tarea
    
    **Errores comunes:**
    - 404: Tarea no encontrada
    - 403: Sin permisos para ver esta tarea
    """
)
def get_task_by_id(
    task_id: int,
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Obtiene una tarea específica con validación RBAC.
    """
    return task_service.get_by_id(db, task_id, current_user)


@router.get(
    "/",
    response_model=TaskListResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar tareas",
    description="""
    Obtiene lista de tareas con paginación y filtros opcionales.
    
    **Permisos:**
    - ADMIN: ve todas las tareas del sistema
    - MANAGER: ve todas las tareas del sistema
    - MEMBER: solo ve tareas relacionadas con él
    
    **Parámetros:**
    - skip: registros a saltar (default: 0)
    - limit: número máximo de registros (default: 100, max: 100)
    - status: filtrar por estado (opcional: pending, completed, cancelled)
    
    **Requiere:** Token JWT válido
    
    **Devuelve:** Lista de tareas con metadatos de paginación
    """
)
def list_tasks(
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    skip: int = Query(0, ge=0, description="Registros a saltar"),
    limit: int = Query(
        100, ge=1, le=100, description="Número máximo de registros"),
    status: TaskStatus | None = Query(None, description="Filtrar por estado")
):
    """
    Lista tareas con paginación y filtros opcionales.

    El filtrado por rol se maneja en el service.
    """
    return task_service.get_all(db, current_user, skip=skip, limit=limit, status=status)


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar tarea",
    description="""
    Actualiza una tarea existente.
    
    **Permisos complejos:**
    - ADMIN: puede actualizar cualquier campo de cualquier tarea
    - MANAGER: puede actualizar cualquier campo de cualquier tarea
    - MEMBER: solo puede cambiar el STATUS de tareas asignadas a él
    
    **Campos actualizables (según rol):**
    - title, description, due_date, assigned_to, status: ADMIN y MANAGER
    - status: MEMBER (solo en sus tareas asignadas)
    
    **Nota importante:**
    Los Members NO pueden cambiar título, descripción ni asignación.
    Esto mantiene la integridad del scope definido por managers.
    
    **Requiere:** Token JWT válido
    
    **Devuelve:** Tarea actualizada
    
    **Errores comunes:**
    - 404: Tarea no encontrada
    - 403: Sin permisos para actualizar esta tarea o estos campos
    - 400: Usuario asignado no existe o está inactivo
    """
)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Actualiza una tarea con validación RBAC compleja.
    """
    return task_service.update(db, task_id, task_data, current_user)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_200_OK,
    summary="Eliminar tarea",
    description="""
    Elimina una tarea del sistema (soft delete).
    
    **Permisos:**
    - ADMIN: puede eliminar cualquier tarea
    - MANAGER: puede eliminar solo las tareas que él creó
    - MEMBER: NO puede eliminar tareas
    
    **Importante:**
    - La eliminación es lógica (soft delete), no física
    - La tarea permanece en la base de datos para auditoría
    
    **Requiere:** Token JWT válido (ADMIN o MANAGER)
    
    **Devuelve:** Mensaje de confirmación
    
    **Errores comunes:**
    - 404: Tarea no encontrada
    - 403: Sin permisos para eliminar esta tarea
    """
)
def delete_task(
    task_id: int,
    current_user: Annotated[Member, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """
    Elimina una tarea (soft delete) con validación RBAC.
    """
    return task_service.delete(db, task_id, current_user)
