"""Stip as a mountable package inside the shared host."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from itsdangerous import URLSafeTimedSerializer

from .conftest import sign_in


def host_app() -> FastAPI:
    import stip

    @asynccontextmanager
    async def lifespan(_):
        stip.startup()
        yield
        stip.shutdown()

    app = FastAPI(lifespan=lifespan)
    other = APIRouter(prefix="/cull")

    @other.get("/healthz")
    def cull_health():
        return {"product": "cull"}

    app.include_router(other)
    app.include_router(stip.router)
    return app


def test_every_route_is_under_stip():
    import stip

    app = FastAPI()
    app.include_router(stip.router)
    paths = set(app.openapi()["paths"])
    assert paths and all(p.startswith("/stip/") for p in paths), sorted(p for p in paths if not p.startswith("/stip/"))
    assert "/stip/stripe/webhook" in paths and "/stip/inbound/{provider}" in paths and "/stip/healthz" in paths


def test_mounts_beside_another_product(env):
    with TestClient(host_app(), base_url="https://testserver") as c:
        assert c.get("/cull/healthz").json() == {"product": "cull"}
        assert c.get("/stip/healthz").json()["product"] == "stip"
        sign_in(c, env, "dana@appraisals.example")
        assert c.get("/stip/me").status_code == 200


def test_retention_is_a_plain_callable(env):
    import stip

    with TestClient(host_app()):
        pass
    assert stip.jobs.run_retention() == {"requests": 0, "inbound": 0}


def test_another_product_cookie_signed_with_the_shared_secret_is_rejected(client, env):
    sign_in(client, env, "dana@appraisals.example")
    client.cookies.clear()
    # What a sibling product would mint with the same SESSION_SECRET and its own salt.
    forged = URLSafeTimedSerializer("test-secret-key-0123456789abcdef0123456789", salt="cull:session").dumps({"u": 1, "v": 1})
    client.cookies.set("stip_session", forged)
    assert client.get("/stip/me").status_code == 401
    unsalted = URLSafeTimedSerializer("test-secret-key-0123456789abcdef0123456789", salt="session").dumps({"u": 1, "v": 1})
    client.cookies.set("stip_session", unsalted)
    assert client.get("/stip/me").status_code == 401
