import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from config import settings

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_URL = settings.DATABASE_URL
if DATABASE_URL.startswith("sqlite"):
    # Ensure usage of absolute path for sqlite if relative path logic is needed, 
    # or just rely on the env var if it's already correct. 
    # For now, let's trust the env var or construct it if it's just a filename.
    if "///" not in DATABASE_URL:
         DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'synapse.db')}"


engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
