import queue
import threading
import time
from typing import Any, Dict, List

import httpx


class Emitter:
    def __init__(self, endpoint: str, flush_interval: float = 1.0, max_batch_size: int = 50):
        self._endpoint = endpoint
        self._flush_interval = flush_interval
        self._max_batch_size = max_batch_size
        self._queue: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def emit(self, event: Dict[str, Any]) -> None:
        self._queue.put_nowait(event)

    def flush(self) -> None:
        self._stop.set()
        self._thread.join(timeout=10.0)

    def _run(self) -> None:
        while not self._stop.is_set():
            batch = self._drain()
            if batch:
                self._send_with_retry(batch)
            self._stop.wait(timeout=self._flush_interval)
        # Final flush
        batch = self._drain()
        if batch:
            self._send_with_retry(batch)

    def _drain(self) -> List[Dict[str, Any]]:
        batch = []
        try:
            while len(batch) < self._max_batch_size:
                batch.append(self._queue.get_nowait())
        except queue.Empty:
            pass
        return batch

    def _send_with_retry(self, batch: List[Dict[str, Any]], max_retries: int = 3) -> None:
        for attempt in range(max_retries):
            try:
                with httpx.Client(timeout=5.0) as client:
                    resp = client.post(self._endpoint, json={"events": batch})
                    resp.raise_for_status()
                    return
            except Exception:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
