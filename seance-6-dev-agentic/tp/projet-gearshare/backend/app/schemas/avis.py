# app/schemas/avis.py
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AvisCreate(BaseModel):
    """Corps d'un avis : ni auteur ni réservation (l'URL et le jeton les donnent)."""
    model_config = ConfigDict(extra="forbid")
    note: int = Field(ge=1, le=5)
    commentaire: str | None = Field(default=None, max_length=1000)

    @field_validator("commentaire")
    @classmethod
    def commentaire_vide_devient_absent(cls, valeur: str | None) -> str | None:
        """« » ou des espaces seuls = pas de commentaire (None), comme côté frontend."""
        if valeur is None:
            return None
        return valeur.strip() or None


class AvisRead(BaseModel):
    """Lecture d'un avis : jamais l'auteur (fiche, AC-03.4)."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    reservation_id: int
    note: int
    commentaire: str | None
    created_at: datetime
