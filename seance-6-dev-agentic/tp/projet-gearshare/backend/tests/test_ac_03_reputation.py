# tests/test_ac_03_reputation.py
"""US-03 — Voir la réputation d'un prêteur (fiche avis, AC-03.1 à AC-03.5)."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Avis, Item, Reservation, User


def _pret_note(db: Session, item: Item, emprunteur: User, note: int) -> None:
    """Un prêt terminé sur `item`, noté `note` par `emprunteur`."""
    debut = date.today() - timedelta(days=10)
    reservation = Reservation(item_id=item.id, borrower_id=emprunteur.id, statut="terminee",
                              date_debut=debut, date_fin=debut + timedelta(days=3))
    db.add(reservation)
    db.flush()
    db.add(Avis(reservation_id=reservation.id, note=note, commentaire="RAS"))
    db.flush()


@pytest.fixture
def perceuse_alice(db: Session, alice: User) -> Item:
    item = Item(owner_id=alice.id, titre="Perceuse", tarif_jour=Decimal("4"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def alice_notee_4_et_5(db: Session, item_velo: Item, perceuse_alice: Item, bob: User, carol: User):
    """Alice a reçu un 4 (vélo, par Bob) et un 5 (perceuse, par Carol)."""
    _pret_note(db, item_velo, bob, 4)
    _pret_note(db, perceuse_alice, carol, 5)


def _reputation(client: TestClient, item: Item) -> dict:
    owner = client.get(f"/items/{item.id}").json()["owner"]
    return {"note_moyenne": owner["note_moyenne"], "nb_avis": owner["nb_avis"]}


def test_ac_03_1_moyenne_et_nombre_toutes_annonces(
    client: TestClient, item_velo: Item, perceuse_alice: Item, alice_notee_4_et_5
) -> None:
    # La même réputation sur chacune des annonces d'Alice.
    for item in (item_velo, perceuse_alice):
        assert _reputation(client, item) == {"note_moyenne": 4.5, "nb_avis": 2}


def test_ac_03_2_reputation_visible_anonyme(
    client: TestClient, client_carol: TestClient, item_velo: Item, alice_notee_4_et_5
) -> None:
    anonyme = client.get(f"/items/{item_velo.id}")

    assert anonyme.status_code == 200
    assert _reputation(client, item_velo) == _reputation(client_carol, item_velo)


def test_ac_03_3_sans_avis_pas_de_note(client: TestClient, item_velo: Item) -> None:
    assert _reputation(client, item_velo) == {"note_moyenne": None, "nb_avis": 0}


def test_ac_03_4_nom_auteur_absent(
    client: TestClient, item_velo: Item, bob: User, alice_notee_4_et_5
) -> None:
    corps = client.get(f"/items/{item_velo.id}").text

    assert "Bob" not in corps
    assert "bob@esiee.fr" not in corps
    assert "borrower" not in corps


def test_ac_03_5_annonce_inexistante_introuvable(client: TestClient) -> None:
    assert client.get("/items/999999").status_code == 404


def test_la_reputation_ne_melange_pas_les_preteurs(
    client: TestClient, db: Session, bob: User, carol: User, alice_notee_4_et_5
) -> None:
    # Hors critères : les avis d'Alice ne comptent pas pour Bob.
    tente_bob = Item(owner_id=bob.id, titre="Tente", tarif_jour=Decimal("6"))
    db.add(tente_bob)
    db.flush()
    _pret_note(db, tente_bob, carol, 2)

    assert _reputation(client, tente_bob) == {"note_moyenne": 2.0, "nb_avis": 1}
