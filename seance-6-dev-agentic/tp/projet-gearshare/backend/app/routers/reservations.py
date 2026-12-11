# app/routers/reservations.py
from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CurrentUser, DbSession, get_current_user
from app.schemas.avis import AvisCreate, AvisRead
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate
from app.services.avis import AvisService
from app.services.reservation import ReservationService


router = APIRouter(
    prefix="/reservations",
    tags=["reservations"],
    dependencies=[Depends(get_current_user)],  # toutes les routes exigent un jeton valide
)


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(payload: ReservationCreate, db: DbSession, current_user: CurrentUser):
    return ReservationService(db).create(payload, borrower_id=current_user.id)


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    db: DbSession,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    item_id: int | None = Query(default=None, ge=1),
):
    return ReservationService(db).list(skip=skip, limit=limit, item_id=item_id)


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(db: DbSession, reservation_id: int = Path(ge=1)):
    return ReservationService(db).get_or_404(reservation_id)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def patch_reservation(payload: ReservationUpdate, db: DbSession, current_user: CurrentUser,
                      reservation_id: int = Path(ge=1)):
    # le schéma n'autorise que "annulee" : toute autre valeur donne un 422
    return ReservationService(db).cancel(reservation_id, current_user_id=current_user.id)


@router.post("/{reservation_id}/cloture", response_model=ReservationRead)
def cloturer_reservation(db: DbSession, current_user: CurrentUser,
                         reservation_id: int = Path(ge=1)):
    return ReservationService(db).cloturer(reservation_id, current_user_id=current_user.id)


@router.post("/{reservation_id}/avis", response_model=AvisRead, status_code=201)
def creer_avis(payload: AvisCreate, db: DbSession, current_user: CurrentUser,
               reservation_id: int = Path(ge=1)):
    return AvisService(db).creer(reservation_id, payload, current_user_id=current_user.id)
