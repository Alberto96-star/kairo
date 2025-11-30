from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator
from app.core.enums import TaskStatus
from app.core.validators import sanitize_html_content
from app.core.limits import ResourceLimits


class TaskBase(BaseModel):
    """
    Schema base con campos comunes de Task.
    """
    title: str = Field(
        ..., min_length=1, max_length=ResourceLimits.MAX_TASK_TITLE_LENGTH.value, description="Título de la tarea")
    description: str | None = Field(
        None, max_length=ResourceLimits.MAX_TASK_DESCRIPTION_LENGTH.value, description="Descripción opcional de la tarea")
    due_date: datetime | None = Field(
        None, description="Fecha límite opcional")
    assigned_to: int | None = Field(
        None, description="ID del miembro asignado (opcional)")

    # Validator que se aplica a title y description (mas detalle en core -> validators y encontraras las funciones con sus explicaciones)
    @field_validator('title', 'description')
    @classmethod
    def sanitize_text_fields(cls, v: str | None) -> str | None:
        """Sanitiza campos de texto para prevenir XSS."""
        return sanitize_html_content(v)


class TaskCreate(TaskBase):
    """
    Schema para crear una nueva Task.

    El created_by no se incluye aquí porque se obtiene automáticamente
    del usuario autenticado que hace la request. El service layer lo agregará.

    El status tampoco se incluye porque siempre se crea con PENDING por defecto.
    Si necesitas crear tareas en otros estados, agrégalo como campo opcional.
    """
    pass


class TaskUpdate(BaseModel):
    """
    Schema para actualizar una Task existente.

    Todos los campos son opcionales porque el cliente puede querer
    actualizar solo uno o varios campos.

    Incluimos status aquí porque es común cambiar el estado de una tarea
    (de PENDING a COMPLETED, por ejemplo).
    """
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    due_date: datetime | None = None
    status: TaskStatus | None = None
    assigned_to: int | None = None

    # Validator que se aplica a title y description (mas detalle en core -> validators y encontraras las funciones con sus explicaciones)
    @field_validator('title', 'description')
    @classmethod
    def sanitize_text_fields(cls, v: str | None) -> str | None:
        """Sanitiza campos de texto para prevenir XSS."""
        return sanitize_html_content(v)

    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v: datetime | None) -> datetime | None:
        """
        Validación de fecha límite.

        Evitamos que alguien establezca una fecha límite en el pasado.
        Esto es una regla de negocio que puede ser más o menos estricta
        según tus necesidades.
        """
        if v is not None and v < datetime.now():
            raise ValueError("La fecha límite no puede estar en el pasado")
        return v


class TaskResponse(TaskBase):
    """
    Schema para devolver información de Task al cliente.

    Incluye todos los campos de auditoría y relaciones.
    """
    id: int
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    created_by: int
    updated_by: int | None
    deleted_at: datetime | None

    # Campos adicionales con información de relaciones
    # Estos no existen en el modelo pero los agregaremos en el service layer
    creator_username: str | None = Field(
        None, description="Username del creador")
    assignee_username: str | None = Field(
        None, description="Username del asignado")

    model_config = ConfigDict(from_attributes=True)


class TaskListResponse(BaseModel):
    """
    Schema para respuestas paginadas de listas de tareas.

    Cuando devuelves muchas tareas, es buena práctica incluir
    metadatos de paginación junto con los datos.
    """
    tasks: list[TaskResponse] = Field(..., description="Lista de tareas")
    total: int = Field(
        ..., description="Total de tareas que coinciden con los filtros")
    page: int = Field(..., description="Página actual")
    page_size: int = Field(..., description="Tamaño de página")

    model_config = ConfigDict(from_attributes=True)
