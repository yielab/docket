"""A fake Linear, a fake docket and a poller wired to both."""

from __future__ import annotations

from pathlib import Path

from docket_linear.config import Config
from docket_linear.docket_api import DocketClient
from docket_linear.linear import LinearClient
from docket_linear.poll import Poller
from docket_linear.state import State
from tests.support.docket_fake import FakeDocket
from tests.support.linear_fake import FakeLinear

LISTED = "user-listed"
STRANGER = "user-stranger"


class Rig:
    """A fake Linear, a fake docket and a poller wired to both."""

    def __init__(
        self, tmp_path: Path, linear: FakeLinear, docket: FakeDocket, privacy: str
    ) -> None:
        self.linear = linear
        self.docket = docket
        self.state_path = tmp_path / "state.json"
        self.config = Config(
            trigger_label="docket",
            listed_users=frozenset({LISTED}),
            privacy=privacy,
            poll_seconds=30,
            state_file=self.state_path,
            teams={"ENG": "pod-a"},
            linear_url=linear.url,
            linear_key=linear.key,
            docket_url=docket.url,
            docket_token=docket.token,
        )

    def poller(self, state: State | None = None) -> Poller:
        return Poller(
            self.config,
            LinearClient(self.config.linear_url, self.config.linear_key),
            DocketClient(self.config.docket_url, self.config.docket_token),
            state or State.load(self.state_path),
        )

    def poll(self) -> list[str]:
        return self.poller().poll_once()
