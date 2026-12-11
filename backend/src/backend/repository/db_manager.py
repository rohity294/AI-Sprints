import os
from backend.config import Config
from sqlmodel import SQLModel, Session, create_engine

connect_args={"check_same_thread": False}

engine = create_engine(Config.DATABASE_URL, echo=False, connect_args=connect_args)

def create_db_and_tables() -> None:
    """Creates the database and tables."""
    # SQLModel.metadata.drop_all()
    SQLModel.metadata.create_all(engine)

def get_session():
    """Yields a new database session."""
    with Session(engine, autoflush=False, autocommit=False) as session:
        yield session