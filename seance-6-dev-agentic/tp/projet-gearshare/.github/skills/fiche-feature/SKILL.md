---
name: fiche-feature
description: Rédige la fiche (spec, spécification, PRD, cadrage) d'une nouvelle
  fonctionnalité de GearShare dans docs/features/<nom>/fiche.md, avec user stories et
  critères d'acceptation. À utiliser dès qu'on veut ajouter, cadrer, spécifier ou décrire
  une feature, ou écrire sa spec, avant tout plan ou tout code.
---

# Rédiger une fiche feature

1. Ne rédige rien tout de suite. Pose d'abord des questions, une série à la fois, sur :
   le problème, les utilisateurs, les cas de refus, ce qui est hors périmètre.
   Attends mes réponses avant la série suivante.
2. Lis le code concerné (modèles, services, routers) pour remplir l'évaluation technique.
   Signale explicitement tout prérequis absent de l'existant.
3. Remplis docs/templates/fiche-feature.md et écris le résultat dans
   docs/features/<nom>/fiche.md. Garde toutes les sections du template, dans l'ordre.
4. Dans la section « Options et compromis », propose des options mais laisse la colonne
   « Décision » vide : c'est à moi de trancher.
5. Chaque user story a au moins un critère de refus : non connecté, pas le droit,
   ressource absente, doublon ou donnée invalide, selon ce qui s'applique.
6. Les critères d'acceptation décrivent ce qu'un utilisateur observe, au format
   Given / When / Then. Ils ne mentionnent ni route, ni code HTTP, ni table, ni classe :
   c'est le rôle du plan.
7. Numérote les stories US-01, US-02… et les critères AC-01.1, AC-01.2… : chaque critère
   deviendra un test nommé test_ac_<story>_<critère>_<description>.
8. La section « Hors périmètre » n'est jamais vide.
9. Laisse le statut à « brouillon ». C'est moi qui le passe à « validée ».
10. N'écris ni plan d'implémentation, ni code, ni migration.
11. Termine en listant les questions ouvertes et les points que je dois trancher.