# tests/conftest.py
from collections.abc import Iterator
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models import Base, Item, Reservation, User


# ---------- Base de test (séance 4) ----------

@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if not settings.test_database_url:
        pytest.fail("TEST_DATABASE_URL n'est pas défini : ajoutez-le à votre .env")
    engine = create_engine(settings.test_database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Une session par test, dans une transaction annulée à la fin."""
    connection = engine.connect()
    transaction = connection.begin()
    # create_savepoint : un commit() du code testé (ex. UserRepository.add) ne valide
    # qu'un point de sauvegarde, jamais la transaction du test.
    session = sessionmaker(
        bind=connection, autoflush=False, autocommit=False,
        join_transaction_mode="create_savepoint",
    )()

    yield session

    session.close()
    transaction.rollback()      # tout ce que le test a écrit disparaît
    connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """Client anonyme, branché sur la session de test."""
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ---------- Utilisateurs ----------

def _creer_user(db: Session, prenom: str) -> User:
    user = User(email=f"{prenom.lower()}@esiee.fr", display_name=prenom, password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def alice(db: Session) -> User:
    return _creer_user(db, "Alice")


@pytest.fixture
def bob(db: Session) -> User:
    return _creer_user(db, "Bob")


@pytest.fixture
def carol(db: Session) -> User:
    """Un tiers : ni propriétaire, ni emprunteur."""
    return _creer_user(db, "Carol")


# ---------- Clients authentifiés (séance 5) ----------

def _bearer(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


# Chaque identité a SA PROPRE instance de TestClient (voir cours, section 10).
# Elles dépendent de `client` pour que l'override de get_db soit installé.

@pytest.fixture
def client_alice(client: TestClient, alice: User) -> TestClient:
    return TestClient(app, headers=_bearer(alice))


@pytest.fixture
def client_bob(client: TestClient, bob: User) -> TestClient:
    return TestClient(app, headers=_bearer(bob))


@pytest.fixture
def client_carol(client: TestClient, carol: User) -> TestClient:
    return TestClient(app, headers=_bearer(carol))


# ---------- Données ----------

@pytest.fixture
def item_velo(db: Session, alice: User) -> Item:
    """Un item qui appartient à Alice."""
    item = Item(owner_id=alice.id, titre="Vélo de ville", description="Trois vitesses",
                tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def reservation_bob(client_bob: TestClient, item_velo: Item) -> dict:
    """Bob a réservé le vélo d'Alice."""
    response = client_bob.post("/reservations", json={
        "item_id": item_velo.id, "date_debut": "2027-09-01", "date_fin": "2027-09-05",
    })
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def reservation_bob_en_cours(db: Session, item_velo: Item, bob: User) -> Reservation:
    """Bob emprunte le vélo d'Alice : prêt commencé il y a 2 jours, fin dans 3 jours."""
    aujourd_hui = date.today()
    reservation = Reservation(
        item_id=item_velo.id, borrower_id=bob.id, statut="active",
        date_debut=aujourd_hui - timedelta(days=2), date_fin=aujourd_hui + timedelta(days=3),
    )
    db.add(reservation)
    db.flush()
    return reservation


@pytest.fixture
def pret_bob_termine(db: Session, reservation_bob_en_cours: Reservation) -> Reservation:
    """Le prêt du vélo d'Alice à Bob, clôturé : Bob peut le noter."""
    reservation_bob_en_cours.statut = "terminee"
    db.flush()
    return reservation_bob_en_cours
