from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import mapped_column, relationship, Mapped
from app.models.base import Base, TimestampMixin


class Role(Base, TimestampMixin):
    """
    Modelo de Rol para RBAC Nivel 1.

    En RBAC Nivel 1, los roles son predefinidos (Admin, Manager, Member)
    y sus permisos están codificados en la lógica de negocio, no en esta tabla.

    Esta tabla simplemente almacena los roles disponibles para que Members
    puedan referenciarlos mediante foreign key.

    No heredamos de SoftDeleteMixin porque los roles son fundamentales
    para el sistema. Eliminar un rol rompería integridad referencial con Members.
    Si necesitas "desactivar" un rol, mejor crea un campo is_active.
    """

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relación inversa con Members
    # back_populates crea una relación bidireccional
    # Desde Role puedes hacer: role.members para obtener todos los usuarios con ese rol
    # Desde Member puedes hacer: member.role para obtener el rol del usuario
    members: Mapped[list["Member"]] = relationship(
        "Member", back_populates="role")

    def __repr__(self):
        """
        Representación en string del objeto para debugging.
        Útil cuando imprimes un objeto Role en logs o en la consola.
        """
        return f"<Role(id={self.id}, name='{self.name}')>"
