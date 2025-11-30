from datetime import datetime, timezone
from sqlalchemy import DateTime, Integer, ForeignKey
from sqlalchemy.orm import mapped_column, Mapped
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class TimestampMixin:
    """
    Mixin que agrega campos de auditoría temporal a los modelos.

    Responsabilidad única: gestionar timestamps de creación y actualización.

    created_at: se establece automáticamente al crear el registro
    updated_at: se establece al crear y se actualiza automáticamente en cada modificación

    Usamos datetime.utcnow en lugar de datetime.now para evitar problemas con zonas horarias.
    SIEMPRE almacena en UTC y convierte a zona horaria local en el frontend.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc), nullable=False)


class SoftDeleteMixin:
    """
    Mixin que implementa soft delete (borrado lógico).

    Responsabilidad única: gestionar el borrado lógico de registros.

    En lugar de eliminar registros físicamente (DELETE FROM table),
    marcamos la fecha de eliminación. Esto permite:
    1. Recuperar registros eliminados accidentalmente
    2. Mantener auditoría completa
    3. Preservar integridad referencial

    deleted_at: NULL = registro activo, NOT NULL = registro eliminado
    deleted_by: ID del usuario que realizó la eliminación

    IMPORTANTE: Como decidimos, deleted_by es FK con ON DELETE SET NULL,
    así que si eliminas un Member, los deleted_by que apuntaban a él se vuelven NULL.
    Pierdes parte de auditoría pero mantienes simplicidad.
    """
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, default=None)
    deleted_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("members.id", ondelete="SET NULL"),
        nullable=True,
        default=None
    )

    @property
    def is_deleted(self) -> bool:
        """
        Property que verifica si el registro está eliminado.

        Usar un property es mejor que verificar deleted_at directamente
        porque encapsula la lógica y hace el código más legible:

        Menos legible: if task.deleted_at is not None:
        Más legible: if task.is_deleted:
        """
        return self.deleted_at is not None
