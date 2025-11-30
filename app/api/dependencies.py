from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.security import decode_access_token
from app.core.enums import RoleType
from app.models.member import Member

# OAuth2PasswordBearer define dónde buscar el token
# tokenUrl es la URL donde el cliente obtiene el token (nuestro endpoint de login)
# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

# Con esta opción se simplifica la validación del token, ya que solo pide este campo
security = HTTPBearer()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Annotated[Session, Depends(get_db)]
) -> Member:
    """
    Dependencia que obtiene el usuario actual desde el token JWT.

    Esta dependencia:
    1. Extrae el token del header Authorization
    2. Decodifica y verifica el token
    3. Busca el usuario en la base de datos
    4. Verifica que el usuario esté activo y no eliminado
    5. Devuelve el usuario

    Si cualquier paso falla, lanza HTTPException 401 Unauthorized.

    Uso en endpoints:
        @router.get("/me")
        def get_me(current_user: Annotated[Member, Depends(get_current_user)]):
            return current_user

    Args:
        credentials: Credenciales Bearer extraídas del header
        db: Sesión de base de datos

    Returns:
        Member: Usuario autenticado

    Raises:
        HTTPException: 401 si el token es inválido o el usuario no existe/inactivo
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Extraer el token de las credenciales
    token = credentials.credentials

    # Decodificamos el token
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    # Extraemos el user_id del claim "sub" (subject)
    user_id: str | None = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    # Buscamos el usuario en la base de datos
    user = db.query(Member).filter(
        Member.id == int(user_id),
        Member.deleted_at.is_(None)  # Solo usuarios no eliminados
    ).first()

    if user is None:
        raise credentials_exception

    # Verificamos que el usuario esté activo
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )

    return user


def require_role(*allowed_roles: RoleType):
    """
    Factory function que crea una dependencia para verificar roles.

    Esta es la implementación de RBAC en código. Creas decoradores
    que verifican si el usuario tiene uno de los roles permitidos.

    RBAC los permisos están codificados aquí, no en la BD.

    Uso en endpoints:
        @router.delete("/tasks/{task_id}")
        def delete_task(
            current_user: Annotated[Member, Depends(require_role(RoleType.ADMIN, RoleType.MANAGER))]
        ):
            # Solo ADMIN o MANAGER pueden ejecutar esto
            pass

    Args:
        *allowed_roles: Roles que tienen permiso para acceder

    Returns:
        Función de dependencia que verifica el rol

    Ejemplo:
        # Solo admins
        Depends(require_role(RoleType.ADMIN))

        # Admins o managers
        Depends(require_role(RoleType.ADMIN, RoleType.MANAGER))
    """
    def role_checker(current_user: Annotated[Member, Depends(get_current_user)]) -> Member:
        """
        Dependencia interna que verifica el rol del usuario.

        Args:
            current_user: Usuario ya autenticado (de get_current_user)

        Returns:
            Member: El mismo usuario si tiene el rol requerido

        Raises:
            HTTPException: 403 si el usuario no tiene el rol requerido
        """
        # Obtenemos el rol del usuario (viene de la relación con Role)
        user_role = RoleType(current_user.role.name)

        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado. Roles permitidos: {', '.join([r.value for r in allowed_roles])}"
            )

        return current_user

    return role_checker
