# tests/test_reservations.py
"""Comportement fonctionnel des réservations (droits d'accès : test_autorisations.py)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item


def _creneau(item_id: int, debut: str = "2027-09-01", fin: str = "2027-09-05") -> dict:
    return {"item_id": item_id, "date_debut": debut, "date_fin": fin}


# ---------- CRÉATION ----------

def test_creer_reservation_renvoie_201_et_statut_active(
    client_bob: TestClient, item_velo: Item
) -> None:
    response = client_bob.post("/reservations", json=_creneau(item_velo.id))

    assert response.status_code == 201
    corps = response.json()
    assert corps["statut"] == "active"
    assert client_bob.get(f"/reservations/{corps['id']}").json() == corps


def test_creer_reservation_dates_inversees_renvoie_422(
    client_bob: TestClient, item_velo: Item
) -> None:
    response = client_bob.post("/reservations", json=_creneau(item_velo.id, "2027-09-05", "2027-09-01"))

    assert response.status_code == 422


@pytest.mark.parametrize("item_id", [0, -1])
def test_creer_reservation_item_id_invalide_renvoie_422(client_bob: TestClient, item_id: int) -> None:
    assert client_bob.post("/reservations", json=_creneau(item_id)).status_code == 422


def test_creer_reservation_item_absent_renvoie_404(client_bob: TestClient) -> None:
    assert client_bob.post("/reservations", json=_creneau(999999)).status_code == 404


def test_creer_reservation_item_indisponible_renvoie_409(
    client_bob: TestClient, db: Session, item_velo: Item
) -> None:
    item_velo.disponible = False
    db.flush()

    assert client_bob.post("/reservations", json=_creneau(item_velo.id)).status_code == 409


def test_creneau_qui_chevauche_renvoie_409(
    client_carol: TestClient, item_velo: Item, reservation_bob: dict
) -> None:
    response = client_carol.post("/reservations", json=_creneau(item_velo.id, "2027-09-03", "2027-09-07"))

    assert response.status_code == 409


# ---------- LISTAGE ----------

def test_lister_avec_filtre_item_id(
    client_bob: TestClient, client_alice: TestClient, item_velo: Item
) -> None:
    perceuse = client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 4.0}).json()
    client_bob.post("/reservations", json=_creneau(item_velo.id))
    client_bob.post("/reservations", json=_creneau(perceuse["id"], "2027-10-01", "2027-10-05"))

    response = client_bob.get("/reservations", params={"item_id": item_velo.id})

    assert [r["item_id"] for r in response.json()] == [item_velo.id]


# ---------- ANNULATION ----------

ANNULER = {"statut": "annulee"}


def test_annuler_deux_fois_renvoie_409(client_bob: TestClient, reservation_bob: dict) -> None:
    client_bob.patch(f"/reservations/{reservation_bob['id']}", json=ANNULER)

    response = client_bob.patch(f"/reservations/{reservation_bob['id']}", json=ANNULER)

    assert response.status_code == 409


def test_annuler_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    assert client_bob.patch("/reservations/999999", json=ANNULER).status_code == 404


def test_statut_autre_que_annulee_renvoie_422(client_bob: TestClient, reservation_bob: dict) -> None:
    response = client_bob.patch(f"/reservations/{reservation_bob['id']}", json={"statut": "terminee"})

    assert response.status_code == 422


def test_get_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    assert client_bob.get("/reservations/999999").status_code == 404
