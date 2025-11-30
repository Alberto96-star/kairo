from sqlalchemy.orm import Session, joinedload
from app.models.member import Member
from app.repositories.base import BaseRepository


class MemberRepository(BaseRepository[Member]):
    """
    Repositorio para operaciones de Member.

    Incluye métodos específicos para autenticación y búsqueda de usuarios.
    """

    def __init__(self):
        super().__init__(Member)

    def get_by_username(self, db: Session, username: str, include_deleted: bool = False) -> Member | None:
        """
        Busca un usuario por su username.

        Crítico para el login: necesitamos buscar por username,
        no por ID, porque el usuario proporciona su username.

        Args:
            db: Sesión de base de datos
            username: Username del usuario
            include_deleted: Si True, incluye usuarios eliminados

        Returns:
            Member | None: El usuario encontrado o None

        Ejemplo:
            user = member_repo.get_by_username(db, "john_doe")
            if user and verify_password(password, user.hashed_password):
                # Login exitoso
        """
        query = db.query(Member).filter(Member.username == username)

        if not include_deleted:
            query = query.filter(Member.deleted_at.is_(None))

        return query.first()

    def get_by_email(self, db: Session, email: str, include_deleted: bool = False) -> Member | None:
        """
        Busca un usuario por su email.

        Útil para validar que un email no esté duplicado,
        o para funcionalidades de recuperación de contraseña.

        Args:
            db: Sesión de base de datos
            email: Email del usuario
            include_deleted: Si True, incluye usuarios eliminados

        Returns:
            Member | None: El usuario encontrado o None
        """
        query = db.query(Member).filter(Member.email == email)

        if not include_deleted:
            query = query.filter(Member.deleted_at.is_(None))

        return query.first()

    def get_by_id_with_role(self, db: Session, id: int, include_deleted: bool = False) -> Member | None:
        """
        Obtiene un usuario por ID incluyendo su relación con Role.

        Usa joinedload para hacer un JOIN en una sola query en lugar
        de dos queries separadas (evita el problema N+1).

        Esto es crítico para performance cuando necesitas el rol del usuario.

        Args:
            db: Sesión de base de datos
            id: ID del usuario
            include_deleted: Si True, incluye usuarios eliminados

        Returns:
            Member | None: El usuario con su rol cargado, o None

        Ejemplo:
            user = member_repo.get_by_id_with_role(db, 1)
            print(user.role.name)  # No hace query adicional, ya está cargado
        """
        query = db.query(Member).options(
            joinedload(Member.role)).filter(Member.id == id)

        if not include_deleted:
            query = query.filter(Member.deleted_at.is_(None))

        return query.first()

    def get_all_by_role(self, db: Session, role_id: int, include_deleted: bool = False) -> list[Member]:
        """
        Obtiene todos los usuarios con un rol específico.

        Útil para reportes o para obtener todos los admins, managers, etc.

        Args:
            db: Sesión de base de datos
            role_id: ID del rol a filtrar
            include_deleted: Si True, incluye usuarios eliminados

        Returns:
            list[Member]: Lista de usuarios con ese rol

        Ejemplo:
            # Obtener todos los admins
            admin_role = role_repo.get_by_name(db, "admin")
            admins = member_repo.get_all_by_role(db, admin_role.id)
        """
        query = db.query(Member).filter(Member.role_id == role_id)

        if not include_deleted:
            query = query.filter(Member.deleted_at.is_(None))

        return query.all()

    def get_active_users(self, db: Session, skip: int = 0, limit: int = 100) -> list[Member]:
        """
        Obtiene usuarios activos (is_active=True y no eliminados).

        Combina dos filtros: is_active y deleted_at.
        Estos son conceptos diferentes:
        - is_active: usuario temporalmente suspendido
        - deleted_at: usuario eliminado del sistema

        Args:
            db: Sesión de base de datos
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros

        Returns:
            list[Member]: Lista de usuarios activos
        """
        return db.query(Member).filter(
            Member.is_active == True,
            Member.deleted_at.is_(None)
        ).offset(skip).limit(limit).all()

    def username_exists(self, db: Session, username: str, exclude_id: int | None = None) -> bool:
        """
        Verifica si un username ya existe en el sistema.

        Útil para validación antes de crear o actualizar usuarios.
        El parámetro exclude_id permite excluir un usuario específico,
        útil cuando estás actualizando y no quieres que el username
        actual del usuario cuente como "ya existente".

        Args:
            db: Sesión de base de datos
            username: Username a verificar
            exclude_id: ID de usuario a excluir de la búsqueda

        Returns:
            bool: True si el username ya existe, False si no

        Ejemplo:
            # Al crear usuario
            if member_repo.username_exists(db, "john_doe"):
                raise ValueError("Username ya existe")

            # Al actualizar usuario (excluimos el ID del usuario actual)
            if member_repo.username_exists(db, "john_doe", exclude_id=current_user.id):
                raise ValueError("Username ya existe")
        """
        query = db.query(Member).filter(
            Member.username == username,
            Member.deleted_at.is_(None)
        )

        if exclude_id is not None:
            query = query.filter(Member.id != exclude_id)

        return query.first() is not None

    def email_exists(self, db: Session, email: str, exclude_id: int | None = None) -> bool:
        """
        Verifica si un email ya existe en el sistema.

        Similar a username_exists pero para email.

        Args:
            db: Sesión de base de datos
            email: Email a verificar
            exclude_id: ID de usuario a excluir de la búsqueda

        Returns:
            bool: True si el email ya existe, False si no
        """
        if email is None:
            return False

        query = db.query(Member).filter(
            Member.email == email,
            Member.deleted_at.is_(None)
        )

        if exclude_id is not None:
            query = query.filter(Member.id != exclude_id)

        return query.first() is not None


# Instancia global del repositorio
member_repository = MemberRepository()
