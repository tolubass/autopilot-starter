"""A small read-only dashboard API.

    GET /health            service status and version
    GET /queue             the approval queue (optional ?state=pending|approved|rejected)
    GET /tracker/summary   how many jobs are in each status

There are deliberately NO write endpoints: approving or rejecting a job is a decision a person makes at the command line, not something a web request can do.
Start it with:  python -m autopilot serve   (binds to 127.0.0.1 only; do not expose it to the internet)
"""
from autopilot import __version__
from autopilot.agents.approval import ApprovalQueue
from autopilot.agents.approval.queue import STATES
from autopilot.agents.tracking import Tracker
from autopilot.core.config import Settings


def create_app(settings: Settings | None = None):
    try:
        from fastapi import FastAPI, HTTPException
    except ImportError as exc:
        raise ImportError('the API needs FastAPI: pip install "autopilot-starter[api]"') from exc
    settings = settings or Settings.from_env()
    app = FastAPI(title="autopilot-starter (read only)", version=__version__)

    @app.get("/health")
    def health():
        return {"status": "ok", "version": __version__}

    @app.get("/queue")
    def queue(state: str | None = None):
        if state is not None and state not in STATES:
            raise HTTPException(status_code=422, detail=f"state must be one of {list(STATES)}")
        return [{"key": k, **v} for k, v in ApprovalQueue(settings.queue_path).items(state)]

    @app.get("/tracker/summary")
    def tracker_summary():
        with Tracker(settings.tracker_path) as t:
            return t.counts()

    return app
