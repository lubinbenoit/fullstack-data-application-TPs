# Récap des tests – Étape 5 (autorisations)

TP GearShare – API FastAPI (`http://localhost:8000`), tests réalisés en PowerShell avec la fonction `Test-Api`.

## Résultats

| # | Scénario | Attendu | Obtenu |
|---|---|---|---|
| 1 | Création des comptes Bob et Alice | 201 | 201 |
| 2 | Bob modifie l'item d'Alice | 403 | 403 |
| 3 | Bob supprime l'item d'Alice | 403 | 403 |
| 4 | Suppression sans jeton | 401 | 401 |
| 5 | Suppression d'un id inexistant | 404 | 404 |
| 6 | Alice réserve son propre item | 403 | 403 |
| 7 | Bob réserve l'item d'Alice | 201 | 201 |
| 8 | Alice annule la réservation de Bob | 200 | 200 |
| 9 | Alice supprime un item qui a des réservations | 409 | 409 |

## Preuves terminal

Le préfixe `PS C:\Users\lubin\Documents\Git\fullstack-data-application-2026>` est abrégé en `PS>`.

### Fonction utilitaire

```powershell
PS> function Test-Api($Method, $Url, $Token, $Body) {
>>   $headers = @{}
>>   if ($Token) { $headers.Authorization = "Bearer $Token" }
>>   try {
>>     $r = Invoke-WebRequest -UseBasicParsing -Method $Method -Uri $Url -Headers $headers -ContentType "application/json" -Body $Body
>>     "$($r.StatusCode) $($r.Content)"
>>   } catch {
>>     "$([int]$_.Exception.Response.StatusCode) $($_.ErrorDetails.Message)"
>>   }
>> }
PS> $API = "http://localhost:8000"
```

### 1. Création des comptes

Le premier login d'Alice échoue car son compte n'existait pas encore ; il est créé juste après.

```
PS> Test-Api POST "$API/auth/register" $null '{"email":"bob@esiee.fr","password":"motdepasse-bob","display_name":"Bob"}'
201 {"id":1,"email":"bob@esiee.fr","display_name":"Bob"}

PS> $TOKEN_ALICE = (Invoke-RestMethod -Method Post -Uri "$API/auth/login" -Body @{username="alice@esiee.fr"; password="motdepasse-alice"}).access_token
Invoke-RestMethod : {"detail":"Email ou mot de passe incorrect"}

PS> Test-Api POST "$API/auth/register" $null '{"email":"alice@esiee.fr","password":"motdepasse-alice","display_name":"Alice"}'
201 {"id":2,"email":"alice@esiee.fr","display_name":"Alice"}
```

### 2. Contrôle de propriété (403, 401, 404)

```
PS> Test-Api PATCH "$API/items/$ID" $TOKEN_BOB '{"tarif_jour":1}'
403 {"detail":"Vous n'êtes pas le propriétaire de ce matériel"}

PS> Test-Api DELETE "$API/items/$ID" $TOKEN_BOB
403 {"detail":"Vous n'êtes pas le propriétaire de ce matériel"}

PS> Test-Api DELETE "$API/items/$ID" $null
401 {"detail":"Not authenticated"}

PS> Test-Api DELETE "$API/items/99999" $TOKEN_BOB
404 {"detail":"Item 99999 introuvable"}
```

### 3. Réservations

```
PS> Test-Api POST "$API/reservations" $TOKEN_ALICE "{`"item_id`":$ID,`"date_debut`":`"2027-01-01`",`"date_fin`":`"2027-01-05`"}"
403 {"detail":"Vous ne pouvez pas réserver votre propre matériel"}

PS> Test-Api POST "$API/reservations" $TOKEN_BOB "{`"item_id`":$ID,`"date_debut`":`"2027-01-01`",`"date_fin`":`"2027-01-05`"}"
201 {"id":1,"item_id":1,"date_debut":"2027-01-01","date_fin":"2027-01-05","statut":"active"}
```

### 4. Annulation par le propriétaire de l'item

```
PS> Test-Api PATCH "$API/reservations/1" $TOKEN_ALICE '{"statut":"annulee"}'
200 {"id":1,"item_id":1,"date_debut":"2027-01-01","date_fin":"2027-01-05","statut":"annulee"}
```

### 5. Suppression d'un item qui a des réservations

```
PS> Test-Api DELETE "$API/items/$ID" $TOKEN_ALICE
409 {"detail":"Ce matériel a des réservations : passez-le en indisponible plutôt que de le supprimer"}
```

## Conclusion

Les neuf scénarios renvoient le code HTTP attendu : seul le propriétaire peut modifier, supprimer ou annuler une réservation sur son matériel (403 sinon), l'authentification est exigée (401), les ressources inconnues renvoient 404, on ne peut pas réserver son propre matériel (403), et un item avec réservations ne peut pas être supprimé (409).