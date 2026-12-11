# tests/test_ac_01_cloture.py
"""US-01 — Clôturer un prêt (fiche avis, AC-01.1 à AC-01.8)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Reservation


def _cloturer(client: TestClient, reservation_id: int):
    return client.post(f"/reservations/{reservation_id}/cloture")


def _statut(db: Session, reservation_id: int) -> str:
    # get_db de test ne valide pas : on pousse les écritures, puis on relit la base.
    db.flush()
    reservation = db.get(Reservation, reservation_id)
    db.refresh(reservation)
    return reservation.statut


def test_ac_01_1_proprietaire_cloture_pret_actif(
    client_alice: TestClient, db: Session, reservation_bob_en_cours: Reservation
) -> None:
    response = _cloturer(client_alice, reservation_bob_en_cours.id)

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"
    assert _statut(db, reservation_bob_en_cours.id) == "terminee"


def test_ac_01_2_cloture_avant_date_de_fin_acceptee(
    client_alice: TestClient, reservation_bob_en_cours: Reservation
) -> None:
    # La fixture se termine dans 3 jours : la clôture est faite avant la date de fin.
    response = _cloturer(client_alice, reservation_bob_en_cours.id)

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"


def test_ac_01_3_anonyme_ne_peut_pas_cloturer(
    client: TestClient, db: Session, reservation_bob_en_cours: Reservation
) -> None:
    response = _cloturer(client, reservation_bob_en_cours.id)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert _statut(db, reservation_bob_en_cours.id) == "active"


def test_ac_01_4_emprunteur_ne_peut_pas_cloturer(
    client_bob: TestClient, db: Session, reservation_bob_en_cours: Reservation
) -> None:
    response = _cloturer(client_bob, reservation_bob_en_cours.id)

    assert response.status_code == 403
    assert _statut(db, reservation_bob_en_cours.id) == "active"


def test_ac_01_5_tiers_ne_peut_pas_cloturer(
    client_carol: TestClient, db: Session, reservation_bob_en_cours: Reservation
) -> None:
    response = _cloturer(client_carol, reservation_bob_en_cours.id)

    assert response.status_code == 403
    assert _statut(db, reservation_bob_en_cours.id) == "active"


@pytest.mark.parametrize("statut", ["annulee", "terminee"])
def test_ac_01_6_reservation_annulee_ou_terminee_non_cloturable(
    client_alice: TestClient, db: Session, reservation_bob_en_cours: Reservation, statut: str
) -> None:
    reservation_bob_en_cours.statut = statut
    db.flush()

    response = _cloturer(client_alice, reservation_bob_en_cours.id)

    assert response.status_code == 409
    assert _statut(db, reservation_bob_en_cours.id) == statut


def test_ac_01_7_reservation_inexistante_introuvable(client_alice: TestClient) -> None:
    assert _cloturer(client_alice, 999999).status_code == 404


def test_ac_01_8_pret_pas_commence_non_cloturable(
    client_alice: TestClient, db: Session, reservation_bob: dict
) -> None:
    # reservation_bob commence en septembre 2027 : le prêt n'a pas commencé.
    response = _cloturer(client_alice, reservation_bob["id"])

    assert response.status_code == 409
    assert _statut(db, reservation_bob["id"]) == "active"
