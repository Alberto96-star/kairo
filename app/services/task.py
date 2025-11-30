from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.member import Member
from app.models.task import Task
from app.repositories.task import task_repository
from app.repositories.member import member_repository
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskListResponse
from app.core.enums import RoleType, TaskStatus
from app.core.limits import get_max_tasks_for_role


class TaskService:
    """
    Service para operaciones CRUD de Tasks.

    Responsabilidades (SRP):
    - Gestionar tareas (crear, actualizar, eliminar)
    - Validar permisos RBAC específicos para tareas
    - Aplicar reglas de negocio (quién puede modificar qué)
    - Gestionar asignaciones y cambios de estado
    """

    def create(self, db: Session, task_data: TaskCreate, current_user: Member) -> TaskResponse:
        """
        Crea una nueva tarea con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: puede crear tareas
        - MANAGER: puede crear tareas
        - MEMBER: NO puede crear tareas

        El created_by se establece automáticamente al usuario autenticado.
        El status siempre inicia como PENDING.

        Args:
            db: Sesión de base de datos
            task_data: Datos de la tarea a crear
            current_user: Usuario autenticado

        Returns:
            TaskResponse: Tarea creada

        Raises:
            HTTPException: 403 si MEMBER intenta crear tarea
            HTTPException: 404 si el usuario asignado no existe
            HTTPException: 500 si hay error al crear
        """
        current_role = RoleType(current_user.role.name)

        # Validación RBAC: MEMBER no puede crear tareas
        if current_role == RoleType.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Los miembros no pueden crear tareas. Contacta a un manager o admin."
            )

        user_tasks = task_repository.get_user_tasks(
            db, current_user.id, skip=0, limit=10000)
        active_tasks = [t for t in user_tasks if not t.is_deleted]
        max_allowed = get_max_tasks_for_role(current_user.role.name)

        if len(active_tasks) >= max_allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Has alcanzado el límite de {max_allowed} tareas activas para tu rol. "
                f"Elimina o completa tareas existentes antes de crear nuevas."
            )

        # Validar que el usuario asignado exista (si se proporciona)
        if task_data.assigned_to:
            assignee = member_repository.get_by_id(db, task_data.assigned_to)
            if not assignee:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El usuario con ID {task_data.assigned_to} no existe"
                )
            if not assignee.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No puedes asignar tareas a un usuario inactivo"
                )

        # Preparar datos para crear la tarea
        task_dict = task_data.model_dump()
        task_dict['created_by'] = current_user.id
        task_dict['status'] = TaskStatus.PENDING  # Siempre inicia como PENDING

        try:
            # Crear la tarea
            db_task = task_repository.create(db, task_dict)

            # Recargar con relaciones para devolver información completa
            db_task = task_repository.get_by_id_with_relations(db, db_task.id)

            # Transformar a schema de respuesta
            return self._task_to_response(db_task)
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al crear tarea: {str(e)}"
            ) from e

    def get_by_id(self, db: Session, task_id: int, current_user: Member) -> TaskResponse:
        """
        Obtiene una tarea por ID con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: puede ver cualquier tarea
        - MANAGER: puede ver cualquier tarea
        - MEMBER: solo puede ver tareas que le están asignadas o que él creó

        Args:
            db: Sesión de base de datos
            task_id: ID de la tarea
            current_user: Usuario autenticado

        Returns:
            TaskResponse: Datos de la tarea

        Raises:
            HTTPException: 404 si la tarea no existe
            HTTPException: 403 si no tiene permisos para ver esta tarea
        """
        # Obtener la tarea con relaciones
        task = task_repository.get_by_id_with_relations(db, task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tarea con ID {task_id} no encontrada"
            )

        # Validar permisos
        if not self._can_view_task(task, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para ver esta tarea"
            )

        return self._task_to_response(task)

    def get_all(
        self,
        db: Session,
        current_user: Member,
        skip: int = 0,
        limit: int = 100,
        status: TaskStatus | None = None
    ) -> TaskListResponse:
        """
        Obtiene lista de tareas con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: ve todas las tareas del sistema
        - MANAGER: ve todas las tareas del sistema
        - MEMBER: solo ve tareas asignadas a él o creadas por él

        Args:
            db: Sesión de base de datos
            current_user: Usuario autenticado
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros
            status: Filtrar por estado (opcional)

        Returns:
            TaskListResponse: Lista de tareas con metadatos de paginación
        """
        current_role = RoleType(current_user.role.name)

        # Dependiendo del rol, obtenemos diferentes tareas
        if current_role in [RoleType.ADMIN, RoleType.MANAGER]:
            # ADMIN y MANAGER ven todas las tareas
            if status:
                tasks = task_repository.get_by_status(
                    db, status, skip=skip, limit=limit)
            else:
                tasks = task_repository.get_all(db, skip=skip, limit=limit)

            # Contar total para paginación (sin filtro de usuario)
            if status:
                total = task_repository.count_by_status(db, status)
            else:
                total = db.query(Task).filter(
                    Task.deleted_at.is_(None)).count()
        else:
            # MEMBER solo ve sus tareas relacionadas
            tasks = task_repository.get_user_tasks(
                db, current_user.id, skip=skip, limit=limit)

            # Si hay filtro de status, filtramos en memoria (no es óptimo pero funciona)
            if status:
                tasks = [t for t in tasks if t.status == status]

            # Contar total de tareas del usuario
            all_user_tasks = task_repository.get_user_tasks(
                db, current_user.id, skip=0, limit=10000)
            total = len(all_user_tasks)

        # Transformar a schemas de respuesta
        task_responses = [self._task_to_response(task) for task in tasks]

        return TaskListResponse(
            tasks=task_responses,
            total=total,
            page=skip // limit + 1 if limit > 0 else 1,
            page_size=limit
        )

    def update(
        self,
        db: Session,
        task_id: int,
        task_data: TaskUpdate,
        current_user: Member
    ) -> TaskResponse:
        """
        Actualiza una tarea con validación de permisos RBAC.

        Reglas RBAC complejas:
        - ADMIN: puede actualizar cualquier campo de cualquier tarea
        - MANAGER: puede actualizar cualquier campo de cualquier tarea
        - MEMBER: solo puede actualizar el STATUS de tareas asignadas a él
                  (no puede cambiar título, descripción, asignación, etc.)

        Args:
            db: Sesión de base de datos
            task_id: ID de la tarea a actualizar
            task_data: Datos a actualizar
            current_user: Usuario autenticado

        Returns:
            TaskResponse: Tarea actualizada

        Raises:
            HTTPException: 404 si la tarea no existe
            HTTPException: 403 si no tiene permisos
            HTTPException: 400 si hay validaciones fallidas
        """
        # Obtener la tarea
        task = task_repository.get_by_id_with_relations(db, task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tarea con ID {task_id} no encontrada"
            )

        current_role = RoleType(current_user.role.name)

        # Preparar datos para actualización
        update_dict = task_data.model_dump(exclude_unset=True)

        # Validaciones según el rol
        if current_role == RoleType.MEMBER:
            # MEMBER solo puede actualizar tareas asignadas a él
            if task.assigned_to != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Solo puedes actualizar tareas asignadas a ti"
                )

            # MEMBER solo puede cambiar el status, nada más
            allowed_fields = {'status'}
            provided_fields = set(update_dict.keys())
            forbidden_fields = provided_fields - allowed_fields

            if forbidden_fields:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Los miembros solo pueden cambiar el estado de la tarea. "
                    f"Campos no permitidos: {', '.join(forbidden_fields)}"
                )

        # Validar que el usuario asignado exista (si se está cambiando)
        if 'assigned_to' in update_dict and update_dict['assigned_to']:
            assignee = member_repository.get_by_id(
                db, update_dict['assigned_to'])
            if not assignee:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El usuario con ID {update_dict['assigned_to']} no existe"
                )
            if not assignee.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No puedes asignar tareas a un usuario inactivo"
                )

        # Agregar auditoría de quién modificó
        update_dict['updated_by'] = current_user.id

        try:
            # Actualizar la tarea
            updated_task = task_repository.update(db, task, update_dict)

            # Recargar con relaciones
            updated_task = task_repository.get_by_id_with_relations(
                db, updated_task.id)

            return self._task_to_response(updated_task)
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al actualizar tarea: {str(e)}"
            ) from e

    def delete(self, db: Session, task_id: int, current_user: Member) -> dict:
        """
        Elimina una tarea (soft delete) con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: puede eliminar cualquier tarea
        - MANAGER: puede eliminar solo las tareas que él creó
        - MEMBER: NO puede eliminar tareas

        Args:
            db: Sesión de base de datos
            task_id: ID de la tarea a eliminar
            current_user: Usuario autenticado

        Returns:
            dict: Mensaje de confirmación

        Raises:
            HTTPException: 404 si la tarea no existe
            HTTPException: 403 si no tiene permisos
        """
        # Obtener la tarea
        task = task_repository.get_by_id(db, task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tarea con ID {task_id} no encontrada"
            )

        current_role = RoleType(current_user.role.name)

        # Validación RBAC
        if current_role == RoleType.MEMBER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Los miembros no pueden eliminar tareas"
            )

        if current_role == RoleType.MANAGER:
            # MANAGER solo puede eliminar las tareas que él creó
            if task.created_by != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Los managers solo pueden eliminar tareas que ellos crearon"
                )

        # ADMIN puede eliminar cualquier tarea (no hay restricción adicional)

        try:
            # Soft delete
            task_repository.soft_delete(db, task, deleted_by=current_user.id)

            return {
                "message": f"Tarea '{task.title}' eliminada exitosamente",
                "deleted_id": task_id
            }
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al eliminar tarea: {str(e)}"
            ) from e

    def get_my_tasks(
        self,
        db: Session,
        current_user: Member,
        skip: int = 0,
        limit: int = 100
    ) -> TaskListResponse:
        """
        Obtiene las tareas del usuario autenticado.

        Útil endpoint para cualquier usuario que quiere ver "mis tareas".
        - Para MEMBER: devuelve tareas asignadas a él o creadas por él
        - Para MANAGER/ADMIN: devuelve todas las tareas (usan get_all en su lugar)

        Args:
            db: Sesión de base de datos
            current_user: Usuario autenticado
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros

        Returns:
            TaskListResponse: Lista de tareas del usuario
        """
        tasks = task_repository.get_user_tasks(
            db, current_user.id, skip=skip, limit=limit)

        # Contar total
        all_tasks = task_repository.get_user_tasks(
            db, current_user.id, skip=0, limit=10000)
        total = len(all_tasks)

        task_responses = [self._task_to_response(task) for task in tasks]

        return TaskListResponse(
            tasks=task_responses,
            total=total,
            page=skip // limit + 1 if limit > 0 else 1,
            page_size=limit
        )

    def _can_view_task(self, task: Task, user: Member) -> bool:
        """
        Método privado que determina si un usuario puede ver una tarea.

        Lógica encapsulada en un método para evitar repetir código.

        Args:
            task: La tarea a verificar
            user: El usuario que quiere ver la tarea

        Returns:
            bool: True si el usuario puede ver la tarea
        """
        user_role = RoleType(user.role.name)

        # ADMIN y MANAGER pueden ver cualquier tarea
        if user_role in [RoleType.ADMIN, RoleType.MANAGER]:
            return True

        # MEMBER solo puede ver tareas asignadas a él o creadas por él
        if user_role == RoleType.MEMBER:
            return task.assigned_to == user.id or task.created_by == user.id

        return False

    def _task_to_response(self, task: Task) -> TaskResponse:
        """
        Método privado que transforma un modelo Task a TaskResponse.

        Resuelve el problema N+1 agregando información de creator y assignee
        desde las relaciones ya cargadas con joinedload.

        Args:
            task: Modelo Task de SQLAlchemy con relaciones cargadas

        Returns:
            TaskResponse: Schema de Pydantic con información completa
        """
        return TaskResponse(
            id=task.id,
            title=task.title,
            description=task.description,
            due_date=task.due_date,
            status=task.status,
            assigned_to=task.assigned_to,
            created_at=task.created_at,
            updated_at=task.updated_at,
            created_by=task.created_by,
            updated_by=task.updated_by,
            deleted_at=task.deleted_at,
            # Estos campos resuelven el problema N+1
            creator_username=task.creator.username if task.creator else None,
            assignee_username=task.assignee.username if task.assignee else None
        )


# Instancia global del service
task_service = TaskService()
