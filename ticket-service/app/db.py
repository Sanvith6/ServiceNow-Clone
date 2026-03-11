from __future__ import annotations

from threading import Lock

from shared.constants import TICKET_PREFIX

_tickets: dict[str, dict] = {}
_counter = 100
_lock = Lock()


def list_tickets() -> list[dict]:
    return list(_tickets.values())


def get_ticket(ticket_id: str) -> dict | None:
    return _tickets.get(ticket_id)


def create_ticket(data: dict) -> dict:
    global _counter
    with _lock:
        _counter += 1
        ticket_id = f"{TICKET_PREFIX}{_counter}"
        ticket = {"ticket_id": ticket_id, **data}
        _tickets[ticket_id] = ticket
    return ticket


def update_ticket(ticket_id: str, updates: dict) -> dict | None:
    with _lock:
        existing = _tickets.get(ticket_id)
        if not existing:
            return None
        existing.update(updates)
        _tickets[ticket_id] = existing
        return existing
