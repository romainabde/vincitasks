# Rapport de TP – CI/CD M1

Nom(s) : Romain
Dépôt : https://github.com/romainabde/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Ruleset actif sur la branche par défaut `main`, sans liste de contournement. Je travaille seul sur le dépôt : le nombre d'approbations obligatoires est **0**, parce que GitHub interdit à l'auteur d'une Pull Request de l'approuver lui-même. Une relecture par un voisin sera faite en commentaire.

- **Pull Request obligatoire avant fusion.** Un changement non proposé en revue ne peut plus arriver directement sur `main`.
- **0 approbation requise.** Imposer 1 approbation bloquerait toutes mes PR, puisque je ne peux pas approuver les miennes.
- **Approbations périmées annulées.** Une revue donnée avant un nouveau commit ne couvre plus le code qui a changé ensuite.
- **Conversations résolues avant fusion.** Une remarque de revue encore ouverte empêche de fusionner un point non traité.
- **Force push bloqué.** Personne ne peut réécrire l'historique de `main`.
- **Suppression de la branche interdite.** `main` ne peut pas être effacée par erreur ou par malveillance.
- **Aucune exception (bypass vide).** Aucun compte, y compris le mien, ne peut ignorer ces règles.
- **Approbation supplémentaire pour une PR Copilot non attribuée.** Une PR ouverte par l'agent Copilot exige une relecture humaine. Cette option ne s'applique pas aux PR que je pousse moi-même.

`CODEOWNERS` désigne `@romainabde` comme propriétaire du dépôt et des workflows. Le modèle de Pull Request rappelle le motif du changement, la façon de le tester et l'absence de secret.

### Preuve du refus de push direct

Un commit `test: push direct interdit` sur `main` a été refusé par GitHub (`GH013: Repository rule violations`, `Changes must be made through a pull request`).

![Refus du push direct sur main](captures/etape4-refus-push-direct.png)

### Durée du pipeline avant / après cache

Premier passage, sans cache pip (étape 8) :

- job complet : 9 s
- étape `pip install` : 3 s

Après activation du cache (étape 11) : à compléter. Il restera à comparer le premier passage avec cache et le second.

### Difficultés rencontrées

À compléter en fin de journée.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
