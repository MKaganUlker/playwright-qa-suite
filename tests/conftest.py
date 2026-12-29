import socket
import threading
import time

import pytest
import uvicorn

from demo_app.app import app


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def base_url() -> str:
    """Starts the app under test once per run, on a free local port.

    Overrides pytest-base-url so page.goto("/") works in every test.
    """
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started:
        if time.time() > deadline:
            raise RuntimeError("app under test did not start")
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(autouse=True)
def clean_state(base_url, playwright):
    """Every test starts from an empty app."""
    ctx = playwright.request.new_context(base_url=base_url)
    ctx.post("/api/reset")
    ctx.dispose()
    yield


@pytest.fixture
def api(playwright, base_url):
    ctx = playwright.request.new_context(base_url=base_url)
    yield ctx
    ctx.dispose()
