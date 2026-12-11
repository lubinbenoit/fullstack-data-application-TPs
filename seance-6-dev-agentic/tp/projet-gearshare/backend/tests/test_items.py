# tests/test_items.py
"""Comportement fonctionnel des items (les droits d'accès sont dans test_autorisations.py)."""
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, User


def _sans_reputation(item: dict) -> dict:
    """GET /items/{id} ajoute la réputation du propriétaire (feature avis) : on l'ignore ici."""
    owner = {k: v for k, v in item["owner"].items() if k not in ("note_moyenne", "nb_avis")}
    return {**item, "owner": owner}


# ---------- LECTURES ----------

def test_lister_vide_renvoie_liste_vide(client: TestClient) -> None:
    response = client.get("/items")

    assert response.status_code == 200
    assert response.json() == []


def test_creer_item_renvoie_201_et_est_relisible(client_alice: TestClient) -> None:
    payload = {"titre": "Vélo de ville", "description": "Trois vitesses", "tarif_jour": 8.5}

    response = client_alice.post("/items", json=payload)

    assert response.status_code == 201
    corps = response.json()
    assert corps["titre"] == "Vélo de ville"
    assert corps["disponible"] is True          # valeur par défaut du schéma
    assert _sans_reputation(client_alice.get(f"/items/{corps['id']}").json()) == corps


def test_get_item_absent_renvoie_404(client: TestClient) -> None:
    assert client.get("/items/999999").status_code == 404


def test_lister_avec_skip_limit(client: TestClient, db: Session, alice: User) -> None:
    db.add_all([Item(owner_id=alice.id, titre=f"Item {i}", tarif_jour=Decimal("5"))
                for i in range(1, 6)])
    db.flush()

    response = client.get("/items", params={"skip": 1, "limit": 2})

    assert len(response.json()) == 2


def test_lister_filtre_q_ignorant_la_casse(client_alice: TestClient) -> None:
    client_alice.post("/items", json={"titre": "Vélo de ville", "tarif_jour": 8.5})
    client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 4.0})

    response = client_alice.get("/items", params={"q": "VÉLO"})

    assert [item["titre"] for item in response.json()] == ["Vélo de ville"]


def test_lister_filtre_disponible(client_alice: TestClient) -> None:
    client_alice.post("/items", json={"titre": "Vélo", "tarif_jour": 8.5})
    client_alice.post("/items", json={"titre": "Perceuse", "tarif_jour": 4.0, "disponible": False})

    response = client_alice.get("/items", params={"disponible": "true"})

    assert [item["titre"] for item in response.json()] == ["Vélo"]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 500}, {"skip": -1}])
def test_lister_parametres_invalides_renvoient_422(client: TestClient, params: dict) -> None:
    assert client.get("/items", params=params).status_code == 422


# ---------- VALIDATION À LA CRÉATION ----------

@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({"titre": "ab", "tarif_jour": 8.5}, "titre"),
        ({"titre": "x" * 121, "tarif_jour": 8.5}, "titre"),
        ({"titre": "Vélo", "tarif_jour": 0}, "tarif_jour"),
        ({"titre": "Vélo", "tarif_jour": -3}, "tarif_jour"),
        ({"titre": "Vélo"}, "tarif_jour"),
        ({"titre": "Vélo", "tarif_jour": 8.5, "couleur": "rouge"}, "couleur"),  # extra="forbid"
    ],
)
def test_creation_item_invalide_renvoie_422(
    client_alice: TestClient, payload: dict, champ_en_erreur: str
) -> None:
    response = client_alice.post("/items", json=payload)

    assert response.status_code == 422
    assert champ_en_erreur in [erreur["loc"][-1] for erreur in response.json()["detail"]]


# ---------- PUT / PATCH / DELETE (par la propriétaire) ----------

def test_put_remplace_l_item(client_alice: TestClient, item_velo: Item) -> None:
    response = client_alice.put(f"/items/{item_velo.id}",
                                json={"titre": "Vélo pliant", "tarif_jour": 10.0})

    assert response.status_code == 200
    assert response.json()["titre"] == "Vélo pliant"
    assert response.json()["description"] is None     # remplacement complet


def test_patch_modifie_un_seul_champ_sans_ecraser_le_reste(
    client_alice: TestClient, item_velo: Item
) -> None:
    response = client_alice.patch(f"/items/{item_velo.id}", json={"titre": "Vélo pliant"})

    assert response.status_code == 200
    assert response.json()["titre"] == "Vélo pliant"
    assert response.json()["description"] == "Trois vitesses"


def test_patch_vide_ne_change_rien(client_alice: TestClient, item_velo: Item) -> None:
    avant = _sans_reputation(client_alice.get(f"/items/{item_velo.id}").json())

    response = client_alice.patch(f"/items/{item_velo.id}", json={})

    assert response.status_code == 200
    assert response.json() == avant


def test_delete_renvoie_204_puis_404(
    client_alice: TestClient, db: Session, item_velo: Item
) -> None:
    item_id = item_velo.id

    assert client_alice.delete(f"/items/{item_id}").status_code == 204
    db.flush()   # get_db de test ne valide pas : on pousse la suppression avant de relire
    assert client_alice.get(f"/items/{item_id}").status_code == 404
