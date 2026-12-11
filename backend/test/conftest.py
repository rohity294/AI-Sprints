from typing import Iterator

from backend.repository.db_manager import get_session
from backend.main import app
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

# Importing registers all SQLModel tables before metadata.create_all.
from test.factories import ValidModelData, make_valid_model_data


@pytest.fixture
def valid_model_data() -> ValidModelData:
    return make_valid_model_data()

@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://", # Tells SQLModel to use in-memory SQLite database for testing
        connect_args={"check_same_thread": False}, 
        poolclass=StaticPool # Allows parallel connections to the in-memory SQLite database
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")  
def client_fixture(session: Session):  
    def get_session_override():  
        return session

    app.dependency_overrides[get_session] = get_session_override  

    client = TestClient(app)  
    yield client  
    app.dependency_overrides.clear()