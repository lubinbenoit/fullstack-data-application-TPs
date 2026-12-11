# tests/test_autorisations.py
"""La matrice d'autorisation, ligne par ligne : anonyme / propriétaire / autre utilisateur.

| Route                                  | Règle                                            |
|----------------------------------------|--------------------------------------------------|
| GET /items, GET /items/{id}            | Publiques                                        |
| POST /items                            | Authentifié ; propriétaire = jeton               |
| PUT, PATCH, DELETE /items/{id}         | Authentifié et propriétaire                      |
| POST /reservations                     | Authentifié ; emprunteur = jeton ; pas son item  |
| GET /reservations, GET /reservations/1 | Authentifié                                      |
| PATCH /reservations/{id} (annulation)  | Emprunteur ou propriétaire de l'item             |
| GET /auth/me                           | Authentifié                                      |
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Item, Reservation, User


def assert_401(response) -> None:
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


# Les trois routes de modification d'un item : (méthode, corps, code de succès)
MODIFICATIONS_ITEM = [
    pytest.param("PUT", {"titre": "Vélo pliant", "tarif_jour": 10.0}, 200, id="PUT"),
    pytest.param("PATCH", {"tarif_jour": 1.0}, 200, id="PATCH"),
    pytest.param("DELETE", None, 204, id="DELETE"),
]


# ---------- GET /items, GET /items/{id} : publiques ----------

@pytest.mark.parametrize("qui", ["client", "client_alice", "client_bob"])
def test_lister_items_est_public(request, qui: str, item_velo: Item) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = client.get("/items")

    assert response.status_code == 200
    assert [i["id"] for i in response.json()] == [item_velo.id]


@pytest.mark.parametrize("qui", ["client", "client_alice", "client_bob"])
def test_consulter_item_est_public(request, qui: str, item_velo: Item) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = client.get(f"/items/{item_velo.id}")

    assert response.status_code == 200
    assert response.json()["owner"]["display_name"] == "Alice"


# ---------- POST /items ----------

def test_anonyme_ne_peut_pas_creer_item(client: TestClient, db: Session) -> None:
    response = client.post("/items", json={"titre": "Vélo", "tarif_jour": 8.5})

    assert_401(response)
    assert db.scalars(select(Item)).all() == []


def test_alice_cree_un_item_qui_lui_appartient(client_alice: TestClient, alice: User) -> None:
    response = client_alice.post("/items", json={"titre": "Vélo", "tarif_jour": 8.5})

    assert response.status_code == 201
    assert response.json()["owner"]["id"] == alice.id


def test_bob_cree_un_item_qui_lui_appartient(client_bob: TestClient, bob: User) -> None:
    response = client_bob.post("/items", json={"titre": "Perceuse", "tarif_jour": 4.0})

    assert response.status_code == 201
    assert response.json()["owner"]["id"] == bob.id


def test_owner_id_dans_le_corps_ne_permet_pas_d_usurper(
    client_alice: TestClient, db: Session, bob: User
) -> None:
    # Alice tente de publier au nom de Bob. ItemCreate est en extra="forbid" :
    # le champ est refusé (422) au lieu d'être ignoré, et rien n'est créé au nom de Bob.
    response = client_alice.post(
        "/items", json={"titre": "Vélo", "tarif_jour": 8.5, "owner_id": bob.id}
    )

    assert response.status_code == 422
    assert db.scalars(select(Item).where(Item.owner_id == bob.id)).all() == []


# ---------- PUT, PATCH, DELETE /items/{id} ----------

@pytest.mark.parametrize(("methode", "corps", "succes"), MODIFICATIONS_ITEM)
def test_anonyme_ne_peut_pas_modifier_item(
    client: TestClient, item_velo: Item, methode: str, corps: dict | None, succes: int
) -> None:
    response = client.request(methode, f"/items/{item_velo.id}", json=corps)

    assert_401(response)


@pytest.mark.parametrize(("methode", "corps", "succes"), MODIFICATIONS_ITEM)
def test_proprietaire_peut_modifier_item(
    client_alice: TestClient, item_velo: Item, methode: str, corps: dict | None, succes: int
) -> None:
    response = client_alice.request(methode, f"/items/{item_velo.id}", json=corps)

    assert response.status_code == succes


@pytest.mark.parametrize(("methode", "corps", "succes"), MODIFICATIONS_ITEM)
def test_autre_utilisateur_ne_peut_pas_modifier_item(
    client_bob: TestClient, db: Session, item_velo: Item,
    methode: str, corps: dict | None, succes: int,
) -> None:
    response = client_bob.request(methode, f"/items/{item_velo.id}", json=corps)

    assert response.status_code == 403
    # Et l'item est intact.
    db.refresh(item_velo)
    assert item_velo.titre == "Vélo de ville"
    assert float(item_velo.tarif_jour) == 8.5


@pytest.mark.parametrize(("methode", "corps", "succes"), MODIFICATIONS_ITEM)
def test_modifier_item_absent_renvoie_404_meme_pour_un_autre(
    client_bob: TestClient, methode: str, corps: dict | None, succes: int
) -> None:
    # 404 avant 403 : l'existence est vérifiée en premier.
    response = client_bob.request(methode, "/items/999999", json=corps)

    assert response.status_code == 404


def test_supprimer_item_reserve_renvoie_409(
    client_alice: TestClient, item_velo: Item, reservation_bob: dict
) -> None:
    response = client_alice.delete(f"/items/{item_velo.id}")

    assert response.status_code == 409
    assert client_alice.get(f"/items/{item_velo.id}").status_code == 200


# ---------- POST /reservations ----------

def _creneau(item: Item) -> dict:
    return {"item_id": item.id, "date_debut": "2027-09-01", "date_fin": "2027-09-05"}


def test_anonyme_ne_peut_pas_reserver(client: TestClient, item_velo: Item) -> None:
    assert_401(client.post("/reservations", json=_creneau(item_velo)))


def test_proprietaire_ne_peut_pas_reserver_son_propre_item(
    client_alice: TestClient, item_velo: Item
) -> None:
    response = client_alice.post("/reservations", json=_creneau(item_velo))

    assert response.status_code == 403


def test_autre_utilisateur_peut_reserver_et_devient_emprunteur(
    client_bob: TestClient, db: Session, item_velo: Item, bob: User
) -> None:
    response = client_bob.post("/reservations", json=_creneau(item_velo))

    assert response.status_code == 201
    assert db.get(Reservation, response.json()["id"]).borrower_id == bob.id


def test_borrower_id_dans_le_corps_est_ignore(
    client_bob: TestClient, db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    # Bob tente de réserver au nom de Carol : l'emprunteur vient du jeton.
    response = client_bob.post(
        "/reservations", json={**_creneau(item_velo), "borrower_id": carol.id}
    )

    assert response.status_code == 201
    assert db.get(Reservation, response.json()["id"]).borrower_id == bob.id


# ---------- GET /reservations, GET /reservations/{id} ----------

def test_anonyme_ne_peut_pas_lister_les_reservations(client: TestClient) -> None:
    assert_401(client.get("/reservations"))


def test_anonyme_ne_peut_pas_consulter_une_reservation(
    client: TestClient, reservation_bob: dict
) -> None:
    assert_401(client.get(f"/reservations/{reservation_bob['id']}"))


@pytest.mark.parametrize("qui", ["client_alice", "client_bob"])
def test_utilisateur_connecte_peut_consulter_une_reservation(
    request, qui: str, reservation_bob: dict
) -> None:
    client: TestClient = request.getfixturevalue(qui)

    assert client.get(f"/reservations/{reservation_bob['id']}").status_code == 200
    assert client.get("/reservations").status_code == 200


# ---------- PATCH /reservations/{id} : annulation ----------

ANNULER = {"statut": "annulee"}


def test_anonyme_ne_peut_pas_annuler(client: TestClient, reservation_bob: dict) -> None:
    assert_401(client.patch(f"/reservations/{reservation_bob['id']}", json=ANNULER))


def test_emprunteur_peut_annuler(client_bob: TestClient, reservation_bob: dict) -> None:
    response = client_bob.patch(f"/reservations/{reservation_bob['id']}", json=ANNULER)

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


def test_proprietaire_de_l_item_peut_annuler(
    client_alice: TestClient, reservation_bob: dict
) -> None:
    response = client_alice.patch(f"/reservations/{reservation_bob['id']}", json=ANNULER)

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


def test_tiers_ne_peut_pas_annuler(
    client_carol: TestClient, db: Session, reservation_bob: dict
) -> None:
    response = client_carol.patch(f"/reservations/{reservation_bob['id']}", json=ANNULER)

    assert response.status_code == 403
    assert db.get(Reservation, reservation_bob["id"]).statut == "active"


# ---------- GET /auth/me ----------

def test_anonyme_n_a_pas_de_profil(client: TestClient) -> None:
    assert_401(client.get("/auth/me"))


@pytest.mark.parametrize(("qui", "email"), [
    ("client_alice", "alice@esiee.fr"),
    ("client_bob", "bob@esiee.fr"),
])
def test_me_renvoie_l_utilisateur_du_jeton(request, qui: str, email: str) -> None:
    client: TestClient = request.getfixturevalue(qui)

    response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == email
    assert "password_hash" not in response.json()
