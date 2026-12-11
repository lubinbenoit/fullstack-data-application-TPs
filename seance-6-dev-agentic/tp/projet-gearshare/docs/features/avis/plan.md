# Plan d'implémentation — Avis sur les prêts terminés

> Le plan part d'une fiche **validée** et ne porte que sur le MVP. Chaque étape doit pouvoir être
> implémentée, testée et relue seule, en laissant l'application dans un état qui marche.

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (clôturer un prêt), US-02 (laisser un avis),
  US-03 (voir la réputation d'un prêteur).
- Hors plan (renvoyé à une itération suivante) : affichage des commentaires, réputation dans la
  liste des annonces, page « mes réservations », délai pour laisser un avis, et tout le
  « Hors périmètre » de la fiche (modification d'avis, notation de l'emprunteur, modération,
  réponse du prêteur, notifications, clôture automatique).

## 2. Décisions retenues

**Reprises de la fiche (section 7 et 9)** : clôture explicite par le prêteur, possible avant la date
de fin mais pas avant la date de début ; un avis par réservation, par l'emprunteur seul, définitif ;
note entière de 1 à 5, commentaire optionnel de 1 000 caractères au plus ; réputation du prêteur
toutes annonces confondues, calculée à la lecture, arrondie à une décimale ; formulaire d'avis sur
la page de l'objet ; commentaires non affichés dans le MVP.

**Décisions techniques prises en écrivant le plan** (à valider) :

- **Clôture** : route dédiée `POST /reservations/{id}/cloture`, plutôt qu'élargir le `PATCH`
  existant (qui n'accepte que `"annulee"`). Action distincte avec sa propre règle d'accès
  (propriétaire seul, alors que l'annulation est ouverte à l'emprunteur).
- **Avis** : `POST /reservations/{id}/avis`, corps `{note, commentaire}` en `extra="forbid"`.
  La réservation vient de l'URL, l'auteur du jeton (aucun champ d'identité dans le corps).
- **Réputation** : `GET /items/{id}` renvoie un propriétaire enrichi (`note_moyenne`, `nb_avis`)
  via un nouveau schéma `ItemDetailRead`. `GET /items` (liste) reste inchangé, pour ne pas faire
  une agrégation par ligne.
- **Réservation** : `ReservationRead` gagne un booléen `a_un_avis`, pour que le frontend n'affiche
  pas le formulaire d'avis une seconde fois.
- **Codes** : `403` (`AccesRefuse`) pas le bon utilisateur ; `409` (`ConflitReservation`)
  réservation dans le mauvais statut, prêt pas commencé, avis en double ; `422` note ou commentaire
  invalide ; `404` (`RessourceIntrouvable`) réservation ou objet inexistant. Aucune nouvelle
  exception métier : la table de traduction de `app/main.py` ne change pas.
- **Doublon simultané** : le service vérifie l'absence d'avis, et la contrainte `UNIQUE` tranche en
  cas de course ; le service traduit alors l'`IntegrityError` en `ConflitReservation`.
- **Frontend** : le frontend appelle `GET /auth/me` quand un jeton est présent, **uniquement pour
  l'affichage** (montrer « Clôturer » au propriétaire). Les droits restent décidés par le backend :
  un refus s'affiche en message.

## 3. Étapes

Une étape = un commit. L'étape 1 est le prérequis signalé par la fiche (aucun code ne termine une
réservation aujourd'hui) ; les suivantes vont de la base vers le frontend.

### Étape 1 — Clôturer une réservation (prérequis)

- **Objectif** : le propriétaire de l'objet peut faire passer une réservation `active` et commencée
  au statut `terminee`.
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_ac_01_cloture.py` (nouveau)
- **Changements** :
  - `ReservationService.cloturer(reservation_id, *, current_user_id)` : `RessourceIntrouvable` si
    absente ; `AccesRefuse` si `current_user_id` n'est pas `reservation.item.owner_id` ;
    `ConflitReservation` si le statut n'est pas `active` ; `ConflitReservation` si
    `date_debut > date.today()` ; sinon `statut = "terminee"`.
  - Route `POST /reservations/{reservation_id}/cloture`, `CurrentUser` obligatoire (déjà imposé par
    la dépendance du router), réponse `ReservationRead`.
  - Fixture `reservation_bob_en_cours` : réservation active de Bob sur `item_velo`, dates calculées
    à partir de `date.today()` (début il y a 2 jours, fin dans 3 jours). La fixture existante
    `reservation_bob` (septembre 2027) sert de « prêt pas encore commencé ».
- **Tests à écrire** :
  - `test_ac_01_1_proprietaire_cloture_pret_actif` : 200, statut `terminee`, relu en base
  - `test_ac_01_2_cloture_avant_date_de_fin_acceptee`
  - `test_ac_01_3_anonyme_ne_peut_pas_cloturer` : 401, statut inchangé
  - `test_ac_01_4_emprunteur_ne_peut_pas_cloturer` : 403, statut inchangé
  - `test_ac_01_5_tiers_ne_peut_pas_cloturer` : 403 (Carol), statut inchangé
  - `test_ac_01_6_reservation_annulee_ou_terminee_non_cloturable` : paramétré, 409
  - `test_ac_01_7_reservation_inexistante_introuvable` : 404
  - `test_ac_01_8_pret_pas_commence_non_cloturable` : 409
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.8
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v -k "ac_01"
  docker compose run --rm backend pytest
  ```

### Étape 2 — Table `avis` et migration

- **Objectif** : la base sait stocker un avis et garantit elle-même la note et l'unicité.
- **Fichiers touchés** :
  - `backend/app/models/avis.py` (nouveau)
  - `backend/app/models/reservation.py`
  - `backend/app/models/__init__.py`
  - `backend/alembic/versions/<revision>_table_avis.py` (nouveau, autogénéré puis relu)
  - `backend/tests/test_avis_contraintes.py` (nouveau)
- **Changements** :
  - Modèle `Avis` : `id` (BigInteger), `reservation_id` (FK `reservations.id`, non nul),
    `note` (SmallInteger, non nul), `commentaire` (String(1000), nullable),
    `created_at` (`server_default=func.now()`).
  - Contraintes nommées : `UniqueConstraint("reservation_id", name="uq_avis_reservation")`,
    `CheckConstraint("note BETWEEN 1 AND 5", name="note_entre_1_et_5")`.
  - Relation `Reservation.avis` (un à un, `uselist=False`) et son inverse `Avis.reservation`.
  - Migration : `create_table("avis", ...)` en `upgrade`, `drop_table("avis")` en `downgrade`.
    Aucune migration existante n'est modifiée ; aucune table existante n'est touchée.
- **Tests à écrire** :
  - `test_contrainte_unique_un_avis_par_reservation` : un second `Avis` sur la même réservation
    lève `IntegrityError`
  - `test_contrainte_check_note_hors_bornes` : note 0 et 6 lèvent `IntegrityError`
- **Critères d'acceptation couverts** : aucun directement (garde-fous en base de AC-02.6 et AC-02.7)
- **Vérification** :

  ```bash
  docker compose run --rm backend alembic revision --autogenerate -m "table avis"
  docker compose run --rm migrate
  docker compose run --rm backend alembic downgrade -1
  docker compose run --rm backend alembic upgrade head
  docker compose run --rm backend pytest
  ```

### Étape 3 — Laisser un avis

- **Objectif** : l'emprunteur d'un prêt terminé peut déposer un avis, une seule fois.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py` (nouveau)
  - `backend/app/schemas/reservation.py`
  - `backend/app/repositories/avis.py` (nouveau)
  - `backend/app/services/avis.py` (nouveau)
  - `backend/app/routers/reservations.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_ac_02_avis.py` (nouveau)
- **Changements** :
  - Schémas : `AvisCreate` (`note: int = Field(ge=1, le=5)`,
    `commentaire: str | None = Field(default=None, max_length=1000)`, `extra="forbid"`) ;
    `AvisRead` (`id`, `reservation_id`, `note`, `commentaire`, `created_at`, sans auteur).
  - `ReservationRead` : champ `a_un_avis: bool` (vrai si `reservation.avis` existe).
  - `AvisRepository` : `get_by_reservation`, `add` (avec `flush`).
  - `AvisService.creer(reservation_id, data, *, current_user_id)` : `RessourceIntrouvable` si la
    réservation est absente ; `AccesRefuse` si `current_user_id != reservation.borrower_id` ;
    `ConflitReservation` si le statut n'est pas `terminee` ; `ConflitReservation` si un avis
    existe déjà (et sur `IntegrityError`).
  - Route `POST /reservations/{reservation_id}/avis`, 201, réponse `AvisRead`.
  - Fixture `pret_bob_termine` : réservation de Bob sur `item_velo` au statut `terminee`.
- **Tests à écrire** :
  - `test_ac_02_1_emprunteur_laisse_avis_avec_commentaire` : 201, avis relu en base
  - `test_ac_02_2_avis_sans_commentaire` : 201, `commentaire` nul
  - `test_ac_02_3_anonyme_ne_peut_pas_laisser_avis` : 401, aucun avis en base
  - `test_ac_02_4_preteur_ou_tiers_ne_peut_pas_laisser_avis` : paramétré Alice / Carol, 403
  - `test_ac_02_5_pret_actif_ou_annule_non_notable` : paramétré, 409
  - `test_ac_02_6_avis_en_double_refuse` : 409, le premier avis est inchangé
  - `test_ac_02_7_note_hors_bornes_refusee` : paramétré 0 / 6 / 3.5, 422
  - `test_ac_02_8_commentaire_trop_long_refuse` : 1 001 caractères, 422
  - `test_ac_02_9_reservation_inexistante_introuvable` : 404
  - `test_owner_id_ou_auteur_dans_le_corps_refuse` : un champ d'identité envoyé donne 422
  - test de service sans HTTP : `AvisService.creer` par Carol lève `AccesRefuse`
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.9
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v -k "ac_02"
  docker compose run --rm backend pytest
  ```

### Étape 4 — Réputation du prêteur sur une annonce

- **Objectif** : la page d'une annonce renvoie la note moyenne et le nombre d'avis de son
  propriétaire, toutes annonces confondues.
- **Fichiers touchés** :
  - `backend/app/repositories/avis.py`
  - `backend/app/services/item.py`
  - `backend/app/schemas/user.py`
  - `backend/app/schemas/item.py`
  - `backend/app/routers/items.py`
  - `backend/tests/test_ac_03_reputation.py` (nouveau)
- **Changements** :
  - `AvisRepository.reputation(owner_id) -> tuple[float | None, int]` : une requête
    `AVG(note), COUNT(*)` sur `avis` joint à `reservations` et `items`, filtrée sur
    `items.owner_id`.
  - Schémas : `OwnerReputationRead(OwnerRead)` avec `note_moyenne: float | None` (arrondie à une
    décimale, `None` sans avis) et `nb_avis: int` ; `ItemDetailRead(ItemRead)` avec
    `owner: OwnerReputationRead`.
  - `ItemService.get_detail(item_id)` : l'item et la réputation de son propriétaire.
  - `GET /items/{item_id}` passe à `response_model=ItemDetailRead` ; route publique, inchangée côté
    accès. `GET /items` inchangé.
- **Tests à écrire** :
  - `test_ac_03_1_moyenne_et_nombre_toutes_annonces` : avis 4 et 5 sur deux objets d'Alice,
    `note_moyenne == 4.5` et `nb_avis == 2` sur chacune des deux annonces
  - `test_ac_03_2_reputation_visible_anonyme` : même réponse en anonyme et connecté
  - `test_ac_03_3_sans_avis_pas_de_note` : `note_moyenne` nul, `nb_avis == 0`
  - `test_ac_03_4_nom_auteur_absent` : ni le nom ni l'id de Bob dans la réponse
  - `test_ac_03_5_annonce_inexistante_introuvable` : 404
- **Critères d'acceptation couverts** : AC-03.1 à AC-03.5
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -v -k "ac_03"
  docker compose run --rm backend pytest
  ```

### Étape 5 — Frontend : clôturer, noter, afficher la réputation

- **Objectif** : les trois parcours sont utilisables dans le navigateur.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - `ApiClient` : `me(token)`, `cloturer_reservation(token, reservation_id)`,
    `creer_avis(token, reservation_id, note, commentaire)` ; jeton toujours passé en paramètre.
  - Routes `POST /reservations/{id}/cloture` et `POST /reservations/{id}/avis`, en
    Post/Redirect/Get vers `/items/{item_id}?message=...` ; `401` laissé au gestionnaire global ;
    `403`, `409` et `422` traduits en messages (`cloture`, `avis_enregistre`, `interdit`,
    `deja_note`, `avis_invalide`).
  - `render_item_detail` : appelle `me(token)` si un jeton est présent, pour l'affichage seulement.
  - `detail.html` : « Note du prêteur : 4,5 / 5 (2 avis) » ou « Pas encore d'avis » ; bouton
    « Clôturer » (formulaire `POST`) sur les réservations actives si l'utilisateur est le
    propriétaire ; formulaire d'avis (note 1 à 5, commentaire) sur les réservations terminées sans
    avis, si l'utilisateur connecté n'est pas le propriétaire.
- **Tests à écrire** : aucun test automatique (le frontend n'a pas de suite) ; recette manuelle de
  la section 6.
- **Critères d'acceptation couverts** : parcours utilisateur de AC-01.1, AC-02.1, AC-03.1 à
  AC-03.3 (déjà prouvés côté API aux étapes 1, 3 et 4)
- **Vérification** :

  ```bash
  docker compose up -d --build
  docker compose run --rm backend pytest
  ```

  puis la recette manuelle (section 6).

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_proprietaire_cloture_pret_actif` | 1 |
| AC-01.2 | `test_ac_01_2_cloture_avant_date_de_fin_acceptee` | 1 |
| AC-01.3 | `test_ac_01_3_anonyme_ne_peut_pas_cloturer` | 1 |
| AC-01.4 | `test_ac_01_4_emprunteur_ne_peut_pas_cloturer` | 1 |
| AC-01.5 | `test_ac_01_5_tiers_ne_peut_pas_cloturer` | 1 |
| AC-01.6 | `test_ac_01_6_reservation_annulee_ou_terminee_non_cloturable` | 1 |
| AC-01.7 | `test_ac_01_7_reservation_inexistante_introuvable` | 1 |
| AC-01.8 | `test_ac_01_8_pret_pas_commence_non_cloturable` | 1 |
| AC-02.1 | `test_ac_02_1_emprunteur_laisse_avis_avec_commentaire` | 3 |
| AC-02.2 | `test_ac_02_2_avis_sans_commentaire` | 3 |
| AC-02.3 | `test_ac_02_3_anonyme_ne_peut_pas_laisser_avis` | 3 |
| AC-02.4 | `test_ac_02_4_preteur_ou_tiers_ne_peut_pas_laisser_avis` | 3 |
| AC-02.5 | `test_ac_02_5_pret_actif_ou_annule_non_notable` | 3 |
| AC-02.6 | `test_ac_02_6_avis_en_double_refuse` | 3 |
| AC-02.7 | `test_ac_02_7_note_hors_bornes_refusee` | 3 |
| AC-02.8 | `test_ac_02_8_commentaire_trop_long_refuse` | 3 |
| AC-02.9 | `test_ac_02_9_reservation_inexistante_introuvable` | 3 |
| AC-03.1 | `test_ac_03_1_moyenne_et_nombre_toutes_annonces` | 4 |
| AC-03.2 | `test_ac_03_2_reputation_visible_anonyme` | 4 |
| AC-03.3 | `test_ac_03_3_sans_avis_pas_de_note` | 4 |
| AC-03.4 | `test_ac_03_4_nom_auteur_absent` | 4 |
| AC-03.5 | `test_ac_03_5_annonce_inexistante_introuvable` | 4 |

## 5. Migration et retour arrière

- **Réversible** : oui. Le `downgrade` supprime la table `avis` ; aucune autre table n'est modifiée.
  Le statut `terminee` existait déjà dans la contrainte `statut_valide` : rien à migrer.
- **Données existantes** : aucune n'est transformée. Les réservations passées restent `active`
  jusqu'à leur clôture manuelle par le prêteur.
- **Annuler la feature après livraison** : revenir sur le commit, puis
  `alembic downgrade -1`. Les avis déposés sont alors **perdus** : exporter la table `avis`
  avant si on veut les garder. Les réservations passées à `terminee` le restent, ce qui est
  compatible avec l'ancien code (statut déjà autorisé, simplement jamais utilisé).

## 6. Recette manuelle

Avec Alice (prêteuse) dans une fenêtre normale et Bob (emprunteur) dans une fenêtre privée :

1. Alice crée un objet. Sa page affiche « Pas encore d'avis ».
2. Bob réserve cet objet avec une date de début **passée ou aujourd'hui** (sinon la clôture sera
   refusée, AC-01.8).
3. Bob ne voit pas de bouton « Clôturer ». Alice le voit, clique : la réservation passe à
   « terminee ».
4. Bob voit le formulaire d'avis sur cette réservation, donne 4 avec un commentaire : message
   « Avis enregistré », le formulaire disparaît.
5. La page de l'objet affiche « Note du prêteur : 4 / 5 (1 avis) », y compris déconnecté, et le nom
   de Bob n'apparaît pas.
6. Alice tente de noter sa propre réservation terminée (en renvoyant le formulaire) : message de
   refus, aucun avis ajouté.
7. Vérifier en base :

   ```bash
   docker compose exec db psql -U gearshare -d gearshare -c "SELECT * FROM avis;"
   ```
