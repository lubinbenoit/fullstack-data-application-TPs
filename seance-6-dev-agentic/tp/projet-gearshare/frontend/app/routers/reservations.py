from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.items import render_item_detail

router = APIRouter()


@router.post("/items/{item_id}/reservations", response_class=HTMLResponse)
def create_reservation_page(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
):
    try:
        api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        # 401 -> gestionnaire global (page de connexion). 403 : réserver son propre matériel.
        if exc.status_code not in (403, 409, 422):
            raise
        return render_item_detail(
            request,
            item_id,
            token=token,
            erreurs=exc.messages(),
            valeurs={"date_debut": date_debut, "date_fin": date_fin},
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?message=reservee", status_code=303)


@router.post("/reservations/{reservation_id}")
def update_reservation_page(
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    statut: Annotated[str, Form()],
):
    try:
        api_client.update_reservation_status(token, reservation_id, statut)
    except ApiError as exc:
        if exc.status_code == 409:
            return RedirectResponse(f"/items/{item_id}?message=deja_annulee", status_code=303)
        if exc.status_code == 403:
            return RedirectResponse(f"/items/{item_id}?message=interdit", status_code=303)
        raise
    return RedirectResponse(f"/items/{item_id}?message=annulee", status_code=303)


# ---------- Feature avis ----------

@router.post("/reservations/{reservation_id}/cloture")
def cloturer_reservation_page(
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
):
    try:
        api_client.cloturer_reservation(token, reservation_id)
    except ApiError as exc:
        # 401 -> gestionnaire global (page de connexion)
        if exc.status_code == 403:
            return RedirectResponse(f"/items/{item_id}?message=cloture_interdite", status_code=303)
        if exc.status_code == 409:
            return RedirectResponse(f"/items/{item_id}?message=cloture_impossible", status_code=303)
        raise
    return RedirectResponse(f"/items/{item_id}?message=cloturee", status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def creer_avis_page(
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    note: Annotated[int, Form()],
    commentaire: Annotated[str, Form()] = "",
):
    try:
        api_client.creer_avis(token, reservation_id, note, commentaire.strip() or None)
    except ApiError as exc:
        messages = {403: "avis_interdit", 409: "avis_refuse", 422: "avis_invalide"}
        if exc.status_code not in messages:
            raise
        return RedirectResponse(
            f"/items/{item_id}?message={messages[exc.status_code]}", status_code=303
        )
    return RedirectResponse(f"/items/{item_id}?message=avis_enregistre", status_code=303)
