"""``kernel.ids`` -- the shape of each minted id, which callers and stored data match on."""

from __future__ import annotations

import re
import uuid

from docket.kernel.ids import (
    new_id,
    new_short_id,
    new_uuid,
    parse_step_session_key,
    step_session_key,
)

SUBJECT = "docket.kernel.ids"

_UUID4 = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"


def test_new_id_is_the_prefix_and_a_uuid4() -> None:
    assert re.fullmatch(rf"apr-{_UUID4}", new_id("apr"))


def test_new_short_id_is_the_prefix_and_twelve_hex_chars() -> None:
    assert re.fullmatch(r"q-[0-9a-f]{12}", new_short_id("q"))
    assert re.fullmatch(r"docket-sbx-[0-9a-f]{12}", new_short_id("docket-sbx"))


def test_new_uuid_is_a_bare_uuid4() -> None:
    assert uuid.UUID(new_uuid()).version == 4


def test_ids_do_not_repeat() -> None:
    assert len({new_id("task") for _ in range(500)}) == 500


def test_a_step_session_key_names_its_project_and_task_back() -> None:
    key = step_session_key("a:b-lead", "my:app", "task-1", "step 2")
    assert parse_step_session_key(key) == ("my:app", "task-1")


def test_a_key_that_is_not_a_step_key_names_no_task() -> None:
    assert parse_step_session_key("agent:demo-lead:demo") is None
    assert parse_step_session_key("telegram:chat:1") is None
