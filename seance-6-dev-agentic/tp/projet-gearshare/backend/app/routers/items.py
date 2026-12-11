# app/routers/items.py
from fastapi import APIRouter, Path, Query, Response

from app.api.deps import CurrentUser, DbSession
from app.schemas.item import ItemCreate, ItemDetailRead, ItemRead, ItemUpdate
from app.services.item import ItemService

router = APIRouter(prefix="/items", tags=["items"])


# --- Routes publiques : inchangées ---
@router.get("", response_model=list[ItemRead])
def list_items(
    db: DbSession,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
):
    return ItemService(db).list(skip=skip, limit=limit, search=q, available_only=disponible)


@router.get("/{item_id}", response_model=ItemDetailRead)
def get_item(db: DbSession, item_id: int = Path(ge=1)):
    return ItemService(db).get_detail(item_id)


# --- Routes protégées ---
@router.post("", response_model=ItemRead, status_code=201)
def create_item(payload: ItemCreate, db: DbSession, current_user: CurrentUser):
    return ItemService(db).create(payload, owner_id=current_user.id)


@router.put("/{item_id}", response_model=ItemRead)
def update_item(
    payload: ItemCreate,
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    return ItemService(db).replace(item_id, payload, current_user_id=current_user.id)


@router.patch("/{item_id}", response_model=ItemRead)
def patch_item(
    payload: ItemUpdate,
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    return ItemService(db).update(item_id, payload, current_user_id=current_user.id)


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    ItemService(db).delete(item_id, current_user_id=current_user.id)
    return Response(status_code=204)