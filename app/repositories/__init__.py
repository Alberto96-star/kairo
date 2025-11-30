"""
Repositories para acceso a datos.

La capa de repository abstrae el acceso a la base de datos.
Los services usan repositories, nunca SQLAlchemy directamente.
"""

from app.repositories.role import role_repository
from app.repositories.member import member_repository
from app.repositories.task import task_repository

__all__ = [
    "role_repository",
    "member_repository",
    "task_repository",
]
