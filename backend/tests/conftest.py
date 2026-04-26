import pytest
from sqlalchemy import text
from app.db import SessionLocal

@pytest.fixture
def db():
    session = SessionLocal()
    session.execute(text("DELETE FROM agent_baselines"))
    session.commit()
    try:
        yield session
    finally:
        session.close()
