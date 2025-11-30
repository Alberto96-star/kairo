from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class RoleBase(BaseModel):
    """
    Schema base para Role con campos comunes.

    Siguiendo el principio DRY, extraemos campos compartidos
    a una clase base que otros schemas heredarán.
    """
    name: str = Field(
        ..., min_length=1, max_length=50, description="Nombre del rol")
    description: str | None = Field(
        None, max_length=500, description="Descripción opcional del rol")


class RoleCreate(RoleBase):
    """
    Schema para crear un nuevo Role.

    Hereda de RoleBase porque necesita exactamente los mismos campos.
    En un diseño más complejo, podrías agregar campos adicionales
    específicos para la creación que no están en Base.
    """
    pass


class RoleResponse(RoleBase):
    """
    Schema para devolver información de Role al cliente.

    Incluye campos que no se envían en la creación pero que existen
    en el modelo (id, timestamps).

    ConfigDict con from_attributes=True permite crear este schema
    directamente desde un modelo de SQLAlchemy:

        role_db = session.query(Role).first()
        role_response = RoleResponse.from_orm(role_db)

    Esto es fundamental para convertir modelos SQLAlchemy a JSON.
    """
    id: int = Field(..., description="ID único del rol")
    created_at: datetime = Field(..., description="Fecha de creación")
    updated_at: datetime = Field(
        ..., description="Fecha de última actualización")

    model_config = ConfigDict(from_attributes=True)
