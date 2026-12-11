# app/schemas/user.py
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OwnerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    display_name: str


class OwnerReputationRead(OwnerRead):
    """Le propriétaire d'une annonce, avec sa réputation (fiche avis, US-03)."""
    note_moyenne: float | None   # arrondie à une décimale ; None tant qu'il n'a aucun avis
    nb_avis: int


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)


class UserRead(BaseModel):
    """Lecture d'un utilisateur : jamais password_hash."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    display_name: str


class TokenRead(BaseModel):
    """Réponse de POST /auth/login, à venir à l'étape suivante."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # durée de vie en secondes