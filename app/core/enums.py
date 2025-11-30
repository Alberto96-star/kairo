"""

Definir nuestros enums y la clase base. Los enums nos dan seguridad de tipos y evitan strings mágicos en el código.

"""

from enum import Enum


class TaskStatus(str, Enum):
    """
    Estados posibles para una tarea.

    Heredamos tanto de str como de Enum para obtener lo mejor de ambos mundos:
    - Como Enum, obtenemos validación de tipos y autocompletado en el IDE
    - Como str, los valores son serializables directamente a JSON sin conversión

    Solo permitimos tres estados para mantener simplicidad, estos se pueden ampliar
    """
    PENDING = "pendiente"
    COMPLETED = "completado"
    CANCELLED = "cancelado"


class RoleType(str, Enum):
    """
    Estos roles son fijos en código y no configurables por usuarios.
    Los permisos asociados a cada rol se implementan en decoradores y lógica de negocio.

    ADMIN: Control total del sistema
        - Puede crear, modificar y eliminar cualquier recurso
        - Puede gestionar usuarios y asignar roles
        - Puede ver y modificar cualquier tarea

    MANAGER: Gestión de tareas y coordinación
        - Puede crear y asignar tareas a cualquier miembro
        - Puede ver todas las tareas del sistema
        - Puede modificar y eliminar las tareas que creó
        - Puede ver la lista de miembros pero no modificarlos

    MEMBER: Usuario básico del sistema
        - Puede ver las tareas asignadas a él o que él creó
        - Puede actualizar el estado de sus tareas asignadas
        - No puede crear nuevas tareas
        - Solo puede ver su propio perfil
    """
    ADMIN = "admin"
    MANAGER = "manager"
    MEMBER = "member"
