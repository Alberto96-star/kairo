from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.models.base import Base, TimestampMixin, SoftDeleteMixin
from app.core.enums import TaskStatus


class Task(Base, TimestampMixin, SoftDeleteMixin):
    """
    Modelo de tarea del sistema.

    Responsabilidades (siguiendo SRP):
    - Almacenar información de la tarea
    - Mantener el estado actual de la tarea
    - Registrar auditoría de quién creó y modificó la tarea
    - Gestionar la asignación a un Member

    IMPORTANTE SOBRE AUDITORÍA:
    - created_by: quién creó la tarea (obligatorio)
    - updated_by: quién hizo la última modificación (opcional, se actualiza en cada edit)
    - assigned_to: a quién está asignada la tarea (opcional, puede estar sin asignar)

    Estos tres campos son conceptualmente diferentes y sirven propósitos distintos.
    """
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # title indexado porque probablemente harás búsquedas por título
    # No es único porque removimos esa restricción como acordamos
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # due_date es opcional porque no todas las tareas tienen fecha límite
    due_date: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, default=None)

    # status usa el enum que definimos, con default PENDING
    # SQLEnum mapea el Python Enum directamente a un tipo ENUM en PostgreSQL
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus),
        default=TaskStatus.PENDING,
        nullable=False,
        index=True  # Indexado porque filtrarás por estado frecuentemente
    )

    # Auditoría de creación
    # created_by es obligatorio: toda tarea debe tener un creador
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("members.id"), nullable=False)
    creator: Mapped["Member"] = relationship(
        "Member",
        foreign_keys=[created_by],
        back_populates="created_tasks"
    )

    # Asignación de tarea
    # assigned_to es opcional: una tarea puede estar sin asignar
    assigned_to: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("members.id"), nullable=True)
    assignee: Mapped["Member"] = relationship(
        "Member",
        foreign_keys=[assigned_to],
        back_populates="assigned_tasks"
    )

    # Auditoría de modificación
    # updated_by registra quién hizo el último cambio
    # Lo dejamos como Integer simple sin FK para evitar complejidad
    # Si necesitas saber el nombre del usuario, lo resuelves en el service layer
    updated_by: Mapped[int | None] = mapped_column(Integer, nullable=True)

    def __repr__(self):
        return f"<Task(id={self.id}, title='{self.title[:30]}...', status='{self.status.value}')>"
