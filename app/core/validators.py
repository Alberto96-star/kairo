"""
Validadores reutilizables para Pydantic schemas.

Estos validadores implementan sanitización y validaciones comunes
que se usan en múltiples schemas.
"""
import html
import re


def sanitize_html_content(value: str | None) -> str | None:
    """
    Escapa caracteres HTML para prevenir XSS.

    Convierte caracteres especiales HTML a sus entidades correspondientes:
    - < se convierte en &lt;
    - > se convierte en &gt;
    - & se convierte en &amp;
    - " se convierte en &quot;
    - ' se convierte en &#x27;

    Esto es defensa en profundidad. El frontend DEBE escapar también,
    pero esto agrega una capa extra de protección por si el frontend
    está mal configurado.

    Args:
        value: String a sanitizar

    Returns:
        String con HTML escapado, o None si el input era None

    Ejemplo:
        Input:  "<script>alert('xss')</script>"
        Output: "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;"
    """
    if value is None:
        return None

    if not isinstance(value, str):
        return value

    # Escapar HTML
    sanitized = html.escape(value)

    return sanitized


def sanitize_sql_content(value: str | None) -> str | None:
    """
    Sanitización adicional para prevenir SQL injection.

    NOTA: Esto es defensa en profundidad. SQLAlchemy ya previene
    SQL injection mediante parametrización. Esta función es una
    capa adicional de seguridad.

    Elimina caracteres que podrían usarse en ataques SQL:
    - Comillas simples múltiples
    - Comentarios SQL (-- y /* */)
    - Comandos peligrosos

    Args:
        value: String a sanitizar

    Returns:
        String sanitizado, o None si el input era None
    """
    if value is None:
        return None

    if not isinstance(value, str):
        return value

    # Eliminar comentarios SQL
    sanitized = re.sub(r'--.*$', '', value, flags=re.MULTILINE)
    sanitized = re.sub(r'/\*.*?\*/', '', sanitized, flags=re.DOTALL)

    # Reemplazar múltiples comillas simples
    sanitized = re.sub(r"'{2,}", "'", sanitized)

    return sanitized.strip()


def validate_no_sql_keywords(value: str | None) -> str | None:
    """
    Valida que el input no contenga keywords SQL peligrosos.

    NOTA: Esto es defensa en profundidad adicional.
    Lanza un error si detecta patrones SQL sospechosos.

    Args:
        value: String a validar

    Returns:
        String original si es válido

    Raises:
        ValueError: Si se detectan keywords SQL peligrosos
    """
    if value is None:
        return None

    if not isinstance(value, str):
        return value

    # Keywords SQL peligrosos (case-insensitive)
    dangerous_patterns = [
        r'\bDROP\s+TABLE\b',
        r'\bDROP\s+DATABASE\b',
        r'\bDELETE\s+FROM\b',
        r'\bTRUNCATE\b',
        r'\bEXEC\b',
        r'\bEXECUTE\b',
        r'\bUNION\s+SELECT\b',
        r'\bINSERT\s+INTO\b',
        r'\bUPDATE\s+\w+\s+SET\b',
    ]

    for pattern in dangerous_patterns:
        if re.search(pattern, value, re.IGNORECASE):
            raise ValueError(
                "Input contiene patrones SQL no permitidos. "
                "Si esto es legítimo, contacta al administrador."
            )

    return value
