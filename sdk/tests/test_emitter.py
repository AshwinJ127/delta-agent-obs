import time
import respx
import httpx
import pytest
from agent_obs.emitter import Emitter


@respx.mock
def test_emitter_sends_events_to_endpoint():
    route = respx.post("http://localhost:8000/ingest/events").mock(
        return_value=httpx.Response(200, json={"accepted": 1})
    )
    emitter = Emitter(endpoint="http://localhost:8000/ingest/events", flush_interval=0.05)
    emitter.emit({"event_type": "run_start", "run_id": "r1"})
    time.sleep(0.2)
    emitter.flush()
    assert route.called


@respx.mock
def test_emitter_batches_multiple_events():
    route = respx.post("http://localhost:8000/ingest/events").mock(
        return_value=httpx.Response(200, json={"accepted": 3})
    )
    emitter = Emitter(endpoint="http://localhost:8000/ingest/events", flush_interval=0.05)
    for i in range(3):
        emitter.emit({"event_type": "tool_call", "run_id": "r1", "seq": i})
    time.sleep(0.2)
    emitter.flush()
    total_calls = route.call_count
    assert total_calls >= 1


@respx.mock
def test_emitter_retries_on_server_error():
    call_count = {"n": 0}
    def flaky(request):
        call_count["n"] += 1
        if call_count["n"] < 2:
            return httpx.Response(500)
        return httpx.Response(200, json={"accepted": 1})

    respx.post("http://localhost:8000/ingest/events").mock(side_effect=flaky)
    emitter = Emitter(endpoint="http://localhost:8000/ingest/events", flush_interval=0.05)
    emitter.emit({"event_type": "run_start", "run_id": "r1"})
    time.sleep(1.0)
    emitter.flush()
    assert call_count["n"] >= 2


@respx.mock
def test_emitter_flushes_remaining_on_stop():
    route = respx.post("http://localhost:8000/ingest/events").mock(
        return_value=httpx.Response(200, json={"accepted": 1})
    )
    emitter = Emitter(endpoint="http://localhost:8000/ingest/events", flush_interval=60.0)
    emitter.emit({"event_type": "run_end", "run_id": "r1"})
    emitter.flush()  # Should send even though flush_interval is 60s
    assert route.called
