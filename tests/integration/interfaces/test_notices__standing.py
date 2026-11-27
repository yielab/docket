"""The standing notices read a fresh home: the endpoint error comes first."""

from __future__ import annotations

from docket.interfaces.cli.commands import notices

SUBJECT = "docket.interfaces.cli.commands.notices"


def test_a_fresh_home_with_isolation_off_reports_the_endpoint_error_first() -> None:
    found = notices.standing()
    assert found[0].level == "error"
    assert found[0].text == "No model endpoint"
    assert all(n.level == "warn" for n in found[1:])
    assert "docket setup sandbox on" in [n.command for n in found]
