import logging
from datetime import timedelta, timezone, datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.core.security import hash_password, verify_password, create_access_token
from app.core.config import settings
from app.core.limits import ResourceLimits
from app.core.security_monitoring import login_tracker
from app.repositories.member import member_repository
from app.repositories.role import role_repository
from app.schemas.member import MemberCreate, MemberResponse, MemberLogin, TokenResponse
from app.models.member import Member


logger = logging.getLogger("kairo.security")


class AuthService:
    """
    Service para autenticación y registro de usuarios.

    Responsabilidades (SRP):
    - Registrar nuevos usuarios
    - Autenticar usuarios existentes
    - Generar tokens JWT
    - Validar permisos para operaciones de autenticación
    """

    def register(self, db: Session, user_data: MemberCreate) -> MemberResponse:
        """
        Registra un nuevo usuario en el sistema.

        Este método implementa toda la lógica de negocio para registro:
        1. Valida que username no exista
        2. Valida que email no exista (si se proporciona)
        3. Valida que el rol exista
        4. Hashea el password con Argon2
        5. Crea el usuario en la base de datos
        6. Devuelve el usuario creado sin el password

        Args:
            db: Sesión de base de datos
            user_data: Datos del usuario a crear (incluye password en texto plano)

        Returns:
            MemberResponse: Usuario creado (sin password)

        Raises:
            HTTPException: 400 si username o email ya existen
            HTTPException: 404 si el rol no existe
            HTTPException: 500 si hay error al crear el usuario

        Ejemplo:
            new_user_data = MemberCreate(
                username="john_doe",
                password="SecurePass123",
                full_name="John Doe",
                email="john@example.com",
                role_id=2
            )
            user = auth_service.register(db, new_user_data)
        """

        # Verificar límite total de usuarios para prevenir saturar el sistema de usuarios
        total_members = db.query(Member).filter(
            Member.deleted_at.is_(None)).count()

        if total_members >= ResourceLimits.MAX_MEMBERS_TOTAL.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El sistema ha alcanzado su capacidad máxima de usuarios. Contacta al administrador para obtener acceso"
            )

        # Validación 1: Username único
        if member_repository.username_exists(db, user_data.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El username '{user_data.username}' ya está en uso"
            )

        # Validación 2: Email único (si se proporciona)
        if user_data.email and member_repository.email_exists(db, user_data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El email '{user_data.email}' ya está en uso"
            )

        # Validación 3: El rol debe existir
        role = role_repository.get_by_id(db, user_data.role_id)
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"El rol con ID {user_data.role_id} no existe"
            )

        # Hashear el password ANTES de guardarlo
        # NUNCA almacenes passwords en texto plano
        hashed_password = hash_password(user_data.password)

        # Preparar datos para crear el usuario
        # Excluimos el password y agregamos el hash
        user_dict = user_data.model_dump(exclude={'password'})
        user_dict['hashed_password'] = hashed_password

        try:
            # Crear el usuario usando el repository
            db_user = member_repository.create(db, user_dict)

            # Cargar el rol para incluirlo en la respuesta
            db_user = member_repository.get_by_id_with_role(db, db_user.id)

            # Transformar a schema de respuesta
            return MemberResponse(
                id=db_user.id,
                username=db_user.username,
                full_name=db_user.full_name,
                email=db_user.email,
                phone=db_user.phone,
                is_active=db_user.is_active,
                role_id=db_user.role_id,
                role_name=db_user.role.name,
                created_at=db_user.created_at,
                updated_at=db_user.updated_at,
                deleted_at=db_user.deleted_at
            )
        except Exception as e:
            # Si hay cualquier error, hacemos rollback
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al crear usuario: {str(e)}"
            ) from e

    def login(self, db: Session, credentials: MemberLogin) -> TokenResponse:
        """
        Autentica un usuario y genera un token JWT.

        Este método implementa la lógica de autenticación:
        1. Busca el usuario por username
        2. Verifica que el usuario exista y esté activo
        3. Verifica el password con Argon2
        4. Genera un token JWT con información del usuario
        5. Devuelve el token y los datos del usuario

        Args:
            db: Sesión de base de datos
            credentials: Username y password del usuario

        Returns:
            TokenResponse: Token JWT y datos del usuario

        Raises:
            HTTPException: 401 si las credenciales son incorrectas
            HTTPException: 403 si el usuario está inactivo

        IMPORTANTE SOBRE SEGURIDAD:
        Siempre devuelves el mismo mensaje de error para username incorrecto
        y password incorrecto. NUNCA digas "el usuario no existe" o "password
        incorrecto" porque le das información al atacante sobre qué usuarios
        existen en el sistema.
        """

        # Verificar si el usuario está bloqueado temporalmente
        is_blocked, blocked_until = login_tracker.is_blocked(
            credentials.username)

        if is_blocked:
            remaining_minutes = int(
                (blocked_until - datetime.now(timezone.utc)).total_seconds() / 60)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Cuenta temporalmente bloqueada por múltiples intentos fallidos. "
                f"Intenta nuevamente en {remaining_minutes} minutos."
            )

        # Buscar usuario por username
        user = member_repository.get_by_username(db, credentials.username)

        # Verificar que el usuario exista
        if not user:
            # registra intento fallido de login
            login_tracker.record_attempt(credentials.username, success=False)

            # logger para monitoreo
            logger.warning(
                "Intento de login fallido: usuario no existe",
                extra={
                    "usernmae": credentials.username,
                    "event": "login_failed_user_not_found"
                }
            )

            # respuesta a usuario
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales incorrectas",  # Mensaje genérico, no específico
                headers={"WWW-Authenticate": "Bearer"}
            )

        # Verificar el password
        if not verify_password(credentials.password, user.hashed_password):
            # registra intento fallido de login
            login_tracker.record_attempt(credentials.username, success=False)

            # logger de monitore
            logger.warning(
                "Intento de login fallido: password incorrecto",
                extra={
                    "usernmae": credentials.username,
                    "user_id": user.id,
                    "event": "login_failed_wrong_password"
                }
            )

            # respuesta a usuario
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales incorrectas",  # Mismo mensaje genérico
                headers={"WWW-Authenticate": "Bearer"}
            )

        # Verificar que el usuario esté activo
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuario inactivo. Contacte al administrador."
            )

        # Registrar intento exitoso
        login_tracker.record_attempt(credentials.username, success=True)

        # Cargar el rol del usuario
        user = member_repository.get_by_id_with_role(db, user.id)

        # logger para login exitoso
        logger.info(
            "Login exitoso",
            extra={
                "username": user.username,
                "user_id": user.id,
                "role": user.role.name,
                "event": "login_success"
            }
        )

        # Crear el token JWT
        # El payload incluye información del usuario que necesitaremos después
        access_token_expires = timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={
                # "sub" (subject) es estándar JWT para el ID
                "sub": str(user.id),
                "username": user.username,
                "role": user.role.name
            },
            expires_delta=access_token_expires
        )

        # Preparar respuesta con token y datos del usuario
        user_response = MemberResponse(
            id=user.id,
            username=user.username,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
            is_active=user.is_active,
            role_id=user.role_id,
            role_name=user.role.name,
            created_at=user.created_at,
            updated_at=user.updated_at,
            deleted_at=user.deleted_at
        )

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            user=user_response
        )


# Instancia global del service
auth_service = AuthService()
