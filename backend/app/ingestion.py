from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session
from .db import get_db
from .models import Event

router = APIRouter()

class IngestRequest(BaseModel):
    events: List[Dict[str, Any]]

    @field_validator("events")
    @classmethod
    def must_be_nonempty(cls, v):
        if not v:
            raise ValueError("events list must not be empty")
        return v

@router.post("/ingest/events")
def ingest_events(request: IngestRequest, db: Session = Depends(get_db)):
    rows = [Event(run_id=e["run_id"], agent_id=e["agent_id"],
                  event_type=e["event_type"], sequence_num=e["sequence_num"], payload=e)
            for e in request.events]
    db.add_all(rows)
    db.commit()
    return {"accepted": len(rows)}
