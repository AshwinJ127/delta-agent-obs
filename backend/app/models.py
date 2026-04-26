from datetime import datetime, timezone
from sqlalchemy import BigInteger, Boolean, Column, DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.sql import func

class Base(DeclarativeBase):
    pass

class Event(Base):
    __tablename__ = "events"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    run_id = Column(String(36), nullable=False, index=True)
    agent_id = Column(String(255), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)
    sequence_num = Column(Integer, nullable=False)
    payload = Column(JSONB, nullable=False)
    received_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    processed = Column(Boolean, default=False, index=True)

class Run(Base):
    __tablename__ = "runs"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    run_id = Column(String(36), nullable=False, unique=True, index=True)
    agent_id = Column(String(255), nullable=False, index=True)
    agent_version = Column(String(100))
    status = Column(String(50), nullable=False)
    started_at = Column(DateTime(timezone=True))
    ended_at = Column(DateTime(timezone=True))
    duration_ms = Column(Integer)
    total_tokens = Column(Integer, default=0)
    total_tool_calls = Column(Integer, default=0)
    total_llm_calls = Column(Integer, default=0)
    run_metadata = Column("metadata", JSONB, default=dict)
    raw_events = Column(JSONB, default=list)
    features = Column(JSONB, default=dict)
    pathologies = Column(JSONB, default=list)
    baseline_scores = Column(JSONB, nullable=True)
    feature_vector = Column(JSONB, nullable=True)
    drift_score = Column(Float, nullable=True)
    fatigue_data = Column(JSONB, nullable=True)
    conformance_score = Column(Float, nullable=True)
    severity_score = Column(Float, nullable=True)
    severity_tier = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class AgentBaseline(Base):
    __tablename__ = "agent_baselines"
    __table_args__ = (UniqueConstraint("agent_id", "metric", name="uq_agent_baseline"),)

    id = Column(Integer, primary_key=True)
    agent_id = Column(String, nullable=False, index=True)
    metric = Column(String, nullable=False)
    mean = Column(Float, nullable=False)
    stddev = Column(Float, nullable=False)
    sample_count = Column(Integer, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
