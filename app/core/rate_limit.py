"""
Rate limiting para proteger contra ataques de fuerza bruta.

Implementa límites de requests por IP para prevenir:
- Ataques de fuerza bruta a login
- Scraping masivo de datos
- Denegación de servicio (DoS)
"""

from slowapi import Limiter
from slowapi.util import get_remote_address


def get_remote_address_custom(request):
    """
    Obtiene la IP real del cliente.

    En producción detrás de un proxy/load balancer, la IP viene
    en headers como X-Forwarded-For o X-Real-IP.

    Esta función verifica esos headers primero, fallback a IP directa.
    """
    # Verificar headers de proxy
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # X-Forwarded-For puede tener múltiples IPs: "client, proxy1, proxy2"
        # La primera es la IP real del cliente
        return forwarded.split(",")[0].strip()

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip

    # Fallback a la IP de la conexión directa
    return get_remote_address(request)


# Crear el limiter global
limiter = Limiter(
    key_func=get_remote_address_custom,
    # Límite por defecto para todos los endpoints
    default_limits=["200 per hour"],
    storage_uri="memory://",  # Usa memoria (para producción usar Redis)
)
