# Fiche feature — Avis sur les prêts terminés

> Les sections 1 à 5 décrivent le **quoi** et le **pourquoi** ; les sections 6 à 8 le **coût** et
> les **décisions**. Rien sur le **comment** détaillé : c'est le rôle du plan d'implémentation.

**Statut** : validée
**Auteurs** : LB, avec l'agent `fiche-feature`
**Date** : 2026-12-04

## 1. Le problème

- Les emprunteurs hésitent à emprunter du matériel à un particulier qu'ils ne connaissent pas :
  rien dans GearShare ne leur permet de savoir si un prêteur est fiable.
- Symétriquement, un prêteur sérieux n'a aucun moyen de le faire savoir : chaque nouvel emprunteur
  le découvre comme un inconnu.
- **Signal** : lors d'une enquête, 6 utilisateurs sur 10 déclarent hésiter à emprunter à un
  inconnu ; plusieurs prêteurs regrettent de ne pas pouvoir « se faire une réputation ».

## 2. L'hypothèse et la métrique

> *Si les emprunteurs peuvent noter un prêt une fois celui-ci terminé, et que la note moyenne du
> prêteur est affichée sur ses annonces, alors les emprunteurs oseront davantage réserver chez des
> prêteurs qu'ils n'ont jamais sollicités.*

- **Métrique** : la part des réservations faites par un emprunteur chez un prêteur qu'il n'a
  jamais sollicité auparavant, comparée sur une même durée avant et après la mise en ligne.

## 3. Les utilisateurs concernés

- **Emprunteur** : veut savoir, avant de réserver, si le prêteur est fiable ; après un prêt, veut
  pouvoir dire comment il s'est passé.
- **Prêteur** (propriétaire du matériel) : veut se constituer une réputation visible ; doit pouvoir
  déclarer qu'un prêt est terminé.
- **Visiteur non connecté** : consulte les annonces et la réputation des prêteurs avant de créer un
  compte.

## 4. User stories et critères d'acceptation

Dans les exemples : Alice prête un vélo ; Bob l'a réservé ; Carol est une autre utilisatrice, sans
lien avec ce prêt.

### US-01 — Clôturer un prêt

En tant que prêteur, je veux déclarer qu'un prêt est terminé afin que l'emprunteur puisse ensuite
donner son avis.

```text
AC-01.1  Given Bob a une réservation active sur le vélo d'Alice
         When  Alice clôture ce prêt
         Then  le prêt apparaît comme terminé

AC-01.2  Given la réservation active de Bob se termine dans trois jours
         When  Alice clôture ce prêt dès aujourd'hui (objet rendu en avance)
         Then  la clôture est acceptée et le prêt apparaît comme terminé

AC-01.3  Given Bob a une réservation active sur le vélo d'Alice
         When  un visiteur non connecté tente de clôturer ce prêt
         Then  il est invité à se connecter et le prêt reste actif

AC-01.4  Given Bob a une réservation active sur le vélo d'Alice
         When  Bob (l'emprunteur) tente de clôturer ce prêt
         Then  la clôture est refusée faute de droit et le prêt reste actif

AC-01.5  Given Bob a une réservation active sur le vélo d'Alice
         When  Carol tente de clôturer ce prêt
         Then  la clôture est refusée faute de droit et le prêt reste actif

AC-01.6  Given la réservation de Bob a été annulée, ou est déjà terminée
         When  Alice tente de la clôturer
         Then  la clôture est refusée et le statut du prêt ne change pas

AC-01.7  Given aucune réservation n'existe avec l'identifiant demandé
         When  Alice tente de la clôturer
         Then  elle est informée que la réservation est introuvable

AC-01.8  Given la réservation active de Bob commence dans une semaine
         When  Alice tente de clôturer ce prêt
         Then  la clôture est refusée : le prêt n'a pas encore commencé
```

### US-02 — Laisser un avis sur un prêt terminé

En tant qu'emprunteur, je veux noter un prêt terminé afin de partager mon expérience avec les
futurs emprunteurs.

```text
AC-02.1  Given le prêt de Bob sur le vélo d'Alice est terminé
         When  Bob donne la note 4 avec le commentaire « Vélo en parfait état »
         Then  l'avis est enregistré

AC-02.2  Given le prêt de Bob est terminé
         When  Bob donne la note 5 sans commentaire
         Then  l'avis est enregistré

AC-02.3  Given le prêt de Bob est terminé
         When  un visiteur non connecté tente de laisser un avis sur ce prêt
         Then  il est invité à se connecter et aucun avis n'est enregistré

AC-02.4  Given le prêt de Bob sur le vélo d'Alice est terminé
         When  Alice (la prêteuse) ou Carol tente de laisser un avis sur ce prêt
         Then  l'avis est refusé faute de droit et aucun avis n'est enregistré

AC-02.5  Given le prêt de Bob est encore actif, ou a été annulé
         When  Bob tente de laisser un avis
         Then  l'avis est refusé car le prêt n'est pas terminé

AC-02.6  Given Bob a déjà laissé un avis sur ce prêt
         When  il tente d'en laisser un second
         Then  le second avis est refusé et le premier reste inchangé

AC-02.7  Given le prêt de Bob est terminé
         When  Bob donne la note 0, 6 ou 3,5
         Then  l'avis est refusé : la note doit être un entier de 1 à 5

AC-02.8  Given le prêt de Bob est terminé
         When  Bob saisit un commentaire de plus de 1 000 caractères
         Then  l'avis est refusé et aucun avis n'est enregistré

AC-02.9  Given aucune réservation n'existe avec l'identifiant demandé
         When  Bob tente de laisser un avis sur elle
         Then  il est informé que la réservation est introuvable
```

### US-03 — Voir la réputation d'un prêteur

En tant qu'emprunteur (ou visiteur), je veux voir la note moyenne d'un prêteur sur ses annonces
afin de décider en confiance de lui emprunter du matériel.

```text
AC-03.1  Given Alice a reçu deux avis, 4 et 5, sur deux objets différents
         When  quelqu'un consulte l'annonce de n'importe quel objet d'Alice
         Then  il voit la note moyenne d'Alice, 4,5 sur 5, et le nombre d'avis, 2

AC-03.2  Given Alice a reçu des avis
         When  un visiteur non connecté consulte l'une de ses annonces
         Then  il voit la même moyenne et le même nombre d'avis qu'un utilisateur connecté

AC-03.3  Given Alice n'a encore reçu aucun avis
         When  quelqu'un consulte l'une de ses annonces
         Then  il voit qu'elle n'a pas encore d'avis (et non une note de 0)

AC-03.4  Given Bob a laissé un avis sur un prêt d'Alice
         When  quelqu'un consulte une annonce d'Alice
         Then  le nom de Bob n'apparaît nulle part dans la réputation affichée

AC-03.5  Given aucun objet n'existe avec l'identifiant demandé
         When  quelqu'un tente d'en consulter l'annonce
         Then  il est informé que l'annonce est introuvable
```

## 5. Hors périmètre

Cette version ne fait **pas**, volontairement :

- la modification ou la suppression d'un avis, par quiconque ;
- la notation de l'emprunteur par le prêteur ;
- la modération et le signalement d'avis abusifs ;
- la réponse du prêteur à un avis ;
- les notifications (prêt clôturé, nouvel avis reçu) ;
- la clôture automatique d'un prêt après sa date de fin ;
- un délai maximal pour laisser un avis ;
- l'affichage du nom de l'auteur d'un avis.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Nouvelle table des avis, liée à une réservation : note entière contrainte entre 1 et 5 (`CHECK`), commentaire optionnel limité à 1 000 caractères, **un seul avis par réservation** (`UNIQUE` sur la réservation), date de création. Une migration Alembic. Le statut `terminee` existe déjà dans la contrainte `statut_valide` des réservations : rien à migrer de ce côté. |
| Modèle métier (règles, où elles sont vérifiées) | Dans les services : clôture réservée au propriétaire de l'objet et à une réservation `active` ; avis réservé à l'emprunteur, sur une réservation `terminee`, une seule fois. Calcul de la moyenne et du nombre d'avis du prêteur, toutes annonces confondues. |
| API (routes, codes de statut) | Une action de clôture d'une réservation ; une route de création d'avis ; la lecture d'une annonce enrichie de la réputation du propriétaire (moyenne, nombre). Aujourd'hui, la modification d'une réservation n'accepte que le statut `annulee`. |
| Autorisation (qui a le droit de quoi) | Clôturer : propriétaire de l'objet uniquement. Laisser un avis : emprunteur de la réservation uniquement. Voir la réputation : public. L'identité vient toujours du jeton. |
| Frontend (écrans, formulaires) | Bouton « Clôturer » sur les réservations actives, visible par le prêteur, en `POST`. Formulaire d'avis (note, commentaire) pour l'emprunteur sur un prêt terminé. Affichage de la moyenne et du nombre d'avis sur la page d'une annonce. |
| **Prérequis absents de l'existant** | **⚠️ Aucun code ne fait passer une réservation au statut `terminee`** : le service ne sait qu'annuler, et le schéma de modification n'accepte que `annulee`. Sans clôture (US-01), aucun avis (US-02) ne pourra jamais être déposé. Par ailleurs, il n'existe pas de page « mes réservations » : le seul endroit où un emprunteur voit ses prêts est la page de l'objet, où la liste des réservations n'est affichée qu'aux utilisateurs connectés. |

### 6.2. Risques

- **Sécurité** : un avis déposé par quelqu'un d'autre que l'emprunteur fausserait la réputation ;
  l'identité doit venir du jeton. Une clôture par l'emprunteur lui permettrait de noter un prêt
  qui n'a pas eu lieu. Un prêteur pourrait gonfler sa réputation avec des comptes complices : non
  traité dans ce MVP (modération hors périmètre).
- **Données existantes** : les réservations passées sont toutes encore `active` ; elles ne pourront
  être notées qu'après une clôture manuelle par le prêteur. Aucune reprise de données n'est prévue.
  La suppression d'un objet réservé est déjà refusée, ce qui protège les avis liés.
- **Performance** : la moyenne est calculée à chaque affichage d'une annonce, par une agrégation sur
  les avis des réservations des objets du prêteur. Négligeable aux volumes actuels ; à surveiller
  si la réputation est un jour affichée dans la liste des annonces.

### 6.3. Taille estimée

**M** : une nouvelle table et sa migration, une transition de statut, deux règles d'autorisation,
un calcul agrégé, et trois modifications d'écran ; chaque partie est simple, mais elles touchent
toutes les couches.

## 7. Options et compromis

Une ligne par choix structurant. La colonne « Décision » est remplie par vous, pas par l'agent.

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment un prêt devient-il terminé ? | Le prêteur le clôture explicitement | Automatiquement après la date de fin (ou confirmation du retour par l'emprunteur) | **A** : c'est le prêteur qui sait que l'objet lui a été rendu. |
| Peut-on clôturer avant la date de fin ? | Oui, dès que l'objet est rendu | Non, seulement à partir de la date de fin | **A** : un objet peut être rendu en avance. Mais pas avant la date de début (AC-01.8). |
| Sur quoi porte la réputation affichée ? | Sur le prêteur, toutes annonces confondues | Sur l'objet seul | **A** : l'hésitation porte sur la personne, pas sur l'objet. |
| Qui peut laisser un avis ? | L'emprunteur seulement | L'emprunteur et le prêteur (notation croisée) | **A** : le problème mesuré est la confiance des emprunteurs ; notation croisée en backlog. |
| Un avis est-il modifiable ? | Non, définitif | Oui, pendant un délai | **A** : plus simple, et évite les pressions pour faire changer un avis. |
| Comment garantir « un seul avis par réservation » ? | Contrainte d'unicité en base, en plus de la vérification dans le service | Vérification dans le service seulement | **A** : la base garantit la règle même en cas de double envoi simultané. |
| Moyenne et nombre d'avis | Calculés à la lecture | Stockés et mis à jour à chaque avis | **A** : pas de donnée dupliquée à maintenir ; volume faible. |
| Où l'emprunteur dépose-t-il son avis ? | Sur la page de l'objet, à côté de sa réservation terminée | Sur une nouvelle page « mes réservations » | **A** : la page existe déjà ; « mes réservations » est en V2. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 (clôturer un prêt), US-02 (laisser un avis), US-03 (voir la réputation du prêteur
  sur une annonce).
- **V2** : liste des avis avec leurs commentaires sur la page du prêteur ; réputation affichée dans
  la liste des annonces ; page « mes réservations » ; délai pour laisser un avis.
- **Plus tard / backlog** : notation de l'emprunteur par le prêteur ; réponse du prêteur ;
  modération et signalement ; notifications ; clôture automatique.

## 9. Questions ouvertes

Toutes tranchées le 2026-12-04 :

- **Longueur maximale du commentaire** : 1 000 caractères.
- **Commentaires affichés dans le MVP** : non ; ils sont enregistrés, leur affichage est en V2.
- **Clôture d'un prêt qui n'a pas commencé** : refusée (AC-01.8).
- **Arrondi de la moyenne** : une décimale (4,5).
