# tests/test_avis_contraintes.py
"""Les garde-fous en base de la table avis (étape 2 du plan)."""
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Avis, Reservation


def _inserer(db: Session, reservation: Reservation, note: int) -> None:
    db.add(Avis(reservation_id=reservation.id, note=note))
    db.flush()


def test_contrainte_unique_un_avis_par_reservation(
    db: Session, reservation_bob_en_cours: Reservation
) -> None:
    _inserer(db, reservation_bob_en_cours, 4)

    with pytest.raises(IntegrityError, match="uq_avis_reservation"):
        _inserer(db, reservation_bob_en_cours, 5)


@pytest.mark.parametrize("note", [0, 6])
def test_contrainte_check_note_hors_bornes(
    db: Session, reservation_bob_en_cours: Reservation, note: int
) -> None:
    with pytest.raises(IntegrityError, match="note_entre_1_et_5"):
        _inserer(db, reservation_bob_en_cours, note)
