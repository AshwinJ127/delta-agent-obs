from app.db import engine
from sqlalchemy import text

def test_database_is_reachable():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
