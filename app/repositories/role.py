from sqlalchemy.orm import Session
from app.models.role import Role
from app.repositories.base import BaseRepository


class RoleRepository(BaseRepository[Role]):
    """
    Repositorio para operaciones de Role.

    Hereda todas las operaciones CRUD de BaseRepository.
    Solo agregamos métodos específicos que Role necesita.
    """

    def __init__(self):
        super().__init__(Role)

    def get_by_name(self, db: Session, name: str) -> Role | None:
        """
        Busca un rol por su nombre.

        Útil para validar que un rol existe antes de asignarlo,
        o para inicializar la base de datos con roles predefinidos.

        Args:
            db: Sesión de base de datos
            name: Nombre del rol (ej: "admin", "manager", "member")

        Returns:
            Role | None: El rol encontrado o None

        Ejemplo:
            admin_role = role_repo.get_by_name(db, "admin")
        """
        return db.query(Role).filter(Role.name == name).first()

    def get_all_active(self, db: Session) -> list[Role]:
        """
        Obtiene todos los roles disponibles.

        Role no tiene soft delete, así que simplemente devuelve todos.
        Este método existe por consistencia con otros repositories.

        Args:
            db: Sesión de base de datos

        Returns:
            list[Role]: Lista de todos los roles
        """
        return db.query(Role).all()


# Instancia global del repositorio
# Usamos una instancia única para toda la aplicación
role_repository = RoleRepository()
