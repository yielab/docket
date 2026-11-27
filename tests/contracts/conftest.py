"""Fixtures shared by every contract test."""

import contextlib
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager

import pytest
from tests.support.e2e import Service, World
from tests.support.model_server import fake_model

__all__ = ["fake_model", "served"]

Serve = Callable[[World], AbstractContextManager[Service]]


@contextlib.contextmanager
def _serve(w: World) -> Iterator[Service]:
    token_file = w.root / "service.token"
    with w.service() as service:
        w.wait_for(lambda: token_file.read_text(encoding="utf-8").strip(), what="the service token")
        service.token = token_file.read_text(encoding="utf-8").strip()
        yield service


@pytest.fixture(scope="session")
def served() -> Serve:
    """``served(w)``: ``w.service()`` with its token read back after the service wrote it (the
    file exists empty first, so a `Service` built at once can hold no token and every call is a
    401). A contract test starts a service only through this."""
    return _serve
