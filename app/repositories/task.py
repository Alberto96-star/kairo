from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_
from app.models.task import Task
from app.core.enums import TaskStatus
from app.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    """
    Repositorio para operaciones de Task.

    Incluye métodos para filtrar por estado, asignado, creador, etc.
    """

    def __init__(self):
        super().__init__(Task)

    def get_by_id_with_relations(
        self,
        db: Session,
        id: int,
        include_deleted: bool = False
    ) -> Task | None:
        """
        Obtiene una tarea por ID con todas sus relaciones cargadas.

        Usa joinedload para cargar creator y assignee en una sola query.
        Esto evita el problema N+1 cuando necesitas mostrar información
        del creador o asignado de la tarea.

        Args:
            db: Sesión de base de datos
            id: ID de la tarea
            include_deleted: Si True, incluye tareas eliminadas

        Returns:
            Task | None: La tarea con relaciones cargadas, o None

        Ejemplo:
            task = task_repo.get_by_id_with_relations(db, 1)
            print(task.creator.username)  # Ya cargado, no hace query extra
            print(task.assignee.username if task.assignee else "Sin asignar")
        """
        query = db.query(Task).options(
            joinedload(Task.creator),
            joinedload(Task.assignee)
        ).filter(Task.id == id)

        if not include_deleted:
            query = query.filter(Task.deleted_at.is_(None))

        return query.first()

    def get_by_status(
        self,
        db: Session,
        status: TaskStatus,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False
    ) -> list[Task]:
        """
        Obtiene tareas filtradas por estado.

        Args:
            db: Sesión de base de datos
            status: Estado a filtrar (PENDING, COMPLETED, CANCELLED)
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros
            include_deleted: Si True, incluye tareas eliminadas

        Returns:
            list[Task]: Lista de tareas con ese estado

        Ejemplo:
            pending_tasks = task_repo.get_by_status(db, TaskStatus.PENDING)
        """
        query = db.query(Task).options(
            joinedload(Task.creator),
            joinedload(Task.assignee)
        ).filter(Task.status == status)

        if not include_deleted:
            query = query.filter(Task.deleted_at.is_(None))

        return query.offset(skip).limit(limit).all()

    def get_by_assigned_to(
        self,
        db: Session,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False
    ) -> list[Task]:
        """
        Obtiene tareas asignadas a un usuario específico.

        Usado principalmente para que un Member vea sus tareas asignadas.

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario asignado
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros
            include_deleted: Si True, incluye tareas eliminadas

        Returns:
            list[Task]: Lista de tareas asignadas al usuario
        """
        query = db.query(Task).options(
            joinedload(Task.creator),
            joinedload(Task.assignee)
        ).filter(Task.assigned_to == user_id)

        if not include_deleted:
            query = query.filter(Task.deleted_at.is_(None))

        return query.offset(skip).limit(limit).all()

    def get_by_created_by(
        self,
        db: Session,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False
    ) -> list[Task]:
        """
        Obtiene tareas creadas por un usuario específico.

        Útil para que un Manager vea todas las tareas que ha creado.

        Args:
            db: Sesión de base de datos
            user_id: ID del creador
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros
            include_deleted: Si True, incluye tareas eliminadas

        Returns:
            list[Task]: Lista de tareas creadas por el usuario
        """
        query = db.query(Task).options(
            joinedload(Task.creator),
            joinedload(Task.assignee)
        ).filter(Task.created_by == user_id)

        if not include_deleted:
            query = query.filter(Task.deleted_at.is_(None))

        return query.offset(skip).limit(limit).all()

    def get_user_tasks(
        self,
        db: Session,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False
    ) -> list[Task]:
        """
        Obtiene tareas relacionadas con un usuario (creadas por él O asignadas a él).

        Este método es especialmente útil para Members que necesitan ver
        tanto las tareas que crearon como las que les asignaron.

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros
            include_deleted: Si True, incluye tareas eliminadas

        Returns:
            list[Task]: Lista de tareas relacionadas con el usuario

        Ejemplo:
            # Un Member ve todas sus tareas
            my_tasks = task_repo.get_user_tasks(db, current_user.id)
        """
        query = db.query(Task).options(
            joinedload(Task.creator),
            joinedload(Task.assignee)
        ).filter(
            or_(
                Task.created_by == user_id,
                Task.assigned_to == user_id
            )
        )

        if not include_deleted:
            query = query.filter(Task.deleted_at.is_(None))

        return query.offset(skip).limit(limit).all()

    def search_by_title(
        self,
        db: Session,
        search_term: str,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False
    ) -> list[Task]:
        """
        Busca tareas por título usando LIKE.

        Útil para funcionalidad de búsqueda en el frontend.

        Args:
            db: Sesión de base de datos
            search_term: Término a buscar en el título
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros
            include_deleted: Si True, incluye tareas eliminadas

        Returns:
            list[Task]: Lista de tareas que coinciden con la búsqueda

        Ejemplo:
            tasks = task_repo.search_by_title(db, "login")
            # Devuelve tareas con "login" en el título
        """
        query = db.query(Task).options(
            joinedload(Task.creator),
            joinedload(Task.assignee)
        ).filter(Task.title.ilike(f"%{search_term}%"))

        if not include_deleted:
            query = query.filter(Task.deleted_at.is_(None))

        return query.offset(skip).limit(limit).all()

    def count_by_status(self, db: Session, status: TaskStatus) -> int:
        """
        Cuenta tareas por estado.

        Útil para dashboards y estadísticas.

        Args:
            db: Sesión de base de datos
            status: Estado a contar

        Returns:
            int: Número de tareas con ese estado

        Ejemplo:
            pending_count = task_repo.count_by_status(db, TaskStatus.PENDING)
        """
        return db.query(Task).filter(
            Task.status == status,
            Task.deleted_at.is_(None)
        ).count()

    def get_overdue_tasks(self, db: Session, skip: int = 0, limit: int = 100) -> list[Task]:
        """
        Obtiene tareas vencidas (due_date en el pasado y no completadas).

        Útil para notificaciones y reportes de tareas atrasadas.

        Args:
            db: Sesión de base de datos
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros

        Returns:
            list[Task]: Lista de tareas vencidas
        """
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)

        return db.query(Task).options(
            joinedload(Task.creator),
            joinedload(Task.assignee)
        ).filter(
            Task.due_date < now,
            Task.status != TaskStatus.COMPLETED,
            Task.status != TaskStatus.CANCELLED,
            Task.deleted_at.is_(None)
        ).offset(skip).limit(limit).all()


# Instancia global del repositorio
task_repository = TaskRepository()
