from sqlalchemy import Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.models.base import Base, TimestampMixin, SoftDeleteMixin


class Member(Base, TimestampMixin, SoftDeleteMixin):
    """
    Modelo de usuario del sistema.

    Responsabilidades (siguiendo SRP):
    - Almacenar información de autenticación del usuario
    - Gestionar información de perfil básica
    - Mantener relación con su rol para RBAC
    - Proporcionar capacidad de soft delete

    IMPORTANTE SOBRE SEGURIDAD:
    - NUNCA almacenes passwords en texto plano
    - hashed_password contiene el hash de Argon2, no el password original
    - El hash es unidireccional: no puedes recuperar el password original
    - Para validar login, hasheas el password ingresado y lo comparas con este hash
    """
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True)

    # username debe ser único y lo indexamos porque lo usaremos frecuentemente para login
    username: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)

    # email es opcional pero lo indexamos por si decides usarlo para búsquedas o login alternativo
    email: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # hashed_password usa String(255) porque los hashes de Argon2 pueden ser largos
    # Un hash típico de Argon2 tiene ~90-100 caracteres, pero dejamos margen
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # is_active permite "desactivar" usuarios sin eliminarlos
    # Un usuario inactivo no puede hacer login pero sus datos persisten
    # Esto es diferente de soft delete: inactivo = suspensión temporal, deleted = eliminado
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False)

    # Relación con Role
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roles.id"), nullable=False)

    role: Mapped["Role"] = relationship("Role", back_populates="members")

    # Relaciones con Task

    # Un Member puede tener múltiples relaciones con Task:
    # 1. Tareas que él creó (created_tasks)
    # 2. Tareas que le están asignadas (assigned_tasks)
    #
    # SQLAlchemy necesita que especifiquemos foreign_keys explícitamente
    # porque hay múltiples FKs desde Task hacia Member

    # cascade="all, delete-orphan" haría que eliminar un Member elimine sus tareas
    # NO queremos esto porque usamos soft delete
    # Las tareas deben persistir incluso si el creador se elimina
    created_tasks: Mapped[list["Task"]] = relationship(
        "Task",
        foreign_keys="Task.created_by",
        back_populates="creator"
    )
    assigned_tasks: Mapped[list["Task"]] = relationship(
        "Task",
        foreign_keys="Task.assigned_to",
        back_populates="assignee"
    )

    def __repr__(self):
        return f"<Member(id={self.id}, username='{self.username}', role='{self.role.name if self.role else None}')>"
