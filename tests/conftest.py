from __future__ import annotations

import importlib
import sys
from pathlib import Path


def _clear_app_modules() -> None:
    for name in list(sys.modules.keys()):
        if name == "app" or name.startswith("app."):
            sys.modules.pop(name, None)


def load_ticket_service_app():
    root = Path(__file__).resolve().parents[1]
    root_dir = str(root)
    service_dir = str(root / "ticket-service")
    _clear_app_modules()
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    if service_dir not in sys.path:
        sys.path.insert(0, service_dir)
    module = importlib.import_module("app.main")
    return module.app


def load_automation_service_app():
    root = Path(__file__).resolve().parents[1]
    root_dir = str(root)
    service_dir = str(root / "automation-service")
    _clear_app_modules()
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    if service_dir not in sys.path:
        sys.path.insert(0, service_dir)
    module = importlib.import_module("app.main")
    return module.app
