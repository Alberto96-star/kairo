from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.member import Member
from app.repositories.member import member_repository
from app.repositories.role import role_repository
from app.schemas.member import MemberUpdate, MemberResponse, PasswordChange
from app.core.enums import RoleType
import logging


logger = logging.getLogger(__name__)


class MemberService:
    """
    Service para operaciones CRUD de Members.

    Responsabilidades (SRP):
    - Gestionar usuarios (actualizar, desactivar, eliminar)
    - Validar permisos RBAC para operaciones
    - Aplicar reglas de negocio específicas de usuarios
    """

    def get_by_id(self, db: Session, user_id: int, current_user: Member) -> MemberResponse:
        """
        Obtiene un usuario por ID con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: puede ver cualquier usuario
        - MANAGER: puede ver cualquier usuario
        - MEMBER: solo puede ver su propio perfil

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario a obtener
            current_user: Usuario autenticado haciendo la request

        Returns:
            MemberResponse: Datos del usuario

        Raises:
            HTTPException: 404 si el usuario no existe
            HTTPException: 403 si no tiene permisos para ver este usuario
        """
        # Verificar que el usuario exista
        user = member_repository.get_by_id_with_role(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado"
            )

        # Validación RBAC: MEMBER solo puede ver su propio perfil
        current_role = RoleType(current_user.role.name)
        if current_role == RoleType.MEMBER and current_user.id != user_id:
            # logger.warning(
            #     f"Intento de acceso no autorizado: "
            #     f"User {current_user.id} ({current_user.username}) "
            #     f"intentó actualizar User {user_id}"
            # )
            logger.warning(
                "Intento de acceso no autorizado: User %s (%s) intentó actualizar User %s",
                current_user.id, current_user.username, user_id
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para ver este usuario"
            )

        # Transformar a schema de respuesta
        return MemberResponse(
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

    def get_all(
        self,
        db: Session,
        current_user: Member,
        skip: int = 0,
        limit: int = 100
    ) -> list[MemberResponse]:
        """
        Obtiene lista de usuarios con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: puede ver todos los usuarios
        - MANAGER: puede ver todos los usuarios
        - MEMBER: no puede listar usuarios (solo ver su propio perfil)

        Args:
            db: Sesión de base de datos
            current_user: Usuario autenticado
            skip: Registros a saltar (paginación)
            limit: Número máximo de registros

        Returns:
            list[MemberResponse]: Lista de usuarios

        Raises:
            HTTPException: 403 si es MEMBER (no tiene permiso)
        """
        current_role = RoleType(current_user.role.name)

        # MEMBER no puede listar usuarios
        if current_role == RoleType.MEMBER:
            logger.warning(
                "Intento de acceso no autorizado: User %s (%s)",
                current_user.id, current_user.username
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para listar usuarios"
            )

        # Obtener usuarios
        users = member_repository.get_all(db, skip=skip, limit=limit)

        # Transformar a schemas de respuesta
        return [
            MemberResponse(
                id=user.id,
                username=user.username,
                full_name=user.full_name,
                email=user.email,
                phone=user.phone,
                is_active=user.is_active,
                role_id=user.role_id,
                role_name=user.role.name if user.role else None,
                created_at=user.created_at,
                updated_at=user.updated_at,
                deleted_at=user.deleted_at
            )
            for user in users
        ]

    def update(
        self,
        db: Session,
        user_id: int,
        user_data: MemberUpdate,
        current_user: Member
    ) -> MemberResponse:
        """
        Actualiza un usuario con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: puede actualizar cualquier usuario, incluyendo cambiar roles
        - MANAGER: puede actualizar cualquier usuario, pero NO puede cambiar roles
        - MEMBER: solo puede actualizar su propio perfil, pero NO puede cambiar su rol ni is_active

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario a actualizar
            user_data: Datos a actualizar
            current_user: Usuario autenticado

        Returns:
            MemberResponse: Usuario actualizado

        Raises:
            HTTPException: 404 si el usuario no existe
            HTTPException: 403 si no tiene permisos
            HTTPException: 400 si hay validaciones fallidas
        """
        # Verificar que el usuario exista
        user = member_repository.get_by_id_with_role(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado"
            )

        current_role = RoleType(current_user.role.name)

        # Validación RBAC: MEMBER solo puede actualizar su propio perfil
        # prevención de idor (Insecure Direct Object Reference)
        if current_role == RoleType.MEMBER and current_user.id != user_id:
            logger.warning(
                "Intento de acceso no autorizado: User %s (%s) intentó actualizar User %s",
                current_user.id, current_user.username, user_id
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para actualizar este usuario"
            )

        # Preparar datos para actualización
        update_dict = user_data.model_dump(exclude_unset=True)

        # Validaciones según el rol
        if current_role == RoleType.MEMBER:
            # MEMBER no puede cambiar su rol ni su estado activo
            if 'role_id' in update_dict:
                logger.warning(
                    "Intento de acceso no autorizado: User %s (%s) intentó actualizar su rol User %s",
                    current_user.id, current_user.username, user_id
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="No puedes cambiar tu propio rol"
                )
            if 'is_active' in update_dict:
                logger.warning(
                    "Intento de acceso no autorizado: User %s (%s) intentó actualizar su estado User %s",
                    current_user.id, current_user.username, user_id
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="No puedes cambiar tu estado activo"
                )

        if current_role == RoleType.MANAGER:
            # MANAGER no puede cambiar roles
            if 'role_id' in update_dict:
                logger.warning(
                    "Intento de acceso no autorizado: User %s (%s) intentó actualizar rol de User %s",
                    current_user.id, current_user.username, user_id
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Los managers no pueden cambiar roles. Contacta a un administrador."
                )

        # Validar que el email no esté en uso por otro usuario (si se está cambiando)
        if 'email' in update_dict and update_dict['email']:
            if member_repository.email_exists(db, update_dict['email'], exclude_id=user_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El email '{update_dict['email']}' ya está en uso"
                )

        # Validar que el rol exista (si se está cambiando)
        if 'role_id' in update_dict:
            role = role_repository.get_by_id(db, update_dict['role_id'])
            if not role:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El rol con ID {update_dict['role_id']} no existe"
                )

        try:
            # Actualizar el usuario
            updated_user = member_repository.update(db, user, update_dict)

            # Recargar con relaciones
            updated_user = member_repository.get_by_id_with_role(
                db, updated_user.id)

            # Transformar a schema de respuesta
            return MemberResponse(
                id=updated_user.id,
                username=updated_user.username,
                full_name=updated_user.full_name,
                email=updated_user.email,
                phone=updated_user.phone,
                is_active=updated_user.is_active,
                role_id=updated_user.role_id,
                role_name=updated_user.role.name,
                created_at=updated_user.created_at,
                updated_at=updated_user.updated_at,
                deleted_at=updated_user.deleted_at
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al actualizar usuario: {str(e)}"
            ) from e

    def delete(self, db: Session, user_id: int, current_user: Member) -> dict:
        """
        Elimina un usuario (soft delete) con validación de permisos RBAC.

        Reglas RBAC:
        - ADMIN: puede eliminar cualquier usuario excepto a sí mismo
        - MANAGER: NO puede eliminar usuarios
        - MEMBER: NO puede eliminar usuarios

        Regla de negocio adicional: No puedes eliminarte a ti mismo
        para evitar quedarte sin acceso al sistema.

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario a eliminar
            current_user: Usuario autenticado

        Returns:
            dict: Mensaje de confirmación

        Raises:
            HTTPException: 404 si el usuario no existe
            HTTPException: 403 si no tiene permisos
            HTTPException: 400 si intenta eliminarse a sí mismo
        """
        current_role = RoleType(current_user.role.name)

        # Solo ADMIN puede eliminar usuarios
        if current_role != RoleType.ADMIN:
            logger.warning(
                "Intento de acceso no autorizado: User %s (%s) intentó eliminar User %s",
                current_user.id, current_user.username, user_id
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los administradores pueden eliminar usuarios"
            )

        # Verificar que el usuario exista
        user = member_repository.get_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado"
            )

        # No puedes eliminarte a ti mismo
        if current_user.id == user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes eliminar tu propia cuenta"
            )

        try:
            # Soft delete
            member_repository.soft_delete(db, user, deleted_by=current_user.id)

            return {
                "message": f"Usuario '{user.username}' eliminado exitosamente",
                "deleted_id": user_id
            }
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al eliminar usuario: {str(e)}"
            ) from e

    def change_password(
        self,
        db: Session,
        user_id: int,
        password_data: PasswordChange,
        current_user: Member
    ) -> dict:
        """
        Cambia la contraseña de un usuario.

        REGLAS DE SEGURIDAD IMPORTANTES:
        1. Solo el usuario puede cambiar su propia contraseña
        2. Debe proporcionar la contraseña actual correcta
        3. La nueva contraseña debe ser diferente de la actual
        4. Ni siquiera Admin puede cambiar contraseñas de otros sin la actual

        La última regla es controversial pero más segura. Si Admin necesita
        dar acceso a una cuenta, debería crear una nueva o usar "reset password".

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario que cambiará su contraseña
            password_data: Datos del cambio (actual, nueva, confirmación)
            current_user: Usuario autenticado

        Returns:
            dict: Mensaje de confirmación

        Raises:
            HTTPException: 403 si intenta cambiar contraseña de otro usuario
            HTTPException: 404 si el usuario no existe
            HTTPException: 401 si la contraseña actual es incorrecta
            HTTPException: 400 si la nueva contraseña es igual a la actual
        """
        from app.core.security import verify_password, hash_password

        # REGLA 1: Solo puedes cambiar tu propia contraseña
        if current_user.id != user_id:
            logger.warning(
                "Intento de acceso no autorizado: User %s (%s) intentó actualizar contraseña de User %s",
                current_user.id, current_user.username, user_id
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo puedes cambiar tu propia contraseña"
            )

        # Obtener el usuario
        user = member_repository.get_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {user_id} no encontrado"
            )

        # REGLA 2: Verificar que la contraseña actual sea correcta
        if not verify_password(password_data.current_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Contraseña actual incorrecta"
            )

        # REGLA 3: La nueva contraseña debe ser diferente de la actual
        if verify_password(password_data.new_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La nueva contraseña debe ser diferente de la actual"
            )

        # Hashear la nueva contraseña
        new_hashed_password = hash_password(password_data.new_password)

        try:
            # Actualizar la contraseña
            update_dict = {"hashed_password": new_hashed_password}
            member_repository.update(db, user, update_dict)

            return {
                "message": "Contraseña actualizada exitosamente",
                "user_id": user_id
            }
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al cambiar contraseña: {str(e)}"
            ) from e


# Instancia global del service
member_service = MemberService()
