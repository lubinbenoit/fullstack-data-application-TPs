# tests/test_services.py
"""Les règles d'autorisation testées dans les services, sans HTTP."""
from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, ConflitReservation
from app.models import Item, User
from app.schemas.item import ItemUpdate
from app.schemas.reservation import ReservationCreate
from app.services.item import ItemService
from app.services.reservation import ReservationService


@pytest.fixture
def item_service(db: Session) -> ItemService:
    return ItemService(db)


@pytest.fixture
def reservation_service(db: Session) -> ReservationService:
    return ReservationService(db)


def _demande(item: Item, debut: date = date(2027, 9, 1), fin: date = date(2027, 9, 5)):
    return ReservationCreate(item_id=item.id, date_debut=debut, date_fin=fin)


def test_supprimer_l_item_d_un_autre_leve_acces_refuse(
    item_service: ItemService, item_velo: Item, bob: User
) -> None:
    with pytest.raises(AccesRefuse):
        item_service.delete(item_velo.id, current_user_id=bob.id)


def test_modifier_l_item_d_un_autre_leve_acces_refuse(
    item_service: ItemService, item_velo: Item, bob: User
) -> None:
    with pytest.raises(AccesRefuse):
        item_service.update(item_velo.id, ItemUpdate(tarif_jour=1), current_user_id=bob.id)


def test_le_proprietaire_peut_supprimer_son_item(
    item_service: ItemService, item_velo: Item, alice: User
) -> None:
    item_service.delete(item_velo.id, current_user_id=alice.id)


def test_reserver_son_propre_item_leve_acces_refuse(
    reservation_service: ReservationService, item_velo: Item, alice: User
) -> None:
    with pytest.raises(AccesRefuse):
        reservation_service.create(_demande(item_velo), borrower_id=alice.id)


def test_reserver_un_creneau_deja_pris_leve_un_conflit(
    reservation_service: ReservationService, item_velo: Item, bob: User, carol: User
) -> None:
    reservation_service.create(_demande(item_velo), borrower_id=bob.id)

    with pytest.raises(ConflitReservation, match="déjà réservé"):
        reservation_service.create(
            _demande(item_velo, date(2027, 9, 3), date(2027, 9, 7)), borrower_id=carol.id
        )


def test_un_tiers_ne_peut_pas_annuler(
    reservation_service: ReservationService, item_velo: Item, bob: User, carol: User
) -> None:
    reservation = reservation_service.create(_demande(item_velo), borrower_id=bob.id)

    with pytest.raises(AccesRefuse):
        reservation_service.cancel(reservation.id, current_user_id=carol.id)


def test_supprimer_un_item_reserve_leve_un_conflit(
    item_service: ItemService, reservation_service: ReservationService,
    item_velo: Item, alice: User, bob: User,
) -> None:
    reservation_service.create(_demande(item_velo), borrower_id=bob.id)

    with pytest.raises(ConflitReservation):
        item_service.delete(item_velo.id, current_user_id=alice.id)
