# tests/test_auth.py
"""Inscription, connexion, et rejet des jetons invalides."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models import User

MOT_DE_PASSE = "motdepasse-alice"


@pytest.fixture
def alice_avec_mdp(db: Session, alice: User) -> User:
    """Alice avec un vrai condensat, pour tester le login."""
    alice.password_hash = hash_password(MOT_DE_PASSE)
    db.flush()
    return alice


# ---------- Inscription ----------

def test_inscription_renvoie_201_sans_le_condensat(client: TestClient, db: Session) -> None:
    response = client.post("/auth/register", json={
        "email": "dave@esiee.fr", "password": "un-mot-de-passe-long", "display_name": "Dave",
    })

    assert response.status_code == 201
    assert response.json()["email"] == "dave@esiee.fr"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()
    user = db.get(User, response.json()["id"])
    assert user.password_hash.startswith("pbkdf2_sha256$")   # jamais en clair


def test_inscription_email_deja_pris_renvoie_409(client: TestClient, alice: User) -> None:
    response = client.post("/auth/register", json={
        "email": "alice@esiee.fr", "password": "un-mot-de-passe-long", "display_name": "Alice 2",
    })

    assert response.status_code == 409


def test_inscription_mot_de_passe_trop_court_renvoie_422(client: TestClient) -> None:
    response = client.post("/auth/register", json={
        "email": "dave@esiee.fr", "password": "court", "display_name": "Dave",
    })

    assert response.status_code == 422


# ---------- Connexion ----------

def test_login_renvoie_un_jeton_utilisable(client: TestClient, alice_avec_mdp: User) -> None:
    response = client.post(
        "/auth/login", data={"username": "alice@esiee.fr", "password": MOT_DE_PASSE}
    )

    assert response.status_code == 200
    jeton = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"
    # Le jeton fonctionne sur une route protégée.
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {jeton}"})
    assert me.json()["id"] == alice_avec_mdp.id


@pytest.mark.parametrize(("email", "mot_de_passe"), [
    pytest.param("alice@esiee.fr", "mauvais-mot-de-passe", id="mauvais_mot_de_passe"),
    pytest.param("inconnu@esiee.fr", MOT_DE_PASSE, id="email_inexistant"),
])
def test_login_echoue_toujours_avec_le_meme_401(
    client: TestClient, alice_avec_mdp: User, email: str, mot_de_passe: str
) -> None:
    response = client.post("/auth/login", data={"username": email, "password": mot_de_passe})

    # Même code, même en-tête, même corps : impossible de savoir si le compte existe.
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Email ou mot de passe incorrect"}


# ---------- Jetons invalides ----------

def _jeton(sub: str, *, secret: str = settings.jwt_secret, minutes: int = 60) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": sub, "iat": now, "exp": now + timedelta(minutes=minutes)},
        secret, algorithm="HS256",
    )


@pytest.mark.parametrize("fabrique", [
    pytest.param(lambda alice: "nimportequoi", id="malforme"),
    pytest.param(lambda alice: _jeton(str(alice.id), minutes=-1), id="expire"),
    pytest.param(lambda alice: _jeton(str(alice.id), secret="pas-le-bon-secret-xxxxxxxxxxxxxxxx"),
                 id="mauvaise_signature"),
    pytest.param(lambda alice: _jeton("999999"), id="utilisateur_inexistant"),
])
def test_jeton_invalide_renvoie_401(client: TestClient, alice: User, fabrique) -> None:
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {fabrique(alice)}"})

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_jeton_sans_exp_est_refuse(client: TestClient, alice: User) -> None:
    # Correctement signé, mais sans date d'expiration : il serait valable pour toujours.
    jeton = jwt.encode({"sub": str(alice.id)}, settings.jwt_secret, algorithm="HS256")

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {jeton}"})

    assert response.status_code == 401


def test_meme_401_sans_jeton_et_avec_jeton_invalide(client: TestClient) -> None:
    sans_jeton = client.get("/auth/me")
    jeton_invalide = client.get("/auth/me", headers={"Authorization": "Bearer nimportequoi"})

    assert sans_jeton.status_code == jeton_invalide.status_code == 401
    assert sans_jeton.json() == jeton_invalide.json()
    assert sans_jeton.headers["WWW-Authenticate"] == jeton_invalide.headers["WWW-Authenticate"] == "Bearer"
