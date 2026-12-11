# TP — Séance 5 : sécuriser l'application

## Ce que vous allez faire

À la fin de la séance 4, votre application a trois services et une vraie base de données, mais
n'importe qui peut publier, modifier ou supprimer le matériel de n'importe qui. Dans ce TP, vous
ajoutez les comptes utilisateurs, la connexion par JWT et les règles de propriété, côté backend
**et** côté frontend.

## Objectifs du TP

À la fin de ce TP, vous devez savoir :

- hacher et vérifier un mot de passe correctement ;
- implémenter l'inscription et la connexion avec émission d'un JWT ;
- écrire une dépendance `get_current_user` et protéger des routes ;
- vérifier la propriété d'une ressource et renvoyer `403` ;
- brancher la connexion sur le frontend : cookie, transmission du jeton, retour à la page de
  connexion sur un `401` ;
- exploiter une faille volontairement introduite, pour comprendre ce que vous protégez.

## Prérequis

- Le TP 2 de la séance 4 terminé : `docker compose up` démarre frontend, backend et base, les
  ressources `items` et `reservations` fonctionnent, et un utilisateur de démonstration existe en
  base.
- La table `users` existe déjà : elle vient du schéma de la séance 3, et votre migration initiale
  de la séance 4 l'a créée avec sa colonne `password_hash`. Ce TP ne fait que la remplir et la
  lire ; aucune migration n'est à écrire.
- Docker Desktop lancé.

Vous travaillez dans le même dépôt que celui de la séance 4.

---

## Étape 0 — Dépendances et configuration

1. **Dépendances du backend.** Ajoutez à `backend/requirements.txt` la bibliothèque PyJWT,
   l'extra `email` de Pydantic (pour valider les adresses email) et `python-multipart` (pour lire
   le formulaire de connexion OAuth2). Fixez les versions majeures, comme pour les autres.

```text
pyjwt==2.15.0
python-multipart==0.0.33
```
2. **Le secret.** Ajoutez `JWT_SECRET` et `JWT_EXPIRE_MINUTES` (60) à votre `.env.example`, avec
   une valeur factice et explicite pour le secret. Dans votre `.env`, mettez un vrai secret,
   généré par la commande donnée juste après cette liste.
3. **La configuration du backend.** Ajoutez ces deux variables à votre classe de configuration.
   Il est préférable que le backend **refuse de démarrer** si `JWT_SECRET` est absent, plutôt que d'utiliser une
   valeur par défaut.
4. **La configuration du frontend.** Le frontend reçoit une seule nouvelle variable, non secrète :
   `COOKIE_SECURE`, à `false` en local. Ajoutez-la dans la section `environment:` du service
   `frontend` de votre `docker-compose.yml`, pas par le `.env`.

Pour générer le secret :

```bash
openssl rand -hex 32
```
```
python -c "import secrets; print(secrets.token_hex(32))"
```

**Vérifiez** que le frontend ne connaît toujours pas le secret, et que le `.env` n'est pas suivi
par Git :

```bash
docker compose up -d --build
docker compose exec frontend env | grep -i jwt     # aucune ligne attendue
git status                                          # le .env ne doit PAS apparaître
```
```bash
PS C:\dev\fullstack-data-application-2026\seances\seance-5-authentification\tp\projet-gearshare> docker compose exec frontend env | grep -i jwt
PS C:\dev\fullstack-data-application-2026\seances\seance-5-authentification\tp\projet-gearshare> git status
On branch main
Your branch is ahead of 'origin/main' by 13 commits.
  (use "git push" to publish your local commits)

Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
        modified:   ../../../../.gitignore
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/backend/Dockerfile
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/backend/app/main.py
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/backend/app/routers/items.py
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/backend/app/routers/reservations.py
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/backend/app/schemas/item.py
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/backend/app/schemas/reservation.py
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/backend/requirements.txt
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/docker-compose.yml
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/frontend/app/api_client.py
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/frontend/app/routers/items.py
        modified:   ../../../seance-4-webapp/tp/projet-gearshare/frontend/app/routers/reservations.py
        modified:   ../../../seance-4-webapp/tp/tp2-backend-db.md
        modified:   ../README.md

Untracked files:
  (use "git add <file>..." to include in what will be committed)
        ../../../seance-4-webapp/tp/docs/
        ../../../seance-4-webapp/tp/projet-gearshare/.env.example
        ../../../seance-4-webapp/tp/projet-gearshare/backend/.dockerignore
        ../../../seance-4-webapp/tp/projet-gearshare/backend/alembic.ini
        ../../../seance-4-webapp/tp/projet-gearshare/backend/alembic/
        ../../../seance-4-webapp/tp/projet-gearshare/backend/app/api/
        ../../../seance-4-webapp/tp/projet-gearshare/backend/app/core/
        ../../../seance-4-webapp/tp/projet-gearshare/backend/app/db/
        ../../../seance-4-webapp/tp/projet-gearshare/backend/app/models/
        ../../../seance-4-webapp/tp/projet-gearshare/backend/app/repositories/
        ../../../seance-4-webapp/tp/projet-gearshare/backend/app/schemas/user.py
        ../../../seance-4-webapp/tp/projet-gearshare/backend/app/services/
        ./

no changes added to commit (use "git add" and/or "git commit -a")
```

---

## Étape 1 — Le hachage des mots de passe

Écrivez `backend/app/core/security.py` avec deux fonctions, `hash_password` et `verify_password`,
en suivant le cours :

- PBKDF2-HMAC-SHA256 de la bibliothèque standard, 600 000 itérations, sel de 16 octets tiré avec
  `secrets` ;
- un condensat **auto-descriptif** : algorithme, coût, sel et condensat dans une seule chaîne ;
- `verify_password` relit le coût dans la chaîne stockée, pas dans la constante ;
- la comparaison finale se fait en temps constant ;
- un condensat malformé fait renvoyer `False`, jamais une exception.

```python
# app/core/security.py
import hashlib
import hmac
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 600_000
SALT_BYTES = 16


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(plain: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored.split("$")
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(hash_hex)
        iterations = int(iterations)
    except ValueError:
        return False  # condensat malformé : on refuse la connexion, sans lever d'erreur 500
    if algorithm != ALGORITHM:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt, iterations)
    return hmac.compare_digest(dk, expected)
```


**Vérifiez** en écrivant `backend/tests/test_security.py`, qui n'a besoin ni de base ni de client
HTTP. Il peut par exemple montrer que :

- deux hachages du même mot de passe sont différents ;
- le bon mot de passe est accepté, un mauvais refusé ;
- un condensat malformé (par exemple `x`) est refusé sans erreur ;
- un condensat produit avec un autre nombre d'itérations reste vérifiable.

```python
# backend/tests/test_security.py
"""Tests du hachage des mots de passe — ni base de données ni client HTTP requis."""
from app.core.security import ITERATIONS, hash_password, verify_password


def test_deux_hachages_du_meme_mot_de_passe_sont_differents():
    h1 = hash_password("s3cret!")
    h2 = hash_password("s3cret!")
    assert h1 != h2  # le sel est aléatoire à chaque appel


def test_bon_mot_de_passe_accepte():
    stored = hash_password("s3cret!")
    assert verify_password("s3cret!", stored) is True


def test_mauvais_mot_de_passe_refuse():
    stored = hash_password("s3cret!")
    assert verify_password("faux", stored) is False


def test_condensat_malforme_refuse_sans_exception():
    # le mot de passe de démonstration de la séance 4 vaut "x" en base
    assert verify_password("peu importe", "x") is False
    assert verify_password("peu importe", "") is False
    assert verify_password("peu importe", "pbkdf2_sha256$pas$un$condensat") is False


def test_condensat_autre_nombre_iterations_reste_verifiable():
    # même format que hash_password, mais avec un autre coût
    import hashlib
    import secrets

    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", "s3cret!".encode(), salt, 150_000)
    stored = f"pbkdf2_sha256$150000${salt.hex()}${dk.hex()}"

    assert 150_000 != ITERATIONS  # on teste bien un coût différent
    assert verify_password("s3cret!", stored) is True
    assert verify_password("faux", stored) is False
```

```bash
docker compose run --rm backend pytest tests/test_security.py -v
```
```bash
tests/test_security.py::test_deux_hachages_du_meme_mot_de_passe_sont_differents PASSED                           [ 20%]
tests/test_security.py::test_bon_mot_de_passe_accepte PASSED                                                     [ 40%]
tests/test_security.py::test_mauvais_mot_de_passe_refuse PASSED                                                  [ 60%]
tests/test_security.py::test_condensat_malforme_refuse_sans_exception PASSED                                     [ 80%]
tests/test_security.py::test_condensat_autre_nombre_iterations_reste_verifiable PASSED                           [100%]
```
**Vérifiez votre compréhension** (inutile de rédiger les réponses ; prenez le temps d'en discuter en binôme) :

1. Pourquoi deux hachages du même mot de passe sont-ils différents ?
2. Comment `verify_password` retrouve-t-il le sel, alors qu'aucune colonne ne le stocke ?
3. Combien de temps prend un appel à `hash_password` sur votre machine ? Est-ce un problème, ou
   l'objectif ?
4. Que se passerait-il pour l'utilisateur de démonstration de la séance 4, dont le
   `password_hash` vaut `x`, si `verify_password` levait une exception sur ce condensat ?

---

## Étape 2 — L'inscription

Écrivez la verticale, en respectant vos couches :

- **schémas** (`app/schemas/user.py`) : un schéma de création (email validé, mot de passe de 12 à
  128 caractères, nom affiché), un schéma de lecture **sans** `password_hash`, et le schéma de la
  réponse de connexion (`access_token`, `token_type`, `expires_in`) ;
```python
# app/schemas/user.py
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OwnerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    display_name: str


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
```
`requirements.txt`
```text
pydantic[email]
```
- **repository** (`app/repositories/user.py`) : récupérer un utilisateur par identifiant et par
  email, en ajouter un ;
```python
# app/repositories/user.py
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email).first()

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
```
- **exception métier** : une nouvelle exception « email déjà utilisé », traduite en `409` par votre
  gestionnaire d'exceptions de la séance 4. Vérifiez qu'elle est bien dans la table de
  correspondance, sinon elle sortira en `400` ;
```python
# (app/core/exceptions.py)
class EmailDejaUtilise(DomainError):
    """Email déjà pris à l'inscription — sera traduite en 409."""
```
```python
# (app/main.py)
@app.exception_handler(EmailDejaUtilise)
async def forbidden_handler(request: Request, exc: EmailDejaUtilise) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": exc.message})
```
- **service** (`app/services/auth.py`) : l'inscription, qui lève cette exception si l'email est
  pris et hache le mot de passe avant l'ajout ;
```python
# app/services/auth.py
from app.core.exceptions import EmailDejaUtilise
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate


class AuthService:
    def __init__(self, db) -> None:
        self.users = UserRepository(db)

    def register(self, data: UserCreate) -> User:
        if self.users.get_by_email(data.email) is not None:
            raise EmailDejaUtilise(f"cet email est déjà utilisé : {data.email}")
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),  # on ne stocke JAMAIS le mot de passe en clair
            display_name=data.display_name,
        )
        return self.users.add(user)
```
- **router** (`app/routers/auth.py`) : `POST /auth/register`, qui répond `201` avec l'utilisateur
  créé.
```python
# app/routers/auth.py
from fastapi import APIRouter, Depends, status

from app.api.deps import DbSession
from app.schemas.user import UserCreate, UserRead
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register(data: UserCreate, db: DbSession) -> UserRead:
    user = AuthService(db).register(data)
    return UserRead.model_validate(user)
```
```python
# (app/main.py)
app.include_router(auth.router)
```
**Vérifiez** depuis `http://localhost:8000/docs` ou avec `curl` :

| Cas | Attendu |
|---|---|
| Inscription valide | `201`, l'utilisateur est renvoyé |
| Même email une seconde fois | `409` |
| Email invalide (`pas-un-email`) | `422` |
| Mot de passe de 4 caractères | `422` |
| Mot de passe de 200 caractères | `422` |

Les tests donnent le code attendu.

```bash
curl -i -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@esiee.fr", "password": "motdepasse-alice", "display_name": "Alice"}'

docker compose exec db psql -U gearshare -d gearshare -c "SELECT id, email, password_hash FROM users;"
```
```bash
curl.exe -i -X POST http://localhost:8000/auth/register -H "Content-Type: application/json" -d '{\"email\": \"alice@esiee.fr\", \"password\": \"motdepasse-alice\", \"display_name\": \"Alice\"}'
```
```bash

HTTP/1.1 201 Created
date: Thu, 05 Nov 2026 13:58:16 GMT
server: uvicorn
content-length: 56
content-type: application/json

{"id":3,"email":"alice@esiee.fr","display_name":"Alice"}
```
```bash
docker compose exec db psql -U gearshare -d gearshare -c "SELECT id, email, password_hash FROM users;"
 id |       email       |                                                     password_hash
----+-------------------+------------------------------------------------------------------------------------------------------------------------
  1 | demo@esiee.fr     | x
  2 | alice@example.com | x
  3 | alice@esiee.fr    | pbkdf2_sha256$600000$06967ee83d900825a4d43bbb22c4cee6$eae54fd36dab2c83a4de031daee0a0c1c42298a4defcc9001686644f167568a2
  4 | bob@esiee.fr      | pbkdf2_sha256$600000$37d4109b600519b422c63e5df03e3509$5681f37b9e7b93aba65788b18537553df3c169626c497a83ba6673f0fef9e4e1
(4 rows)
```

Normalement, le mot de passe n'apparaît nulle part en clair, et la réponse JSON ne contient ni
`password` ni `password_hash` : relisez-la attentivement.

Créez de la même façon un second compte, `bob@esiee.fr` : vous en aurez besoin à l'étape 5.

```bash
curl -i -X POST http://localhost:8000/auth/register -H "Content-Type: application/json" -d "{\"email\": \"bob@esiee.fr\", \"password\": \"motdepasse-de-bob\", \"display_name\": \"Bob\"}"
```
```
HTTP/1.1 201 Created
date: Thu, 05 Nov 2026 14:01:01 GMT
server: uvicorn
content-length: 52
content-type: application/json

{"id":4,"email":"bob@esiee.fr","display_name":"Bob"}
```
La réponse ne contient ni `password` ni `password_hash`.

Refacto de `app/main.py`
```python
# app/main.py
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AccesRefuse,
    ConflitReservation,
    DomainError,
    EmailDejaUtilise,
    RessourceIntrouvable,
)
from app.routers import auth, items, reservations

app = FastAPI(title="GearShare API", version="0.1.0")

# --- Traduction des exceptions métier en réponses HTTP ---
STATUS_PAR_EXCEPTION: dict[type[DomainError], int] = {
    RessourceIntrouvable: 404,
    ConflitReservation: 409,
    EmailDejaUtilise: 409,
    AccesRefuse: 403,
}


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    status_code = STATUS_PAR_EXCEPTION.get(type(exc), 400)  # 400 si absente de la table
    return JSONResponse(status_code=status_code, content={"detail": exc.message})


# --- Routers ---
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(auth.router)


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    return {"status": "ok"}
```
---

## Étape 3 — La connexion et le JWT

Complétez `app/core/security.py` avec la création et le décodage du jeton : HS256, `sub` sous
forme de chaîne, `iat`, `exp`, et une liste explicite d'algorithmes au décodage. Puis :

Ajout dans `app/core/security.py`
```python
from datetime import datetime, timedelta, timezone

import jwt   # PyJWT

from app.core.config import settings


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> int:
    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    return int(payload["sub"])
```

- dans le service, une méthode qui authentifie un utilisateur à partir de son email et de son mot
  de passe, et renvoie l'utilisateur ou rien ;

Ajout dans `app/services/auth.py`
```python
from app.core.security import hash_password, verify_password

    def authenticate(self, *, email: str, password: str) -> User | None:
        user = self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user
```

- `POST /auth/login`, qui lit un formulaire OAuth2 (le champ `username` porte l'email) et renvoie
  le jeton, ou un `401` avec l'en-tête `WWW-Authenticate: Bearer`.

`app/routers/auth.py`
```python
# app/routers/auth.py
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import DbSession
from app.core.config import settings
from app.core.security import create_access_token
from app.schemas.user import TokenRead, UserCreate, UserRead
from app.services.auth import AuthService
from app.api.deps import get_auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register(data: UserCreate, db: DbSession) -> UserRead:
    user = AuthService(db).register(data)
    return UserRead.model_validate(user)

@router.post("/login", response_model=TokenRead)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenRead:
    user = service.authenticate(email=form.username, password=form.password)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenRead(
        access_token=create_access_token(user.id),
        token_type="bearer",
        expires_in=settings.jwt_expire_minutes * 60,
    )
```

Ajout dans `app/api/deps.py`
```python
from app.services.auth import AuthService

def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(db)
```
**Vérifiez**, et gardez le jeton dans une variable :

```bash
curl -i -X POST http://localhost:8000/auth/login \
  -d "username=alice@esiee.fr&password=motdepasse-alice"

TOKEN_ALICE=$(curl -s -X POST http://localhost:8000/auth/login \
  -d "username=alice@esiee.fr&password=motdepasse-alice" \
  | python3 -c "import json, sys; print(json.load(sys.stdin)['access_token'])")
```

Puis **lisez son contenu**, sans aucune clé :

```bash
echo "$TOKEN_ALICE" | python3 -c "import base64, sys; p = sys.stdin.read().split('.')[1]; print(base64.urlsafe_b64decode(p + '=' * (-len(p) % 4)))"
```

(Vous pouvez aussi coller le jeton sur [jwt.io](https://jwt.io).)


```powershell
curl.exe -i -X POST http://localhost:8000/auth/login -d "username=alice@esiee.fr&password=motdepasse-alice"

$TOKEN_ALICE = (curl.exe -s -X POST http://localhost:8000/auth/login -d "username=alice@esiee.fr&password=motdepasse-alice" | python -c "import json, sys; print(json.load(sys.stdin)['access_token'])")

$TOKEN_ALICE | python -c "import base64, sys; p = sys.stdin.read().strip().split('.')[1]; print(base64.urlsafe_b64decode(p + '=' * (-len(p) % 4)))"
```
```powershell
HTTP/1.1 200 OK
date: Thu, 05 Nov 2026 14:47:20 GMT
server: uvicorn
content-length: 200
content-type: application/json

{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwiaWF0IjoxNzkzODkwMDQxLCJleHAiOjE3OTM4OTM2NDF9.y9oAiYB2cR9J1RW26qz8bj9IW8tdE-5YnUBz8AfQBWc","token_type":"bearer","expires_in":3600}
```
```powershell
b'{"sub":"3","iat":1793890091,"exp":1793893691}'
```

**Vérifiez votre compréhension** :

5. Quels claims contient votre payload ? Y a-t-il quoi que ce soit qui ne devrait pas y être ?

Trois claims : `sub` (id de l'utilisateur en chaîne, ici "3"), `iat` (date d'émission) et `exp` (date d'expiration). Il n'y a rien d'indésirable. Il n'y a pas de mdp, hash.

6. Vous venez de lire le jeton sans clé. Qu'est-ce que la signature garantit, alors ?

Elle ne cache rien, elle garantit l'intégrité et l'authenticité. Seul quelqu'un qui connait JWT_SECRET a pu produire ce jeton et si on modifie le payload (par ex sub de 3 à 1) la signature ne correspond plus et le serveur rejette le jeton.

7. À quelle date expire votre jeton ? Convertissez `exp` avec `date -r <exp>` (macOS) ou
   `date -d @<exp>` (Linux).

```bash
python -c "import datetime; print(datetime.datetime.fromtimestamp(1793893691))"
2026-11-05 16:48:11
```

Testez enfin un mauvais mot de passe, puis un email inexistant. Les deux devraient renvoyer `401`
avec **exactement le même message** : comparez les deux réponses.

```bash
curl.exe -i -X POST http://localhost:8000/auth/login -d "username=alice@esiee.fr&password=mauvais"
curl.exe -i -X POST http://localhost:8000/auth/login -d "username=inconnu@esiee.fr&password=nimporte"
```
```bash
HTTP/1.1 401 Unauthorized
date: Thu, 05 Nov 2026 15:00:24 GMT
server: uvicorn
www-authenticate: Bearer
content-length: 44
content-type: application/json

{"detail":"Email ou mot de passe incorrect"}
```

---

## Étape 4 — `get_current_user` et les routes protégées

Écrivez la dépendance `get_current_user` dans `app/api/deps.py`, et son alias `CurrentUser` :

- elle réutilise votre fonction de décodage, sans réécrire `jwt.decode` ;
- elle relit l'utilisateur **en base**, par le repository ;
- quelle que soit la cause (pas de jeton, jeton malformé, expiré, utilisateur disparu), elle
  renvoie le même `401` avec l'en-tête `WWW-Authenticate: Bearer`.

Ajouter dans `app/api/deps.py`
```python
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.user import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

CREDENTIALS_EXCEPTION: HTTPException = HTTPException(
    status_code=401,
    detail="Identifiants invalides",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise CREDENTIALS_EXCEPTION

    user = UserRepository(db).get(user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION
    return user

CurrentUser = Annotated[User, Depends(get_current_user)]
```


Ajoutez `GET /auth/me`, qui renvoie l'utilisateur connecté. 

Ajout à `app/routers/auth.py`
```python
from app.api.deps import CurrentUser, DbSession

@router.get("/me", response_model=UserRead)
def me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
```

Retirer `owner_id` et `borrower_id` des schémas.
```python
# app/schemas/reservation.py
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReservationCreate(BaseModel):
    item_id: int = Field(ge=1)
    date_debut: date
    date_fin: date

    @model_validator(mode="after")
    def dates_coherentes(self):
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit être postérieure à date_debut")
        return self


class ReservationUpdate(BaseModel):
    statut: Literal["annulee"]


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    item_id: int
    date_debut: date
    date_fin: date
    statut: str
```

```python
# app/schemas/item.py
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from app.schemas.user import OwnerRead

# Schéma pour la création d'un item
class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: float = Field(gt=0)
    disponible: bool = True

# Schéma pour la lecture d'un item
class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True) 
    id: int
    titre: str
    description: str | None
    tarif_jour: float
    disponible: bool
    owner: OwnerRead

# Schéma pour la mise à jour partielle (PATCH)
class ItemUpdate(BaseModel):
    titre: Optional[str] = Field(default=None, min_length=3, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)
    tarif_jour: Optional[float] = Field(default=None, gt=0)
    disponible: Optional[bool] = None
```

Puis protégez vos routes :

| Route | Protection |
|---|---|
| `GET /items`, `GET /items/{id}` | Publiques |
| `POST /items` | Authentifié ; le propriétaire **vient du jeton** |
| `PUT`, `PATCH`, `DELETE /items/{id}` | Authentifié et propriétaire |
| Toutes les routes `/reservations` | Authentifié ; l'emprunteur **vient du jeton** |
| `GET /auth/me` | Authentifié |

```python
# app/routers/items.py
from fastapi import APIRouter, Path, Query, Response

from app.api.deps import CurrentUser, DbSession
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate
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


@router.get("/{item_id}", response_model=ItemRead)
def get_item(db: DbSession, item_id: int = Path(ge=1)):
    return ItemService(db).get_or_404(item_id)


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
    return ItemService(db).replace(item_id, payload)


@router.patch("/{item_id}", response_model=ItemRead)
def patch_item(
    payload: ItemUpdate,
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    return ItemService(db).update(item_id, payload)


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    db: DbSession,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    ItemService(db).delete(item_id)
    return Response(status_code=204)
```

```python
# app/routers/reservations.py
from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CurrentUser, DbSession, get_current_user
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate
from app.services.reservation import ReservationService

router = APIRouter(
    prefix="/reservations",
    tags=["reservations"],
    dependencies=[Depends(get_current_user)],  # toutes les routes exigent un jeton valide
)


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(payload: ReservationCreate, db: DbSession, current_user: CurrentUser):
    return ReservationService(db).create(payload, borrower_id=current_user.id)


# list_reservations, get_reservation, patch_reservation : inchangées
```

Mettre à jour le service
`app/services/item.py`
```python
def create(self, data: ItemCreate, owner_id: int) -> Item:
    item = Item(**data.model_dump(), owner_id=owner_id)
    return self.repo.add(item)
```

```python
# app/services/reservation.py
def create(self, data: ReservationCreate, borrower_id: int) -> Reservation:
    # remplacer data.borrower_id par borrower_id partout dans la méthode
```

Pensez à **retirer `owner_id` du schéma de création d'un item, et `borrower_id` de celui d'une
réservation** : tant qu'ils y sont, n'importe qui peut agir au nom de n'importe qui.

**Vérifiez** les trois cas :

```bash
# Sans jeton : 401 et en-tête WWW-Authenticate: Bearer
curl -i -X POST http://localhost:8000/items \
  -H "Content-Type: application/json" \
  -d '{"titre": "Vélo", "tarif_jour": 8.5}'

# Avec un jeton bidon : 401
curl -i -X POST http://localhost:8000/items \
  -H "Authorization: Bearer nimportequoi" \
  -H "Content-Type: application/json" \
  -d '{"titre": "Vélo", "tarif_jour": 8.5}'

# Avec le jeton d'Alice : 201
curl -i -X POST http://localhost:8000/items \
  -H "Authorization: Bearer $TOKEN_ALICE" \
  -H "Content-Type: application/json" \
  -d '{"titre": "Vélo", "tarif_jour": 8.5}'

docker compose exec db psql -U gearshare -d gearshare -c "SELECT id, titre, owner_id FROM items;"
```


```powershell
# Sans jeton : 401 + www-authenticate: Bearer
curl.exe -i -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{\"titre\": \"Vélo\", \"tarif_jour\": 8.5}'
HTTP/1.1 401 Unauthorized
date: Thu, 05 Nov 2026 15:41:18 GMT
server: uvicorn
www-authenticate: Bearer
content-length: 30
content-type: application/json

# Jeton bidon : 401
curl.exe -i -X POST http://localhost:8000/items -H "Authorization: Bearer nimportequoi" -H "Content-Type: application/json" -d '{\"titre\": \"Vélo\", \"tarif_jour\": 8.5}'
HTTP/1.1 401 Unauthorized
date: Thu, 05 Nov 2026 15:41:30 GMT
server: uvicorn
www-authenticate: Bearer
content-length: 35
content-type: application/json

# Jeton d'Alice : 201
curl.exe -i -X POST http://localhost:8000/items -H "Authorization: Bearer $TOKEN_ALICE" -H "Content-Type: application/json" -d '{\"titre\": \"Vélo\", \"tarif_jour\": 8.5}'
HTTP/1.1 201 Created
date: Thu, 05 Nov 2026 15:41:43 GMT
server: uvicorn
content-length: 118
content-type: application/json

{"id":4,"titre":"Vélo","description":null,"tarif_jour":8.5,"disponible":true,"owner":{"id":3,"display_name":"Alice"}}

docker compose exec db psql -U gearshare -d gearshare -c "SELECT id, titre, owner_id FROM items;"
 id |     titre      | owner_id
----+----------------+----------
  1 | tente 2 places |        1
  2 | Vélo           |        3
  3 | Vélo           |        3
  4 | Vélo           |        3
(4 rows)
```

Le dernier item devrait appartenir à Alice. Vérifiez aussi dans Swagger : le bouton « Authorize »
permet de se connecter, et un cadenas apparaît sur les routes protégées.

---

## Étape 5 — La propriété et le `403`

Récupérez le jeton de Bob comme à l'étape 3 (`TOKEN_BOB`). Avec ce jeton, supprimez l'item
d'Alice :

```bash
curl -i -X DELETE http://localhost:8000/items/<id-de-l-item-d-alice> \
  -H "Authorization: Bearer $TOKEN_BOB"
```

Si vous obtenez `204`, c'est une faille, et c'est tout à fait normal à ce stade. Ajoutez la
vérification de propriété **dans le service**, avec l'exception métier « accès refusé » de la
séance 4, et vérifiez qu'elle sort bien en `403`. Faites de même pour la modification d'un item
et pour l'annulation d'une réservation, autorisée à l'emprunteur et au propriétaire de l'item.


L'étape 4 vérifiait qu'on est connecté (401). L'étape 5 vérifie qu'on a le droit d'agir sur cette ressource-là (403).

- services/item.py : une méthode _get_owned_or_403 renvoie 404 si l'item n'existe pas, puis lève AccesRefuse si l'utilisateur n'en est pas le propriétaire. update, replace et delete l'utilisent et prennent un paramètre current_user_id.
- routers/items.py : PUT, PATCH et DELETE transmettent current_user.id au service.
- services/reservation.py : cancel accepte l'emprunteur ou le propriétaire de l'item, et refuse tout autre utilisateur.
- routers/reservations.py : patch_reservation récupère current_user et le transmet à cancel.

---

## Étape 6 — Les tests

Il reste à faire prouver la matrice par votre suite de tests. Si vous n'avez pas branché vos tests sur
la base de test en séance 4 (c'était dans « Pour aller plus loin »), commencez par là : créez la
base, ajoutez `TEST_DATABASE_URL` à votre configuration et les fixtures du cours de la séance 4.

```bash
docker compose exec db createdb -U gearshare gearshare_test
```

Puis, dans `tests/conftest.py`, ajoutez :

- une fixture `bob`, sur le modèle de `alice` ;
- deux fixtures `client_alice` et `client_bob`, qui portent chacune le jeton de leur utilisateur.
  Prenez soin d'en faire **des instances distinctes** du client de test : le cours explique ce
  qui se passe si elles partagent la fixture `client`.

Écrivez ensuite :

- pour chaque ligne de la matrice, y compris les règles que vous y avez ajoutées, trois tests : anonyme, propriétaire, autre utilisateur ;
- un test qui envoie l'`owner_id` de Bob dans le corps avec le jeton d'Alice, et vérifie que
  l'item créé appartient à Alice ;
- un test paramétré sur le login : mauvais mot de passe et email inexistant renvoient le même
  `401` et le même corps ;
- un test du service, sans HTTP, qui vérifie que la suppression de l'item d'un autre lève
  l'exception « accès refusé ».


Les fichiers de tests :

Fichier	| Contenu
|---|---|
test_autorisations.py |	La matrice, ligne par ligne : anonyme (401), propriétaire, autre utilisateur (403), y compris vos règles ajoutées (réserver son propre item, annulation par un tiers, 409 sur un item réservé)
test_auth.py | Inscription, login, le test paramétré « mauvais mot de passe / email inexistant » avec le même 401 et le même corps, et les jetons invalides (malformé, expiré, mauvaise signature, utilisateur disparu)
test_services.py | Les règles testées directement dans les services, sans HTTP (AccesRefuse, ConflitReservation)
test_items.py, test_reservations.py	| Les anciens tests fonctionnels, portés sur la base de test

```ps
========================================== 95 passed, 2 warnings in 3.66s ==========================================
```

```bash
docker compose run --rm backend pytest -v
```

**Une expérience pour juger vos tests** : retirez temporairement `CurrentUser` de la route
`DELETE /items/{id}`, et relancez la suite. Combien de tests échouent ? S'il n'y en a aucun, votre
suite ne protège pas cette route : complétez-la. Remettez ensuite la protection.

4 tests échouent, donc la suite protège bien cette route

---

## Étape 7 — La connexion côté frontend

Le backend sait émettre et vérifier un jeton. Branchez maintenant le frontend, en suivant le cours
(section « Côté frontend »).

1. **Le client d'API.** Ajoutez la connexion et l'inscription à `ApiClient`, et faites passer le
   jeton **en paramètre** à chaque méthode qui en a besoin, plutôt que de le ranger dans
   l'instance : le cours explique pourquoi.
2. **La lecture du cookie.** Une petite dépendance lit le cookie `access_token` de la requête et
   le fournit aux routes.
3. **Les pages de connexion et d'inscription.** Formulaires, routes `GET` et `POST`, schéma
   Post/Redirect/Get. En cas de succès, la connexion pose le cookie : `HttpOnly`, `SameSite=Lax`,
   `Secure` selon `COOKIE_SECURE`, et une durée égale à `expires_in`. En cas d'échec, elle
   réaffiche le formulaire avec l'email saisi, jamais le mot de passe.
4. **La déconnexion.** Un bouton dans un formulaire `POST`, qui supprime le cookie, plutôt qu'un lien.
5. **Le retour après connexion.** La page de connexion accepte un paramètre `suivant` ; vérifiez
   qu'il désigne bien une page de votre site avant d'y rediriger.
6. **Le `401`.** Votre gestionnaire d'exceptions de la séance 4 renvoie vers la page de connexion
   quand le backend répond `401`, et supprime le cookie au passage.
7. **Les formulaires existants.** La réservation et la création d'un item transmettent le jeton.
   Supprimez l'`owner_id` provisoire marqué `# TODO séance 5` en séance 4.
8. **Le gabarit commun.** Il affiche « Se connecter » ou un bouton « Se déconnecter » selon la
   présence du cookie.

**Vérifiez dans le navigateur** :

- connectez-vous, puis ouvrez les outils de développement (onglet *Application* ou *Stockage*,
  rubrique *Cookies*) : le cookie `access_token` est là, avec `HttpOnly` et `SameSite=Lax` ;
- déconnecté, essayez de réserver : vous arrivez sur la page de connexion ;
- ouvrez `http://localhost:8080/connexion?suivant=https://example.com` et connectez-vous : vous
  restez normalement sur votre site ;
- **le test le plus instructif** : connectez-vous en tant qu'Alice dans une fenêtre normale, et en tant que
  Bob dans une fenêtre de navigation privée. Créez un item dans chacune, puis vérifiez en base que
  chaque item a le bon propriétaire.

```bash
docker compose exec db psql -U gearshare -d gearshare -c "SELECT id, titre, owner_id FROM items ORDER BY id DESC LIMIT 5;"
```

Si les deux items appartiennent à la même personne, le jeton est partagé entre les utilisateurs
quelque part dans votre frontend.

- Client d'API (api_client.py) : ajout de login et register. Le jeton est passé en paramètre de chaque appel qui en a besoin, jamais rangé dans api_client. Cette instance est partagée par tous les utilisateurs : y ranger le jeton d'Alice ferait partir ses requêtes au nom de Bob.
- Lecture du cookie : nouveau fichier app/auth.py, avec la dépendance Token et COOKIE_SECURE.
- Connexion et inscription : nouveau routers/auth.py et deux gabarits. Le cookie est HttpOnly, SameSite=Lax, et dure autant que le jeton. En cas d'échec, l'email est réaffiché, jamais le mot de passe.
- Déconnexion : un bouton dans un formulaire POST.
- Paramètre suivant : la fonction chemin_local n'accepte qu'une page du site, ce qui bloque les redirections ouvertes.
- 401 : le gestionnaire de main.py renvoie vers /connexion?suivant=... et supprime le cookie. Un 403 affiche « Vous n'avez pas le droit de faire cette action ».
- Formulaires existants : les deux # TODO séance 5 sont supprimés, et le jeton est transmis. Sans ça, créer un objet depuis le site était cassé : l'owner_id envoyé était refusé avec un 422 par le backend.
- Gabarit commun : affiche « Se connecter / Créer un compte » ou « Se déconnecter ».

---

## Étape 8 — Exploiter vos propres failles

Trois expériences courtes. Le but est de *voir* le problème, pas seulement d'en entendre parler.

### 8.1. Forger un jeton avec un secret faible

Mettez temporairement `JWT_SECRET=secret` dans votre `.env`, puis redémarrez le backend :

```bash
docker compose up -d backend
```

Sur [jwt.io](https://jwt.io), collez le jeton d'Alice, remplacez son `sub` par l'identifiant de
Bob, et saisissez `secret` comme clé de signature. Utilisez le jeton obtenu sur `GET /auth/me`.

8. Qui êtes-vous pour l'API ? Que se passerait-il si votre vrai `JWT_SECRET` était commité dans le
   dépôt ?

L'API nous prend pour Bob alors qu'on a jamais eu son mot de passe. La signature est la seule chose qui garantit qu'un jeton vient du backend, et elle ne vaut que ce que vaut le secret. Si le vrai JWT_SECRET était commité, toute personne qui lit le dépôt pourrait se faire passer pour n'importe quel utilisateur. Il faudrait alors changer le secret immédiatement, ce qui invalide tous les jetons en circulation. Pour générer un vrai secret :

docker compose exec backend python -c "import secrets; print(secrets.token_hex(32))"

Remettez ensuite votre vrai secret, et redémarrez.

### 8.2. Le jeton expiré

Mettez `JWT_EXPIRE_MINUTES=1`, redémarrez, connectez-vous dans le navigateur, attendez un peu plus
d'une minute, puis rechargez une page qui demande d'être connecté. Vous devriez revenir sur la page
de connexion, et `GET /auth/me` avec ce jeton devrait renvoyer `401`. Remettez `60`.

PowerShell affiche une erreur 401. 

### 8.3. L'utilisateur supprimé

Inscrivez un troisième compte, `carol@esiee.fr`, sans lui créer d'item ni de réservation.
Récupérez son jeton, puis supprimez-la en base :

```bash
docker compose exec db psql -U gearshare -d gearshare -c "DELETE FROM users WHERE email = 'carol@esiee.fr';"
```

Rappelez `GET /auth/me` avec son ancien jeton. Attendu : `401`. Si vous obtenez `200` ou `500`,
votre `get_current_user` ne relit pas correctement l'utilisateur en base.

La réponse est aussi 401. Le jeton est toujours correctement signé et pas expiré mais notre get_current_user relit l'utilisateur en base et ne le trouve plus. Donc on ne peut pas faire confiance seulement au contenu du jeton.


| Expérience | Résultat obtenu |
| --- | --- |
8.1 | Jeton d'Alice modifié avec sub = Bob, signé avec secret	200, l'API répond Bob
8.2 | Jeton d'une minute, rappelé 65 s plus tard	401
8.3 | Carol supprimée en base, ancien jeton rappelé	401 (ni 200 ni 500)

---

## Étape 9 — La relecture finale

Avant de rendre, relisez votre code avec cette liste, et corrigez ce qui ne va pas :

- [oui] `JWT_SECRET` hors du code, 32 octets aléatoires ou plus
- [oui] `.env` absent du dépôt **et de 'historique** Git
- [oui] Le frontend ne reçoit pas `JWT_SECRET`
- [oui] Hachage PBKDF2-HMAC-SHA256, 600 000 itérations, sel tiré par `secrets`
- [oui] Comparaison des condensats en temps constant
- [oui] `password_hash` absent de tous les schémas de lecture
- [oui] Payload du JWT limité à `sub`, `iat`, `exp`
- [oui] `exp` présent **et** vérifié
- [oui] Liste explicite d'algorithmes au décodage
- [oui] `get_current_user` relit l'utilisateur en base
- [oui] Même `401` quelle que soit la cause, avec `WWW-Authenticate`
- [oui] Toutes les routes d'écriture protégées
- [oui] L'identité vient du jeton, jamais du corps
- [oui] Propriété vérifiée dans le service, `403` renvoyé
- [oui] Message de login identique pour un email inconnu et un mauvais mot de passe
- [oui] Longueur minimale et maximale du mot de passe
- [oui] Aucun mot de passe dans les logs
- [oui] Jeton passé en paramètre au client d'API, jamais stocké dans l'instance
- [oui] Cookie `HttpOnly`, `SameSite=Lax`, `Secure` configurable
- [oui] Aucune modification par `GET` dans le frontend, déconnexion comprise
- [oui] Paramètre `suivant` limité aux pages du site

Terminez par une recherche de secrets oubliés :

```bash
git grep -niE "secret|password|token" -- '*.py' '*.yml' '*.yaml' | grep -v "settings\.\|password_hash\|hash_password\|verify_password"
git log --all --oneline -- .env
```

Si la première commande affiche encore des lignes, expliquez-les en une phrase ; la seconde
n'affiche normalement rien.

**Résultat de la recherche :** la seconde commande n'affiche rien (`.env` n'a jamais été commité).
Les lignes restantes de la première sont toutes des **noms** de variables, de paramètres ou de
champs (`token`, `password`, `access_token`, `jwt_secret: str`, `secrets.token_bytes`,
`${POSTGRES_PASSWORD}`) : aucune ne contient de valeur secrète, les vraies valeurs viennent du `.env`.

---

## Ce que vous devez me rendre à la fin du TP

Sur le dépôt Git de votre projet :

1. **Inscription et connexion fonctionnelles**, mots de passe hachés en base.
2. **`get_current_user`** et toutes les routes d'écriture protégées ; l'identité tirée du jeton.
3. **La propriété vérifiée** dans les services, avec `403` sur violation.
4. **Les tests** : la matrice d'autorisation, le login et la règle de propriété, qui passent avec
   `docker compose run --rm backend pytest`.
5. **Le frontend connecté** : connexion, inscription, déconnexion, retour à la page de connexion
   sur un `401`, et des formulaires qui transmettent le jeton.
6. **`.env.example` à jour** (avec un `JWT_SECRET` factice) et **`.env` absent du dépôt**.

## Pour aller plus loin

- **Rejeter les champs inconnus** : configurez vos schémas de création pour refuser tout champ
  qu'ils ne déclarent pas. Que renvoie alors le test de l'étape 6 qui envoie un `owner_id` ?
- **Re-hacher au login** : si le condensat stocké utilise moins d'itérations que la valeur
  actuelle, recalculez-le avec le mot de passe que vous venez de vérifier. Écrivez le test qui le
  prouve.
- **L'attaque temporelle sur le login** : mesurez le temps de réponse de `/auth/login` pour un
  email inexistant et pour un mauvais mot de passe. Corrigez l'écart en hachant un mot de passe
  factice quand l'utilisateur n'existe pas, et mesurez à nouveau.
- **Le jeton CSRF** : ajoutez un jeton CSRF à vos formulaires, en plus de `SameSite=Lax`, et
  documentez ce qu'il apporte.
- **Le refresh token** : un jeton d'accès de 15 minutes et un jeton de rafraîchissement de 7 jours,
  stocké en base et révocable. Expliquez ce que cela change en cas de vol de jeton.
- **La limitation de débit** : 5 tentatives de connexion par minute et par adresse IP. Discutez de
  ses limites derrière un proxy.
