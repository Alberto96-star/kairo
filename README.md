# Kairo - API de Gestión de Tareas con Seguridad Empresarial

API RESTful para gestión de tareas con autenticación JWT, sistema de control de acceso basado en roles (RBAC), y seguridad implementada siguiendo OWASP Top 10. Construida con FastAPI, SQLAlchemy y PostgreSQL, aplicando principios SOLID y mejores prácticas de desarrollo seguro.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.5-009688.svg)](https://fastapi.tiangolo.com/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0.44-red.svg)](https://www.sqlalchemy.org/)
[![Security](https://img.shields.io/badge/Security-OWASP%20Top%2010-success.svg)](https://owasp.org/www-project-top-ten/)

## 🎯 Características Principales

### Funcionalidades Core
- ✅ **Autenticación JWT**: Sistema seguro de registro y login con tokens Bearer
- ✅ **RBAC Nivel 1**: Control de acceso basado en roles predefinidos (Admin, Manager, Member)
- ✅ **Gestión de Tareas**: CRUD completo con asignaciones, estados y fechas límite
- ✅ **Gestión de Usuarios**: Creación, actualización, soft delete y cambio de contraseña
- ✅ **Soft Delete**: Auditoría completa sin pérdida de datos
- ✅ **Documentación Interactiva**: Swagger UI y ReDoc incluidos

### Seguridad (OWASP Top 10 Implementado)
- 🔒 **Control de Acceso Robusto**: Validación RBAC en cada operación
- 🔒 **Criptografía Segura**: Argon2 para passwords, JWT HS256 para tokens
- 🔒 **Protección contra Inyección**: SQLAlchemy ORM + sanitización HTML
- 🔒 **Rate Limiting**: Protección contra brute force y DoS
- 🔒 **Headers de Seguridad**: CSP, X-Frame-Options, HSTS, y más
- 🔒 **Logging de Seguridad**: Registro completo de eventos críticos
- 🔒 **Validación Estricta**: Pydantic schemas con sanitización XSS
- 🔒 **Límites de Recursos**: Protección contra abuse de recursos

### Arquitectura
- 🏗️ **Principios SOLID**: SRP, OCP, DIP aplicados consistentemente
- 🏗️ **Arquitectura en Capas**: Separación clara entre routers, services, repositories
- 🏗️ **Código Testeable**: Inversión de dependencias facilita testing
- 🏗️ **Optimización N+1**: Uso de eager loading para queries eficientes

## 📋 Tabla de Contenidos

- [Seguridad - Implementación OWASP Top 10](#-seguridad---implementación-owasp-top-10)
- [Arquitectura](#️-arquitectura)
- [Sistema RBAC](#-sistema-rbac-role-based-access-control)
- [Instalación](#-instalación-y-configuración)
- [Documentación de la API](#-documentación-de-la-api)
- [Ejemplos de Uso](#-ejemplos-de-uso)
- [Modelo de Datos](#️-modelo-de-datos)
- [Stack Tecnológico](#️-stack-tecnológico)
- [Estructura del Proyecto](#-estructura-del-proyecto)

## 🔐 Seguridad - Implementación OWASP Top 10

Este proyecto implementa protecciones contra las 10 vulnerabilidades más críticas según OWASP:

### 1. Control de Acceso (Broken Access Control) ✅

**Implementado:**
- Sistema RBAC con validación en cada endpoint
- Verificación de permisos específicos por recurso (no solo por rol)
- Prevención de IDOR (Insecure Direct Object Reference)
- Validación de que usuarios solo accedan a sus propios recursos

**Ejemplo:**
```python
# Members solo pueden actualizar su propio perfil
if current_role == RoleType.MEMBER and current_user.id != user_id:
    raise HTTPException(status_code=403, detail="No autorizado")
```

### 2. Fallos Criptográficos ✅

**Implementado:**
- **Argon2id** para hashing de passwords (ganador Password Hashing Competition)
  - Time cost: 2, Memory cost: 64MB, Parallelism: 4
- **JWT HS256** para tokens de autenticación
- **SECRET_KEY obligatoria** configurada vía variables de entorno
- **Validación de fortaleza** de SECRET_KEY y passwords
- **HTTPS redirect** en producción (middleware incluido)

**Configuración:**
```python
ARGON2_TIME_COST=2
ARGON2_MEMORY_COST=65536
ARGON2_PARALLELISM=4
SECRET_KEY=<generado-con-openssl-rand-hex-32>
```

### 3. Inyección SQL y XSS ✅

**Protección SQL Injection:**
- SQLAlchemy ORM con queries parametrizadas
- Sin concatenación de strings en queries
- Validadores adicionales contra patrones SQL peligrosos

**Protección XSS:**
- Sanitización HTML en todos los inputs de texto
- Escape de caracteres especiales (<, >, &, ", ')
- Headers CSP (Content-Security-Policy)
- Validación estricta con Pydantic

**Implementación:**
```python
@field_validator('title', 'description')
def sanitize_text_fields(cls, v):
    return sanitize_html_content(v)  # Escapa HTML
```

### 4. Diseño Inseguro ✅

**Implementado:**
- **Rate Limiting**: 
  - Login: 5 intentos/minuto por IP
  - Registro: 2 registros/hora por IP
- **Límites de recursos**:
  - Members: 100 tareas máximo
  - Managers: 500 tareas máximo
  - Descripción de tarea: 5KB máximo
- **Bloqueo temporal**: 5 fallos de login = 15 minutos bloqueado
- **Validación de contraseña**: Mínimo 8 caracteres, letra + número

### 5. Mala Configuración de Seguridad ✅

**Implementado:**
- **Headers de seguridad HTTP**:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `X-XSS-Protection: 1; mode=block`
  - `Strict-Transport-Security` (HSTS en HTTPS)
  - `Content-Security-Policy`
  - `Permissions-Policy` (bloquea APIs de navegador no usadas)
- **Variables de entorno obligatorias** (SECRET_KEY, DATABASE_URL, ENVIRONMENT)
- **Mensajes de error genéricos** en producción
- **Separación de entornos** (development/production)

### 6. Componentes Vulnerables ✅

**Buenas prácticas:**
- Todas las dependencias son versiones recientes y estables
- `requirements.txt` con versiones específicas
- Documentación para escaneo con `safety check`
- Proceso de actualización documentado

**Verificación:**
```bash
pip install safety
safety check
```

### 7. Fallos de Autenticación ✅

**Implementado:**
- **Detección de ataques**:
  - Tracking de intentos de login fallidos
  - Bloqueo temporal automático
  - Logging de eventos sospechosos
- **Tokens JWT**:
  - Expiración configurable (30 minutos default)
  - Firmados criptográficamente
  - Claims mínimos necesarios
- **Validación de passwords**:
  - Política de complejidad (letra + número)
  - Mínimo 8 caracteres
  - Cambio de contraseña requiere contraseña actual

### 8. Integridad de Datos ✅

**Implementado:**
- Uso de dependencias verificadas desde PyPI
- SQLAlchemy ORM previene manipulación de queries
- Validación estricta de tipos con Pydantic
- Sin deserialización de formatos inseguros (pickle, YAML)
- Logs de auditoría completos (quién, qué, cuándo)

### 9. Logging y Monitoreo ✅

**Implementado:**
- **Logging estructurado** en formato JSON (producción)
- **Eventos de seguridad registrados**:
  - Logins exitosos y fallidos
  - Intentos de acceso no autorizado
  - Cambios de roles/permisos
  - Creación/eliminación de usuarios
  - Errores y excepciones
- **Niveles configurables** según entorno
- **No se loggea información sensible** (passwords, tokens)

**Eventos registrados:**
```python
logger.info("Login exitoso", extra={
    "user_id": user.id,
    "username": user.username,
    "role": user.role.name,
    "event": "login_success"
})
```

### 10. SSRF (Server-Side Request Forgery) ✅

**Estado:** No vulnerable

La API no hace requests HTTP a URLs proporcionadas por usuarios, por lo tanto no es vulnerable a SSRF. Si en el futuro se implementan webhooks o import de datos desde URLs, se incluyen validadores de seguridad en `app/core/validators.py`.

---

## 🏗️ Arquitectura

El proyecto sigue una arquitectura en capas que respeta los principios SOLID:
```
┌─────────────────────────────────────────────────────┐
│           API Layer (Routers + Middleware)          │
│  - Validación de requests con Pydantic             │
│  - Rate limiting                                     │
│  - Security headers                                  │
│  - Logging de requests                               │
└─────────────────┬───────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────┐
│              Service Layer (Services)               │
│  - Lógica de negocio                               │
│  - Validaciones RBAC                                │
│  - Orquestación de operaciones                      │
│  - Gestión de transacciones                         │
└─────────────────┬───────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────┐
│          Repository Layer (Repositories)            │
│  - Acceso a datos                                   │
│  - Queries de SQLAlchemy                            │
│  - Abstracción de la base de datos                  │
└─────────────────┬───────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────┐
│               Database (PostgreSQL)                 │
└─────────────────────────────────────────────────────┘
```

### Principios SOLID Aplicados

**Single Responsibility Principle (SRP):**
- Cada clase tiene una única responsabilidad
- Routers: solo manejan HTTP
- Services: solo contienen lógica de negocio
- Repositories: solo acceden a datos

**Open-Closed Principle (OCP):**
- El código es extensible sin modificación
- BaseRepository genérico que otros heredan
- Mixins para funcionalidad compartida (TimestampMixin, SoftDeleteMixin)
- Validadores reutilizables en `validators.py`

**Dependency Inversion Principle (DIP):**
- Las capas dependen de abstracciones
- Services dependen de interfaces de repositories
- Routers dependen de interfaces de services
- Facilita testing con mocks

## 🔐 Sistema RBAC (Role-Based Access Control)

### Roles y Permisos

#### Admin
**Permisos completos del sistema:**
- ✅ Gestionar usuarios (crear, modificar, eliminar, cambiar roles)
- ✅ Gestionar tareas (crear, modificar, eliminar cualquier tarea)
- ✅ Ver todos los recursos del sistema
- ✅ Eliminar usuarios (excepto a sí mismo)

#### Manager
**Gestión de tareas y coordinación:**
- ✅ Crear y asignar tareas a cualquier miembro
- ✅ Ver todas las tareas del sistema
- ✅ Modificar cualquier tarea
- ✅ Eliminar solo las tareas que creó
- ✅ Ver lista de usuarios
- ❌ No puede cambiar roles de usuarios
- ❌ No puede eliminar usuarios

#### Member
**Usuario básico del sistema:**
- ✅ Ver tareas asignadas a él o que creó
- ✅ Cambiar el estado de tareas asignadas a él (pendiente/completado/cancelado)
- ✅ Ver su propio perfil
- ✅ Cambiar su propia contraseña
- ❌ No puede crear nuevas tareas
- ❌ No puede modificar título, descripción o asignación de tareas
- ❌ No puede eliminar tareas
- ❌ No puede ver otros usuarios

### Matriz de Permisos

| Recurso          | Admin | Manager | Member |
|------------------|-------|---------|--------|
| Ver todas tareas | ✅    | ✅      | ❌     |
| Crear tarea      | ✅    | ✅      | ❌     |
| Modificar tarea  | ✅    | ✅      | Solo estado |
| Eliminar tarea   | ✅    | Solo propias | ❌     |
| Ver usuarios     | ✅    | ✅      | Solo propio |
| Crear usuario    | ✅    | ❌      | ❌     |
| Cambiar roles    | ✅    | ❌      | ❌     |
| Eliminar usuario | ✅    | ❌      | ❌     |

## 🚀 Instalación y Configuración

### Prerrequisitos

- Python 3.10 o superior
- PostgreSQL 12 o superior
- pip (gestor de paquetes de Python)

### Pasos de Instalación

1. **Clonar el repositorio**
```bash
git clone https://github.com/tu-usuario/kairo.git
cd kairo
```

2. **Crear entorno virtual**
```bash
python -m venv venv
```

3. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno**
```bash
cp .env.example .env
```

Edita el archivo `.env` con tus configuraciones:
```env
# Base de datos
DATABASE_URL=postgresql://usuario:password@localhost:puerto/kairo_db

# Seguridad JWT (OBLIGATORIO)
SECRET_KEY=tu-clave-secreta-de-64-caracteres-hexadecimales

# Entorno (OBLIGATORIO)
ENVIRONMENT=development  # development o production

# Configuración JWT
ACCESS_TOKEN_EXPIRE_MINUTES=int

# Configuración Argon2
ARGON2_TIME_COST=int
ARGON2_MEMORY_COST=int
ARGON2_PARALLELISM=int

# CORS
BACKEND_CORS_ORIGINS=["dominios"]
```

5. **Crear la base de datos**
```bash
# En PostgreSQL
createdb kairo_db
```

6. **Inicializar la base de datos**
```bash
python -m app.db.init_db
```

Este comando creará:
- ✅ Todas las tablas necesarias
- ✅ Los tres roles predefinidos (admin, manager, member)
- ✅ Un usuario administrador por defecto:
  - Username: `admin`
  - Password: `admin123`
  - ⚠️ **IMPORTANTE**: Cambia esta contraseña inmediatamente

7. **Ejecutar la aplicación**
```bash
uvicorn app.main:app --reload
```

La API estará disponible en `http://localhost:8000`

### Verificar la Instalación
```bash
# Health check
curl http://localhost:8000/health

# Debería devolver:
# {"status":"healthy","service":"Kairo API","version":"1.0.0"}
```

## 📚 Documentación de la API

### Acceso a la Documentación

- **Swagger UI**: http://localhost:8000/docs (interactiva)
- **ReDoc**: http://localhost:8000/redoc (documentación legible)
- **OpenAPI JSON**: http://localhost:8000/api/v1/openapi.json

### Autenticación en Swagger UI

1. Haz login en `POST /api/v1/auth/login` con tus credenciales
2. Copia el `access_token` de la respuesta
3. Haz clic en el botón "Authorize" 🔒 (arriba a la derecha)
4. Pega el token en el campo de texto (solo el token, sin "Bearer")
5. Haz clic en "Authorize" y luego "Close"
6. Ahora puedes usar todos los endpoints protegidos

### Endpoints Principales

#### Autenticación
```http
POST /api/v1/auth/register       # Registrar nuevo usuario
POST /api/v1/auth/login          # Iniciar sesión
```

#### Usuarios
```http
GET    /api/v1/members/me                    # Ver mi perfil
GET    /api/v1/members/{id}                  # Ver usuario por ID
GET    /api/v1/members/                      # Listar usuarios (Admin/Manager)
PATCH  /api/v1/members/{id}                  # Actualizar usuario
DELETE /api/v1/members/{id}                  # Eliminar usuario (Admin)
POST   /api/v1/members/{id}/change-password  # Cambiar contraseña
```

#### Tareas
```http
POST   /api/v1/tasks/               # Crear tarea (Admin/Manager)
GET    /api/v1/tasks/my-tasks       # Ver mis tareas
GET    /api/v1/tasks/{id}           # Ver tarea por ID
GET    /api/v1/tasks/               # Listar tareas (con filtros)
PATCH  /api/v1/tasks/{id}           # Actualizar tarea
DELETE /api/v1/tasks/{id}           # Eliminar tarea
```

## 💡 Ejemplos de Uso

### Registro de Usuario
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe",
    "password": "SecurePass123",
    "full_name": "John Doe",
    "email": "john@example.com",
    "role_id": 3
  }'
```

### Login
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "admin123"
  }'
```

Respuesta:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "admin",
    "full_name": "Administrador del Sistema",
    "role_name": "admin",
    ...
  }
}
```

### Crear Tarea (requiere autenticación)
```bash
curl -X POST "http://localhost:8000/api/v1/tasks/" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Implementar endpoint de reportes",
    "description": "Crear endpoint GET /api/v1/reports con filtros",
    "assigned_to": 2,
    "due_date": "2025-12-31T23:59:59Z"
  }'
```

### Cambiar Contraseña
```bash
curl -X POST "http://localhost:8000/api/v1/members/1/change-password" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "current_password": "admin123",
    "new_password": "NewSecure456",
    "confirm_password": "NewSecure456"
  }'
```

## 🗄️ Modelo de Datos

### Diagrama de Entidades
```
┌──────────────┐
│    Roles     │
├──────────────┤
│ id           │
│ name         │◄────────┐
│ description  │         │
│ created_at   │         │
│ updated_at   │         │
└──────────────┘         │
                         │
                    ┌────┴──────┐
                    │  1:N      │
                    │           │
┌──────────────┐    │    ┌──────▼──────┐
│    Tasks     │    │    │   Members   │
├──────────────┤    │    ├─────────────┤
│ id           │    │    │ id          │
│ title        │    │    │ username    │
│ description  │    │    │ full_name   │
│ status       │    │    │ email       │
│ due_date     │    │    │ phone       │
│ created_by   │────┼────┤ hashed_pwd  │
│ assigned_to  │────┘    │ is_active   │
│ updated_by   │         │ role_id     │
│ created_at   │         │ created_at  │
│ updated_at   │         │ updated_at  │
│ deleted_at   │         │ deleted_at  │
│ deleted_by   │         │ deleted_by  │
└──────────────┘         └─────────────┘
```

### Estados de Tarea

- `pendiente` - Estado inicial de toda tarea
- `completado` - Tarea finalizada exitosamente
- `cancelado` - Tarea cancelada/descartada

### Campos de Auditoría

Todos los modelos incluyen:
- `created_at`: Timestamp de creación
- `updated_at`: Timestamp de última modificación
- `deleted_at`: Timestamp de eliminación (soft delete)
- `deleted_by`: ID del usuario que eliminó el registro

## 🛠️ Stack Tecnológico

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) 0.115.5
- **ORM**: [SQLAlchemy](https://www.sqlalchemy.org/) 2.0.44
- **Base de Datos**: [PostgreSQL](https://www.postgresql.org/) 12+
- **Validación**: [Pydantic](https://docs.pydantic.dev/) 2.10.3
- **Autenticación**: [python-jose](https://python-jose.readthedocs.io/) 3.3.0 (JWT)
- **Hashing**: [argon2-cffi](https://argon2-cffi.readthedocs.io/) 23.1.0
- **Rate Limiting**: [SlowAPI](https://slowapi.readthedocs.io/) 0.1.9
- **Servidor**: [Uvicorn](https://www.uvicorn.org/) 0.32.1

## 📦 Estructura del Proyecto
```
kairo/
├── app/
│   ├── api/                        # Capa de API (Routers + Middleware)
│   │   ├── dependencies.py         # Dependencias de FastAPI (auth, permisos)
│   │   └── routes/                 # Endpoints agrupados por recurso
│   │       ├── auth.py             # Autenticación (register, login)
│   │       ├── members.py          # Gestión de usuarios
│   │       └── tasks.py            # Gestión de tareas
│   │
│   ├── core/                       # Configuración y utilidades
│   │   ├── config.py               # Variables de entorno y settings
│   │   ├── enums.py                # Enums (TaskStatus, RoleType)
│   │   ├── limits.py               # Límites de recursos por rol
│   │   ├── logging_config.py       # Configuración de logging
│   │   ├── rate_limit.py           # Configuración de rate limiting
│   │   ├── security.py             # Funciones de seguridad (JWT, Argon2)
│   │   ├── security_monitoring.py  # Detección de ataques
│   │   └── validators.py           # Validadores reutilizables (XSS, SQL)
│   │
│   ├── db/                         # Configuración de base de datos
│   │   ├── database.py             # Engine, SessionLocal, get_db
│   │   └── init_db.py              # Script de inicialización
│   │
│   ├── middleware/                 # Middleware HTTP
│   │   └── security_headers.py     # Headers de seguridad HTTP
│   │
│   ├── models/                     # Modelos SQLAlchemy
│   │   ├── base.py                 # Base, Mixins (Timestamp, SoftDelete)
│   │   ├── member.py               # Modelo Member
│   │   ├── role.py                 # Modelo Role
│   │   └── task.py                 # Modelo Task
│   │
│   ├── repositories/               # Capa de acceso a datos
│   │   ├── base.py                 # BaseRepository genérico
│   │   ├── member.py               # MemberRepository
│   │   ├── role.py                 # RoleRepository
│   │   └── task.py                 # TaskRepository
│   │
│   ├── schemas/                    # Schemas Pydantic
│   │   ├── member.py               # Schemas de Member
│   │   ├── role.py                 # Schemas de Role
│   │   └── task.py                 # Schemas de Task
│   │
│   ├── services/                   # Capa de lógica de negocio
│   │   ├── auth.py                 # Servicio de autenticación
│   │   ├── member.py               # Servicio de usuarios
│   │   └── task.py                 # Servicio de tareas
│   │
│   └── main.py                     # Punto de entrada de FastAPI
│
├── .env                            # Variables de entorno (no en git)
├── .env.example                    # Plantilla de variables de entorno
├── .gitignore                      # Archivos ignorados por git
├── requirements.txt                # Dependencias del proyecto
└── README.md                       # Este archivo
```

## 🎓 Aprendizajes y Conceptos Aplicados

Este proyecto fue desarrollado como ejercicio de aprendizaje enfocado en:

### Arquitectura y Diseño
- ✅ Principios SOLID (SRP, OCP, DIP)
- ✅ Arquitectura en capas
- ✅ Patrones de diseño (Repository, Factory, Strategy)
- ✅ Separación de responsabilidades

### Seguridad
- ✅ Implementación de OWASP Top 10
- ✅ Autenticación y autorización robustas
- ✅ Criptografía moderna (Argon2, JWT)
- ✅ Prevención de vulnerabilidades comunes
- ✅ Logging y monitoreo de seguridad

### Desarrollo Backend
- ✅ FastAPI avanzado (dependencias, middleware, validación)
- ✅ SQLAlchemy ORM con relaciones complejas
- ✅ Gestión de transacciones y rollbacks
- ✅ Optimización de queries (N+1 prevention)
- ✅ Rate limiting y protección contra abuse

### Mejores Prácticas
- ✅ Código limpio y documentado
- ✅ Manejo de errores consistente
- ✅ Validación estricta de inputs
- ✅ Configuración mediante variables de entorno
- ✅ Soft delete para auditoría

## 📝 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo `LICENSE` para más detalles.

## 👨‍💻 Autor

**Alberto** - Desarrollador Backend

- GitHub: [@Alberto96-star](https://github.com/Alberto96-star)
- Email: info@rodriguezalberto.com

## Agradecimientos

- FastAPI por su excelente framework y documentación
- SQLAlchemy por el ORM
- OWASP por las guías de seguridad
- La comunidad de Python por las herramientas desarrolladas

---

⭐ Si este proyecto te fue útil para aprender, considera darle una estrella en GitHub

**Nota**: Este proyecto fue desarrollado con fines educativos para demostrar comprensión de arquitectura de software, seguridad, y mejores prácticas de desarrollo backend profesional.