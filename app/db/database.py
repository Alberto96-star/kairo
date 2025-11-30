from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from app.core.config import settings


# Creamos el engine de SQLAlchemy
# El engine es el punto de entrada a la base de datos y maneja el connection pooling
engine = create_engine(
    str(settings.DATABASE_URL),
    # QueuePool mantiene un pool de conexiones reutilizables
    # Esto es mucho más eficiente que crear una nueva conexión para cada query
    poolclass=QueuePool,
    # pool_size: número de conexiones que mantiene abiertas permanentemente
    pool_size=5,
    # max_overflow: conexiones adicionales que puede crear si el pool se agota
    # Total máximo de conexiones = pool_size + max_overflow
    max_overflow=10,
    # pool_pre_ping: verifica que la conexión esté viva antes de usarla
    # Esto previene errores cuando la base de datos cierra conexiones idle
    pool_pre_ping=True,
    # echo: cuando está en True, SQLAlchemy imprime todos los SQL que ejecuta
    # Útil para debug pero nunca lo actives en producción
    echo=False,
)


# Configuramos el SessionLocal
# Session es el objeto que usamos para hacer queries a la base de datos
# expire_on_commit=False significa que los objetos siguen accesibles después de commit
# Esto es útil porque a veces necesitamos acceder a los objetos después de guardarlos
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)


def get_db() -> Session:
    """
    Generador que proporciona una sesión de base de datos.

    Esta función es una dependencia de FastAPI que se usa en todos los endpoints.
    El patrón try/finally garantiza que la sesión siempre se cierre,
    incluso si ocurre una excepción durante el procesamiento de la request.

    Uso en un endpoint:
        @router.get("/items")
        def get_items(db: Session = Depends(get_db)):
            # Usa db aquí
            pass

    La sesión se cierra automáticamente al terminar la request, liberando
    la conexión de vuelta al pool para que otra request pueda usarla.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Event listener para habilitar foreign keys en SQLite (solo útil para tests)
# PostgreSQL siempre tiene foreign keys habilitadas por defecto
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    """
    Event listener que se ejecuta cada vez que se crea una conexión nueva.

    En SQLite, las foreign keys están deshabilitadas por defecto por razones
    de compatibilidad. Este listener las habilita explícitamente.

    Este listener no tiene efecto en PostgreSQL, así que es seguro dejarlo.
    Es útil si decides usar SQLite para tests rápidos en el futuro.
    """
    if 'sqlite' in str(settings.DATABASE_URL):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
