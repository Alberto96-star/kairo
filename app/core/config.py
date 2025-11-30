from pydantic_settings import BaseSettings
from pydantic import Field, PostgresDsn
from typing import Optional


class Settings(BaseSettings):
    """
    Configuración centralizada de la aplicación.

    Esta clase maneja toda la configuración usando Pydantic, lo que nos da:
    1. Validación automática de tipos
    2. Carga desde variables de entorno
    3. Valores por defecto sensatos para desarrollo
    4. Documentación clara de cada parámetro

    Para producción, define estas variables de entorno en tu servidor.
    Para desarrollo, puedes crear un archivo .env en la raíz del proyecto.
    """

    # Configuración general
    PROJECT_NAME: str = "Kairo API"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    # Configuración de base de datos
    # Usamos PostgresDsn para validar que la URL sea válida
    DATABASE_URL: PostgresDsn = Field(
        ...,
        description="URL de conexión a PostgreSQL"
    )

    # Configuración de seguridad JWT
    # El SECRET_KEY debe ser una cadena aleatoria larga y segura
    # En producción, NUNCA dejes el valor por defecto
    SECRET_KEY: str = Field(
        ...,
        description="Clave secreta para firmar tokens JWT"
    )
    ALGORITHM: str = Field(..., description="Algoritmo")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        ...,
        description="Tiempo de expiración del token en minutos"
    )

    # Configuración de seguridad de passwords
    # Argon2 tiene parámetros configurables para ajustar seguridad vs rendimiento
    ARGON2_TIME_COST: int = Field(
        ...,
        description="Número de iteraciones (mayor = más seguro pero más lento)"
    )
    ARGON2_MEMORY_COST: int = Field(
        ...,
        description="Memoria usada en KiB (mayor = más seguro pero más recursos)"
    )
    ARGON2_PARALLELISM: int = Field(
        ...,
        description="Número de hilos paralelos"
    )

    # Configuración de CORS (Cross-Origin Resource Sharing)
    # Define qué dominios pueden hacer peticiones a tu API
    # # Vacío por defecto - debe configurarse explícitamente
    BACKEND_CORS_ORIGINS: list[str] = Field(
        default=[],
        description="Lista de orígenes permitidos para CORS"
    )

    ENVIRONMENT: str = Field(
        ...,
        description="Entorno de ejecución: development, staging, production"
    )

    class Config:
        # Permite cargar configuración desde un archivo .env
        env_file = ".env"
        # Hace que los campos sean case-sensitive
        case_sensitive = True


# Instancia única de configuración que se importará en toda la app
settings = Settings()
