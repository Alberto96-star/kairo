from datetime import datetime
from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator
from app.core.validators import sanitize_html_content


class MemberBase(BaseModel):
    """
    Schema base con campos comunes de Member.

    Excluimos username del base porque algunos schemas lo necesitan
    y otros no (por ejemplo, al actualizar no permitimos cambiar username).
    """
    full_name: str = Field(
        ..., min_length=1, max_length=100, description="Nombre completo del usuario")
    email: EmailStr | None = Field(
        None, description="Email opcional (debe ser válido si se proporciona)")
    phone: str | None = Field(
        None, max_length=20, description="Teléfono opcional")

    # Validator que se aplica a full_name y phone (mas detalle en core -> validators y encontraras las funciones con sus explicaciones)
    @field_validator('full_name', 'phone')
    @classmethod
    def sanitize_text_fields(cls, v: str | None) -> str | None:
        """Sanitiza campos de texto."""
        return sanitize_html_content(v)


class MemberCreate(MemberBase):
    """
    Schema para registro de nuevo usuario.

    Incluye username y password (en texto plano).
    NUNCA almacenes este password directamente en la base de datos.
    El service layer debe hashearlo con Argon2 antes de guardar.
    """
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        # Solo alfanuméricos, guiones y guiones bajos
        pattern="^[a-zA-Z0-9_-]+$",
        description="Nombre de usuario único"
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Contraseña (mínimo 8 caracteres)"
    )
    role_id: int = Field(..., description="ID del rol a asignar")

    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validación adicional de fortaleza de contraseña.

        Puedes hacer esta validación tan estricta como quieras.
        Por ahora solo verificamos que tenga al menos una letra y un número.
        """
        if not any(char.isdigit() for char in v):
            raise ValueError("La contraseña debe contener al menos un número")
        if not any(char.isalpha() for char in v):
            raise ValueError("La contraseña debe contener al menos una letra")
        return v


class MemberUpdate(BaseModel):
    """
    Schema para actualizar un Member existente.

    TODOS los campos son opcionales porque el cliente
    puede querer actualizar solo uno o varios campos, no necesariamente todos.

    IMPORTANTE: No incluimos username porque no permitimos cambiarlo
    por razones de auditoría. Si alguien cambia su username, se pierde
    trazabilidad en los logs y registros de quién hizo qué.

    También excluimos password de aquí. El cambio de password debe ser
    una operación separada con su propio endpoint que requiera la
    contraseña actual para mayor seguridad.
    """
    full_name: str | None = Field(None, min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=20)
    is_active: bool | None = None
    role_id: int | None = None


class MemberResponse(MemberBase):
    """
    Schema para devolver información de Member al cliente.

    CRÍTICO: NO incluye hashed_password ni ninguna información sensible.
    Incluir el hash sería un riesgo de seguridad porque aunque no es
    el password original, alguien podría intentar crackearlo offline.
    """
    id: int
    username: str
    is_active: bool
    role_id: int
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    # Incluimos información del rol para que el frontend no tenga que
    # hacer una segunda request para obtener el nombre del rol
    role_name: str | None = Field(
        None, description="Nombre del rol del usuario")

    model_config = ConfigDict(from_attributes=True)


class MemberLogin(BaseModel):
    """
    Schema para login de usuario.

    Solo necesitamos username y password.
    La respuesta será un token JWT, no un MemberResponse.
    """
    username: str = Field(..., description="Nombre de usuario")
    password: str = Field(..., description="Contraseña")


class TokenResponse(BaseModel):
    """
    Schema para la respuesta de autenticación.

    Después de un login exitoso, devolvemos un token JWT
    que el cliente debe incluir en las siguientes requests.
    """
    access_token: str = Field(..., description="Token JWT para autenticación")
    token_type: str = Field(
        default="bearer", description="Tipo de token (siempre 'bearer')")
    user: MemberResponse = Field(
        ..., description="Información del usuario autenticado")


class PasswordChange(BaseModel):
    """
    Schema para cambio de contraseña.

    Requiere la contraseña actual como medida de seguridad.
    Incluso si alguien roba una sesión activa (token JWT),
    no puede cambiar la contraseña sin conocer la actual.
    """
    current_password: str = Field(
        ...,
        min_length=1,
        description="Contraseña actual del usuario"
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Nueva contraseña (mínimo 8 caracteres)"
    )
    confirm_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Confirmación de la nueva contraseña"
    )

    @field_validator('new_password')
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validación de fortaleza de contraseña.

        Mismas reglas que en el registro.
        """
        if not any(char.isdigit() for char in v):
            raise ValueError("La contraseña debe contener al menos un número")
        if not any(char.isalpha() for char in v):
            raise ValueError("La contraseña debe contener al menos una letra")
        return v

    @field_validator('confirm_password')
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """
        Verifica que la nueva contraseña y su confirmación coincidan.
        """
        if 'new_password' in info.data and v != info.data['new_password']:
            raise ValueError("Las contraseñas no coinciden")
        return v
