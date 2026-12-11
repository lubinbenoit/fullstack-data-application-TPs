# app/routers/items.py
from typing import Annotated
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/items", response_class=HTMLResponse)
def list_items_page(request: Request) -> HTMLResponse:
    items = api_client.list_items()
    return templates.TemplateResponse(request, "items/list.html", {"items": items})

@router.get("/items/new", response_class=HTMLResponse)   # AVANT /items/{item_id}
def new_item_page(request: Request):
    return templates.TemplateResponse(
        request, "items/form.html", {"erreurs": [], "valeurs": {}}
    )


@router.post("/items", response_class=HTMLResponse)
def create_item_page(
    request: Request,
    token: Token,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[float, Form()],
    description: Annotated[str, Form()] = "",
    disponible: Annotated[bool, Form()] = False,
):
    valeurs = {
        "titre": titre,
        "description": description,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    # Pas d'owner_id : le propriétaire est déduit du jeton par le backend.
    data = {**valeurs, "description": description or None}  # "" -> absence de description
    try:
        item = api_client.create_item(token, data)
    except ApiError as exc:
        if exc.status_code != 422:
            raise                       # les autres erreurs vont au gestionnaire global
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {"erreurs": exc.messages(), "valeurs": valeurs},
            status_code=422,
        )
    return RedirectResponse(f"/items/{item['id']}", status_code=303)


MESSAGES = {
    "reservee": ("succes", "Réservation enregistrée."),
    "annulee": ("succes", "Réservation annulée."),
    "deja_annulee": ("erreur", "Cette réservation est déjà annulée."),
    "interdit": ("erreur", "Vous n'avez pas le droit d'annuler cette réservation."),
    # feature avis
    "cloturee": ("succes", "Prêt clôturé : l'emprunteur peut maintenant laisser un avis."),
    "cloture_interdite": ("erreur", "Seul le propriétaire du matériel peut clôturer ce prêt."),
    "cloture_impossible": ("erreur", "Ce prêt ne peut pas être clôturé (il n'est pas actif ou n'a pas commencé)."),
    "avis_enregistre": ("succes", "Merci, votre avis est enregistré."),
    "avis_interdit": ("erreur", "Seul l'emprunteur peut laisser un avis sur ce prêt."),
    "avis_refuse": ("erreur", "Avis refusé : le prêt n'est pas terminé, ou un avis a déjà été laissé."),
    "avis_invalide": ("erreur", "Avis invalide : la note va de 1 à 5, le commentaire fait 1 000 caractères au plus."),
}


def render_item_detail(request, item_id, *, token=None, erreurs=None, valeurs=None,
                       message=None, status_code=200):
    item = api_client.get_item(item_id)
    # La liste des réservations est réservée aux utilisateurs connectés (côté backend).
    # Visiteur anonyme : on n'appelle pas, la page reste consultable.
    reservations = api_client.list_reservations(token, item_id) if token else None
    # Qui est connecté : pour l'AFFICHAGE seulement (montrer « Clôturer » au propriétaire).
    # Les droits restent décidés par le backend.
    utilisateur = api_client.me(token) if token else None
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {
            "item": item,
            "reservations": reservations,
            "utilisateur": utilisateur,
            "erreurs": erreurs or [],
            "valeurs": valeurs or {},
            "message": MESSAGES.get(message),
        },
        status_code=status_code,
    )


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int, token: Token, message: str | None = None):
    return render_item_detail(request, item_id, token=token, message=message)