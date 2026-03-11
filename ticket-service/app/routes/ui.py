from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["ui"])


@router.get("/", response_class=HTMLResponse)
@router.get("/ui", response_class=HTMLResponse)
def ui_home() -> str:
    html_path = Path(__file__).resolve().parents[1] / "static" / "index.html"
    return html_path.read_text(encoding="utf-8")
