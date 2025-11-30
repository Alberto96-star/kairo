"""
Límites de recursos para prevenir abuse.

Define cuotas máximas para diferentes tipos de recursos.
"""

from enum import Enum


class ResourceLimits(Enum):
    """Límites de recursos por rol."""

    # Límites de tareas
    MAX_TASKS_PER_USER_MEMBER = 100
    MAX_TASKS_PER_USER_MANAGER = 500
    MAX_TASKS_PER_USER_ADMIN = 10000  # Prácticamente ilimitado

    # Límites de texto
    MAX_TASK_TITLE_LENGTH = 200
    MAX_TASK_DESCRIPTION_LENGTH = 5000  # 5KB

    # Límites de miembros (para registro masivo)
    MAX_MEMBERS_TOTAL = 1000  # Ajustar según necesidades


def get_max_tasks_for_role(role_name: str) -> int:
    """
    Obtiene el límite de tareas según el rol.

    Args:
        role_name: Nombre del rol (admin, manager, member)

    Returns:
        int: Número máximo de tareas permitidas
    """
    limits = {
        "admin": ResourceLimits.MAX_TASKS_PER_USER_ADMIN.value,
        "manager": ResourceLimits.MAX_TASKS_PER_USER_MANAGER.value,
        "member": ResourceLimits.MAX_TASKS_PER_USER_MEMBER.value,
    }

    return limits.get(role_name, ResourceLimits.MAX_TASKS_PER_USER_MEMBER.value)
