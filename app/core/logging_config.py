"""
Configuración de logging para la aplicación.

Implementa logging estructurado con diferentes niveles según el entorno.
En producción, los logs deben ir a un sistema centralizado como ELK, 
Datadog, o CloudWatch.
"""

import logging
import sys
from datetime import datetime, timezone
import json


class StructuredFormatter(logging.Formatter):
    """
    Formatter que genera logs en formato JSON estructurado.

    JSON estructurado facilita el parsing y análisis automatizado de logs.
    Herramientas como Elasticsearch pueden indexar estos logs eficientemente.
    """

    def format(self, record: logging.LogRecord) -> str:
        """
        Formatea el log record como JSON.

        Args:
            record: El log record a formatear

        Returns:
            String JSON con toda la información del log
        """
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Agregar información extra si existe
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id

        if hasattr(record, "ip_address"):
            log_data["ip_address"] = record.ip_address

        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        # Si hay excepción, incluir el traceback
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)


def setup_logging(environment: str = "development") -> None:
    """
    Configura el sistema de logging según el entorno.

    Args:
        environment: development, staging, o production
    """
    # Nivel de logging según entorno
    if environment == "production":
        level = logging.INFO
        formatter = StructuredFormatter()
    else:
        level = logging.DEBUG
        # En desarrollo, formato legible para humanos
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

    # Configurar handler para stdout
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # Configurar root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(handler)

    # Reducir verbosidad de librerías externas
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)


# Crear loggers específicos para diferentes módulos
security_logger = logging.getLogger("kairo.security")
api_logger = logging.getLogger("kairo.api")
db_logger = logging.getLogger("kairo.database")
