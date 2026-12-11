# app/main.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AccesRefuse,
    ConflitReservation,
    DomainError,
    EmailDejaUtilise,
    RessourceIntrouvable,
)
from app.routers import auth, items, reservations

app = FastAPI(title="GearShare API", version="0.1.0")

# --- Traduction des exceptions métier en réponses HTTP ---
STATUS_PAR_EXCEPTION: dict[type[DomainError], int] = {
    RessourceIntrouvable: 404,
    ConflitReservation: 409,
    EmailDejaUtilise: 409,
    AccesRefuse: 403,
}


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    status_code = STATUS_PAR_EXCEPTION.get(type(exc), 400)  # 400 si absente de la table
    return JSONResponse(status_code=status_code, content={"detail": exc.message})


# --- Routers ---
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(auth.router)


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    return {"status": "ok"}