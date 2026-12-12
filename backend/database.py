from config import settings

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

# Import models so they register themselves with the Base before table creation
from models import Job  # noqa: F401

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={}
    if settings.DEBUG
    else {"timeout": 5},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables that haven't been created yet."""
    Base.metadata.create_all(bind=engine)
