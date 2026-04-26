import pytest
from sqlalchemy.exc import IntegrityError
from app.models import AgentBaseline

def test_create_and_read_baseline(db):
    b = AgentBaseline(agent_id="a1", metric="duration_ms", mean=1000.0, stddev=200.0, sample_count=50)
    db.add(b)
    db.commit()
    loaded = db.query(AgentBaseline).filter_by(agent_id="a1", metric="duration_ms").first()
    assert loaded.mean == 1000.0
    assert loaded.sample_count == 50

def test_unique_constraint(db):
    db.add(AgentBaseline(agent_id="a1", metric="retry_rate", mean=0.1, stddev=0.05, sample_count=20))
    db.commit()
    db.add(AgentBaseline(agent_id="a1", metric="retry_rate", mean=0.2, stddev=0.05, sample_count=20))
    with pytest.raises(IntegrityError):
        db.commit()
