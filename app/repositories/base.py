from typing import Generic, TypeVar, Type, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.base import Base

# TypeVar representa "cualquier modelo que herede de Base"
ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Repositorio base genérico con operaciones CRUD comunes.

    Este repositorio implementa el patrón Repository y el principio DRY.
    En lugar de repetir código CRUD en cada repositorio específico,
    heredan de esta clase y obtienen las operaciones básicas gratis.

    Generic[ModelType] permite que este repositorio trabaje con cualquier
    modelo de SQLAlchemy de forma type-safe. El IDE sabrá qué tipo de
    objetos devuelve cada método.

    Responsabilidad única (SRP): acceso a datos, nada más.
    """

    def __init__(self, model: Type[ModelType]):
        """
        Inicializa el repositorio con el modelo específico.

        Args:
            model: La clase del modelo SQLAlchemy (ej: Member, Task, Role)
        """
        self.model = model

    def get_by_id(self, db: Session, id: int, include_deleted: bool = False) -> ModelType | None:
        """
        Obtiene un registro por su ID.

        Por defecto excluye registros con soft delete.
        Si necesitas incluir eliminados, usa include_deleted=True.

        Args:
            db: Sesión de base de datos
            id: ID del registro
            include_deleted: Si True, incluye registros eliminados

        Returns:
            ModelType | None: El registro encontrado o None
        """
        query = db.query(self.model).filter(self.model.id == id)

        # Si el modelo tiene soft delete, filtramos por deleted_at
        if hasattr(self.model, 'deleted_at') and not include_deleted:
            query = query.filter(self.model.deleted_at.is_(None))

        return query.first()

    def get_all(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False
    ) -> list[ModelType]:
        """
        Obtiene múltiples registros con paginación.

        Args:
            db: Sesión de base de datos
            skip: Número de registros a saltar (para paginación)
            limit: Número máximo de registros a devolver
            include_deleted: Si True, incluye registros eliminados

        Returns:
            list[ModelType]: Lista de registros
        """
        query = db.query(self.model)

        if hasattr(self.model, 'deleted_at') and not include_deleted:
            query = query.filter(self.model.deleted_at.is_(None))

        return query.offset(skip).limit(limit).all()

    def create(self, db: Session, obj_in: dict[str, Any]) -> ModelType:
        """
        Crea un nuevo registro.

        Args:
            db: Sesión de base de datos
            obj_in: Diccionario con los datos del nuevo registro

        Returns:
            ModelType: El registro creado

        Ejemplo:
            member_data = {"username": "john", "full_name": "John Doe"}
            new_member = repo.create(db, member_data)
        """
        db_obj = self.model(**obj_in)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self,
        db: Session,
        db_obj: ModelType,
        obj_in: dict[str, Any]
    ) -> ModelType:
        """
        Actualiza un registro existente.

        Args:
            db: Sesión de base de datos
            db_obj: El objeto a actualizar (ya cargado de la BD)
            obj_in: Diccionario con los campos a actualizar

        Returns:
            ModelType: El registro actualizado

        Nota: Solo actualiza los campos presentes en obj_in,
        los demás quedan sin cambios.
        """
        for field, value in obj_in.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def soft_delete(self, db: Session, db_obj: ModelType, deleted_by: int) -> ModelType:
        """
        Realiza soft delete de un registro.

        Solo funciona con modelos que tienen SoftDeleteMixin.

        Args:
            db: Sesión de base de datos
            db_obj: El objeto a eliminar
            deleted_by: ID del usuario que realiza la eliminación

        Returns:
            ModelType: El registro marcado como eliminado

        Raises:
            AttributeError: Si el modelo no tiene campos de soft delete
        """
        if not hasattr(db_obj, 'deleted_at'):
            raise AttributeError(
                f"{self.model.__name__} no soporta soft delete")

        db_obj.deleted_at = datetime.now(timezone.utc)
        db_obj.deleted_by = deleted_by

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def hard_delete(self, db: Session, db_obj: ModelType) -> None:
        """
        Elimina físicamente un registro de la base de datos.

        CUIDADO: Esta operación es irreversible.
        Solo úsala cuando realmente necesites eliminar datos permanentemente.

        Args:
            db: Sesión de base de datos
            db_obj: El objeto a eliminar
        """
        db.delete(db_obj)
        db.commit()
