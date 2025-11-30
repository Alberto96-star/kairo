"""
Middleware para agregar headers de seguridad HTTP.

Estos headers protegen contra varios tipos de ataques:
- XSS (Cross-Site Scripting)
- Clickjacking
- MIME type sniffing
- Protocol downgrade attacks
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware que agrega headers de seguridad a todas las responses.

    Headers implementados:
    - X-Content-Type-Options: Previene MIME sniffing
    - X-Frame-Options: Previene clickjacking
    - X-XSS-Protection: Protección XSS en navegadores antiguos
    - Strict-Transport-Security: Fuerza HTTPS
    - Content-Security-Policy: Control granular de recursos
    """

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)

        # X-Content-Type-Options: nosniff
        # Previene que el navegador "adivine" el content-type
        # Ejemplo: un archivo .txt con HTML no se renderizará como HTML
        response.headers["X-Content-Type-Options"] = "nosniff"

        # X-Frame-Options: DENY
        # Previene que tu sitio se cargue en un iframe
        # Esto previene clickjacking (sitio malicioso carga tu app en iframe invisible)
        response.headers["X-Frame-Options"] = "DENY"

        # X-XSS-Protection: 1; mode=block
        # Habilita el filtro XSS del navegador (para navegadores antiguos)
        # Navegadores modernos usan CSP en su lugar
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Strict-Transport-Security (HSTS)
        # Solo si estás en HTTPS - fuerza HTTPS por 1 año
        # Solo habilitar en producción con HTTPS configurado
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        # Referrer-Policy
        # Controla cuánta información del Referer se envía
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Permissions-Policy (antes Feature-Policy)
        # Desabilita APIs del navegador que no necesitas
        response.headers["Permissions-Policy"] = (
            "geolocation=(), "
            "microphone=(), "
            "camera=(), "
            "payment=(), "
            "usb=(), "
            "magnetometer=(), "
            "gyroscope=(), "
            "accelerometer=()"
        )

        # Content-Security-Policy
        # Define qué recursos puede cargar tu app
        # Para una API pura (sin frontend servido), esto es simple
        # no se implementa ya que no deja usar la documentación por defecto de fastapi
        # response.headers["Content-Security-Policy"] = (
        #     # "default-src 'none'; "  # Por defecto, bloquea todo
        #     # No permite iframes (redundante con X-Frame-Options)
        #     "frame-ancestors 'none'"
        # )

        # CSP condicional según la ruta
        # Define qué recursos puede cargar tu app
        if request.url.path in ["/docs", "/redoc", "/openapi.json"]:
            # CSP permisivo para documentación (Swagger necesita CDNs externos)
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "  # <-- CDN de Swagger
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "   # <-- CDN de Swagger
                "img-src 'self' data: https:; "  # <-- Permite imágenes de cualquier HTTPS
                "font-src 'self' data: https://cdn.jsdelivr.net; "  # <-- Fuentes del CDN
                "connect-src 'self'; "  # <-- Permite fetch a /openapi.json
                "frame-ancestors 'none'"
            )
        else:
            # CSP estricto para API
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; "
                "frame-ancestors 'none'"
            )

        return response
