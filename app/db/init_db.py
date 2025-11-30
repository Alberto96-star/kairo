"""
Script para inicializar la base de datos.

Este script:
1. Crea todas las tablas definidas en los modelos
2. Inserta los roles predefinidos (admin, manager, member)
3. Opcionalmente crea un usuario admin por defecto

Ejecutar con: python -m app.db.init_db
"""

from sqlalchemy.orm import Session
from app.db.database import engine, SessionLocal
from app.models.base import Base
from app.models.role import Role
from app.models.member import Member
from app.models.task import Task
from app.core.security import hash_password
from app.core.enums import RoleType


def create_tables():
    """
    Crea todas las tablas en la base de datos.

    Base.metadata.create_all() crea todas las tablas definidas
    en los modelos que heredan de Base.

    IMPORTANTE: Este método NO elimina tablas existentes.
    Si cambias un modelo, necesitas usar Alembic para migraciones.
    """
    print("📦 Creando tablas en la base de datos...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tablas creadas exitosamente")


def init_roles(db: Session):
    """
    Inicializa los roles predefinidos del sistema.

    En RBAC Nivel 1, los roles son fijos en código.
    Este método los crea en la base de datos si no existen.

    Args:
        db: Sesión de base de datos
    """
    print("\n👥 Inicializando roles...")

    roles_data = [
        {
            "name": RoleType.ADMIN.value,
            "description": "Administrador del sistema con control total"
        },
        {
            "name": RoleType.MANAGER.value,
            "description": "Manager que puede crear y gestionar tareas"
        },
        {
            "name": RoleType.MEMBER.value,
            "description": "Miembro que puede trabajar en tareas asignadas"
        }
    ]

    for role_data in roles_data:
        # Verificar si el rol ya existe
        existing_role = db.query(Role).filter(
            Role.name == role_data["name"]).first()

        if not existing_role:
            role = Role(**role_data)
            db.add(role)
            print(f"  ✓ Rol '{role_data['name']}' creado")
        else:
            print(f"  ⊙ Rol '{role_data['name']}' ya existe")

    db.commit()
    print("✅ Roles inicializados correctamente")


def create_admin_user(db: Session, username: str = "admin", password: str = "admin123"):
    """
    Crea un usuario administrador por defecto.

    ADVERTENCIA DE SEGURIDAD:
    Este usuario es para desarrollo/testing. En producción:
    1. Usa un password fuerte y único
    2. Cámbialo inmediatamente después del primer login
    3. Considera no crear este usuario automáticamente

    Args:
        db: Sesión de base de datos
        username: Username del admin (default: "admin")
        password: Password del admin (default: "admin123")
    """
    print("\n🔐 Creando usuario administrador...")

    # Verificar si ya existe un admin
    existing_admin = db.query(Member).filter(
        Member.username == username).first()

    if existing_admin:
        print(f"  ⊙ Usuario '{username}' ya existe")
        return

    # Obtener el rol de admin
    admin_role = db.query(Role).filter(
        Role.name == RoleType.ADMIN.value).first()

    if not admin_role:
        print("  ❌ Error: Rol de admin no encontrado. Ejecuta init_roles primero.")
        return

    # Crear el usuario admin
    admin_user = Member(
        username=username,
        full_name="Administrador del Sistema",
        email="admin@example.com",
        hashed_password=hash_password(password),
        role_id=admin_role.id,
        is_active=True
    )

    db.add(admin_user)
    db.commit()

    print(f"  ✓ Usuario admin creado:")
    print(f"    Username: {username}")
    print(f"    Password: {password}")
    print(f"    ⚠️  IMPORTANTE: Cambia este password en producción!")
    print("✅ Usuario administrador creado correctamente")


def init_database():
    """
    Función principal que inicializa toda la base de datos.

    Ejecuta todas las operaciones de inicialización en orden:
    1. Crear tablas
    2. Insertar roles
    3. Crear usuario admin
    """
    print("\n" + "="*60)
    print("🚀 INICIALIZANDO BASE DE DATOS DE KAIRO")
    print("="*60)

    # Crear tablas
    create_tables()

    # Crear sesión de base de datos
    db = SessionLocal()

    try:
        # Inicializar roles
        init_roles(db)

        # Crear usuario admin por defecto
        create_admin_user(db)

        print("\n" + "="*60)
        print("✅ BASE DE DATOS INICIALIZADA CORRECTAMENTE")
        print("="*60)
        print("\n📝 Próximos pasos:")
        print("  1. Ejecuta la aplicación: uvicorn app.main:app --reload")
        print("  2. Abre la documentación: http://localhost:8000/docs")
        print("  3. Haz login con el usuario admin creado")
        print("  4. ⚠️  Cambia el password del admin inmediatamente")
        print("\n")

    except Exception as e:
        print(f"\n❌ Error durante la inicialización: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    """
    Punto de entrada cuando ejecutas el script directamente.

    Uso: python -m app.db.init_db
    """
    init_database()
