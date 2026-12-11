# app/models/avis.py
from datetime import datetime

from sqlalchemy import (
    BigInteger, CheckConstraint, DateTime, ForeignKey, SmallInteger, String, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Avis(Base):
    """Avis de l'emprunteur sur un prêt terminé. Un seul par réservation, définitif."""
    __tablename__ = "avis"
    __table_args__ = (
        UniqueConstraint("reservation_id", name="uq_avis_reservation"),
        CheckConstraint("note BETWEEN 1 AND 5", name="note_entre_1_et_5"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    reservation_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("reservations.id", name="fk_avis_reservation"), nullable=False
    )
    note: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    reservation: Mapped["Reservation"] = relationship(back_populates="avis")
