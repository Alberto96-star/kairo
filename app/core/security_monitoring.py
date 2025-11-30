"""
Sistema de monitoreo de seguridad para detectar patrones de ataque.

Detecta y bloquea comportamiento sospechoso como:
- Múltiples intentos de login fallidos
- Patrones de credential stuffing
- Account enumeration attempts
"""

from datetime import datetime, timedelta, timezone
from collections import defaultdict
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class LoginAttemptTracker:
    """
    Rastrea intentos de login para detectar ataques.

    En producción, esto debería usar Redis o similar para compartir
    estado entre múltiples workers. Para desarrollo, usamos memoria.
    """

    def __init__(self):
        # Estructura: {username: [(timestamp, success)]}
        self.attempts: Dict[str,
                            List[tuple[datetime, bool]]] = defaultdict(list)

        # Usuarios temporalmente bloqueados: {username: blocked_until}
        self.blocked_users: Dict[str, datetime] = {}

    def record_attempt(self, username: str, success: bool) -> None:
        """
        Registra un intento de login.

        Args:
            username: Username que intentó hacer login
            success: Si el login fue exitoso o no
        """
        now = datetime.now(timezone.utc)

        # Limpiar intentos antiguos (más de 1 hora)
        cutoff = now - timedelta(hours=1)
        self.attempts[username] = [
            (ts, s) for ts, s in self.attempts[username]
            if ts > cutoff
        ]

        # Registrar nuevo intento
        self.attempts[username].append((now, success))

        # Si hubo muchos fallos consecutivos, bloquear temporalmente
        if not success:
            # Últimos 10 intentos
            recent_attempts = self.attempts[username][-10:]
            recent_failures = sum(1 for _, s in recent_attempts if not s)

            if recent_failures >= 5:  # 5 o más fallos en los últimos 10 intentos
                # Bloquear por 15 minutos
                self.blocked_users[username] = now + timedelta(minutes=15)
                logger.warning(
                    "Usuario '%s' temporalmente bloqueado por múltiples intentos de login fallidos", username
                )

    def is_blocked(self, username: str) -> tuple[bool, datetime | None]:
        """
        Verifica si un usuario está temporalmente bloqueado.

        Args:
            username: Username a verificar

        Returns:
            (bloqueado, momento_de_desbloqueo)
        """
        if username not in self.blocked_users:
            return False, None

        blocked_until = self.blocked_users[username]
        now = datetime.now(timezone.utc)

        if now >= blocked_until:
            # El bloqueo expiró, eliminar
            del self.blocked_users[username]
            return False, None

        return True, blocked_until

    def get_failure_count(self, username: str, window_minutes: int = 60) -> int:
        """
        Cuenta cuántos intentos fallidos ha tenido un usuario.

        Args:
            username: Username a verificar
            window_minutes: Ventana de tiempo en minutos

        Returns:
            int: Número de intentos fallidos en la ventana de tiempo
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=window_minutes)

        failures = sum(
            1 for ts, success in self.attempts.get(username, [])
            if ts > cutoff and not success
        )

        return failures


# Instancia global del tracker
login_tracker = LoginAttemptTracker()
