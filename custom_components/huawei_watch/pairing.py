"""The pairing desk: requests of watches waiting for a code to be typed in Home Assistant."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
import secrets
import time

REQUEST_LIFE = 300.0
TYPED_LIFE = 900.0
APPROVED_LIFE = 600.0
FLOW_LIFE = 900.0
MAX_REQUESTS = 5


class DeskClosed(Exception):
    """No dialog of ours is open."""


class DeskFull(Exception):
    """Five requests wait and all their codes were typed."""


@dataclass
class PairRequest:
    """One watch asking to be paired."""

    # The secrets stay out of the repr, and so out of any log.
    token: str = field(repr=False)
    code: str = field(repr=False)
    name: str
    model: str
    expires: float
    flow_id: str | None = None
    key: str | None = field(default=None, repr=False)

    @property
    def typed(self) -> bool:
        """The code was typed in a dialog."""
        return self.flow_id is not None

    @property
    def approved(self) -> bool:
        """The dialog is finished and the key is ready."""
        return self.key is not None


class PairingDesk:
    """Holds the open requests. The clock is a parameter so that tests need not wait."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._requests: dict[str, PairRequest] = {}
        self._flows: dict[str, float] = {}

    def stamp(self, flow_id: str) -> None:
        """A dialog was opened or advanced just now."""
        self._flows[flow_id] = self._clock()

    def release(self, flow_id: str) -> None:
        """A dialog is gone: its request goes back to waiting, five minutes from now."""
        self._flows.pop(flow_id, None)
        for request in self._requests.values():
            if request.flow_id == flow_id and not request.approved:
                request.flow_id = None
                request.expires = self._clock() + REQUEST_LIFE

    def is_open(self) -> bool:
        """A dialog of ours was opened or advanced in the last 15 minutes."""
        now = self._clock()
        self._flows = {k: t for k, t in self._flows.items() if now - t < FLOW_LIFE}
        return bool(self._flows)

    def _tidy(self) -> None:
        """Forget what expired; with the desk closed, also everything not approved."""
        now = self._clock()
        is_open = self.is_open()
        self._requests = {
            token: request
            for token, request in self._requests.items()
            if request.expires > now and (is_open or request.approved)
        }

    def create(self, name: str, model: str) -> PairRequest:
        """Make a request for a watch."""
        self._tidy()
        if not self.is_open():
            raise DeskClosed
        waiting = [r for r in self._requests.values() if not r.approved]
        if len(waiting) >= MAX_REQUESTS:
            untyped = [r for r in waiting if not r.typed]
            if not untyped:
                raise DeskFull
            del self._requests[untyped[0].token]
        codes = {r.code for r in self._requests.values()}
        code = f"{secrets.randbelow(10**6):06d}"
        while code in codes:
            code = f"{secrets.randbelow(10**6):06d}"
        request = PairRequest(
            token=secrets.token_hex(32),
            code=code,
            name=name,
            model=model,
            expires=self._clock() + REQUEST_LIFE,
        )
        self._requests[request.token] = request
        return request

    def get(self, token: str) -> PairRequest | None:
        """The request of a token, or None when unknown, expired or the desk is closed."""
        self._tidy()
        return self._requests.get(token)

    def claim(self, code: str, flow_id: str) -> PairRequest | None:
        """A dialog types a code: its request is now bound to that dialog."""
        self._tidy()
        for request in self._requests.values():
            if request.code != code or request.approved:
                continue
            if request.flow_id not in (None, flow_id):
                return None
            request.flow_id = flow_id
            request.expires = self._clock() + TYPED_LIFE
            return request
        return None

    def approve(self, request: PairRequest, key: str) -> None:
        """The dialog is finished: the key waits for the watch for ten minutes."""
        request.key = key
        request.expires = self._clock() + APPROVED_LIFE

    def drop_key(self, key: str) -> None:
        """The watch has used its key, so the request has done its work."""
        self._requests = {
            token: request
            for token, request in self._requests.items()
            if request.key != key
        }
