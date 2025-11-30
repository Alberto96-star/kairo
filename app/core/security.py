from datetime import datetime, timedelta, timezone
from typing import Any
from jose import JWTError, jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from app.core.config import settings

# Instancia global de PasswordHasher configurada con los parámetros de settings
# PasswordHasher es thread-safe, así que podemos reutilizar la misma instancia
password_hasher = PasswordHasher(
    time_cost=settings.ARGON2_TIME_COST,
    memory_cost=settings.ARGON2_MEMORY_COST,
    parallelism=settings.ARGON2_PARALLELISM
)


def hash_password(password: str) -> str:
    """
    Hashea una contraseña usando Argon2.

    Argon2 es el algoritmo ganador de la Password Hashing Competition
    y es actualmente el estándar recomendado para hashing de passwords.

    Características importantes de Argon2:
    - Genera un salt único automáticamente para cada password
    - El hash resultante incluye el salt y los parámetros usados
    - Es computacionalmente costoso, lo que ralentiza ataques de fuerza bruta
    - Usa memoria significativa, lo que previene ataques con hardware especializado

    Args:
        password: Contraseña en texto plano

    Returns:
        str: Hash de Argon2 (incluye salt y parámetros, ~90-100 caracteres)

    Ejemplo de hash:
        $argon2id$v=19$m=65536,t=2,p=4$SaltBase64$HashBase64
    """
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifica si una contraseña coincide con su hash.

    Esta función es la que usas en el login. Tomas el password que
    el usuario envió, lo comparas con el hash almacenado en la base
    de datos, y si coinciden, el login es válido.

    IMPORTANTE: Esta operación es intencionalmente lenta (toma varios ms)
    para prevenir ataques de fuerza bruta. No intentes "optimizarla".

    Args:
        plain_password: Password en texto plano (del login)
        hashed_password: Hash almacenado en la base de datos

    Returns:
        bool: True si el password es correcto, False si no

    Raises:
        No lanza excepciones, devuelve False en caso de error
    """
    try:
        # verify() lanza VerifyMismatchError si no coinciden
        password_hasher.verify(hashed_password, plain_password)

        # Si llegamos aquí, el password es correcto
        # Verificamos si el hash necesita rehashing (parámetros obsoletos)
        if password_hasher.check_needs_rehash(hashed_password):
            # En una implementación completa, aquí deberías actualizar
            # el hash en la base de datos con los nuevos parámetros
            # Por ahora solo lo dejamos como está
            pass

        return True
    except VerifyMismatchError:
        # Password incorrecto
        return False
    except Exception:
        # Cualquier otro error (hash corrupto, etc.)
        # Por seguridad, devolvemos False en lugar de lanzar excepción
        return False


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    """
    Crea un token JWT para autenticación.

    JWT (JSON Web Token) es un estándar para transmitir información
    de forma segura entre partes. El token contiene claims (datos)
    que están firmados criptográficamente, así que podemos verificar
    que no han sido modificados.

    Estructura de un JWT: header.payload.signature
    - Header: metadata sobre el token (algoritmo usado)
    - Payload: los datos (claims) que queremos transmitir
    - Signature: firma criptográfica que valida la integridad

    IMPORTANTE: JWT NO ENCRIPTA los datos, solo los FIRMA.
    Cualquiera puede decodificar y leer el contenido del token.
    Por eso NUNCA incluyas información sensible como passwords.

    Args:
        data: Diccionario con los claims a incluir en el token
              Típicamente incluye: {"sub": user_id, "role": user_role}
        expires_delta: Tiempo de expiración personalizado (opcional)

    Returns:
        str: Token JWT firmado

    Ejemplo de uso:
        token = create_access_token(
            data={"sub": str(user.id), "username": user.username}
        )
    """
    to_encode = data.copy()

    # Calculamos la fecha de expiración
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    # Agregamos el claim "exp" (expiration) que JWT verifica automáticamente
    to_encode.update({"exp": expire})

    # Creamos y firmamos el token
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def decode_access_token(token: str) -> dict[str, Any] | None:
    """
    Decodifica y verifica un token JWT.

    Esta función verifica:
    1. Que la firma sea válida (no ha sido modificado)
    2. Que el token no haya expirado
    3. Que tenga el formato correcto

    Si cualquiera de estas verificaciones falla, devuelve None.

    Args:
        token: Token JWT a decodificar

    Returns:
        dict | None: Payload del token si es válido, None si no

    Ejemplo de uso:
        payload = decode_access_token(token)
        if payload:
            user_id = payload.get("sub")
            # Continuar con la autenticación
        else:
            # Token inválido, denegar acceso
    """
    try:
        # jwt.decode verifica la firma y la expiración automáticamente
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        # Token inválido, expirado, o firma incorrecta
        return None
    except Exception:
        # Cualquier otro error
        return None
