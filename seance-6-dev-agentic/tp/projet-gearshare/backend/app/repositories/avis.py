# app/repositories/avis.py
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation


class AvisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_reservation(self, reservation_id: int) -> Avis | None:
        return self.db.scalar(select(Avis).where(Avis.reservation_id == reservation_id))

    def add(self, avis: Avis) -> Avis:
        self.db.add(avis)
        self.db.flush()
        self.db.refresh(avis)
        return avis

    def reputation(self, owner_id: int) -> tuple[float | None, int]:
        """Moyenne et nombre des avis reçus par un prêteur, toutes annonces confondues."""
        moyenne, nombre = self.db.execute(
            select(func.avg(Avis.note), func.count(Avis.id))
            .join(Reservation, Avis.reservation_id == Reservation.id)
            .join(Item, Reservation.item_id == Item.id)
            .where(Item.owner_id == owner_id)
        ).one()
        return (float(moyenne) if moyenne is not None else None), nombre
