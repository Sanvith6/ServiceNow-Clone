from fastapi import FastAPI

from app.routes.approvals import router as approvals_router
from app.routes.callbacks import router as callbacks_router
from app.routes.tickets import router as tickets_router
from app.routes.ui import router as ui_router

app = FastAPI(title="Ticket Service", version="1.0.0")
app.include_router(ui_router)
app.include_router(tickets_router)
app.include_router(approvals_router)
app.include_router(callbacks_router)
