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

Étape `pip install` du job **Tests (Python 3.12)** :

- sans cache (étape 8) : **3 s**
- premier passage avec cache : **1 s**
- second passage avec cache (re-run) : **3 s**

Sur Python 3.11, la même étape passe de 4 s à 2 s. Le job entier reste du même ordre : environ 27 s puis 29 s au re-run (lint 10 s, tests 8 à 11 s). `requirements-dev.txt` ne contient que pytest et ruff. Restaurer le cache prend autant de temps que de retélécharger ces paquets, donc le total du pipeline ne baisse pas. Le cache serait utile si l'installation durait bien plus longtemps.

### Délai entre le push et l'échec du test

J'ai poussé un commit qui faisait attendre `"ko"` à `test_health` alors que l'API répond `"ok"`. GitHub a reçu le push à 11 h 08 min 31 s et le job s'est terminé en échec à 11 h 08 min 44 s. Il s'est donc écoulé **13 secondes**. Le log indique `AssertionError: assert 'ok' == 'ko'` dans `tests/test_tasks.py`, ligne 4. Les 7 autres tests sont restés verts. L'exécution affichée du job était d'environ 9 s.

Cette durée est le temps pendant lequel l'équipe sait qu'un commit est mauvais avant de le fusionner. À 13 secondes, la correction se fait tout de suite, pendant que l'auteur a encore le changement en tête. Sans pipeline, le même défaut n'est vu qu'en production, comme les deux incidents cités dans le sujet. Plus ce délai est court, moins un changement cassé a de chances d'être fusionné.

### Checks obligatoires

La ruleset de `main` exige maintenant que ces checks passent avant toute fusion : `Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)`. Elle exige aussi que la branche de la PR contienne les derniers commits de `main`.

Preuve : la PR [#7](https://github.com/romainabde/vincitasks/pull/7) casse `test_health` (`"ko"` au lieu de `"ok"`). Le lint est vert, `Tests (Python 3.11)` est en échec, `Tests (Python 3.12)` est annulé parce que la matrice s'arrête au premier échec. Le bouton Merge reste grisé. Cette PR ne doit pas être fusionnée : elle sert de preuve.

### Difficultés rencontrées

Le premier fichier de workflow a été fusionné sans indentation : GitHub a refusé de le lancer. À ce moment les checks n'étaient pas encore obligatoires, donc le merge est passé quand même. Le cache pip n'a pas raccourci le pipeline, les dépendances sont trop peu nombreuses pour que le gain dépasse le temps de restauration du cache.

## Jour 2 – Build, versionnement et déploiement continu

### Test local et taille de l'image

Image `vincitasks:local` construite avec `--build-arg APP_VERSION=0.0.1-local` sur `python:3.12-slim`.

- `curl http://localhost:8000/health` → `{"status":"ok","version":"0.0.1-local"}`
- `docker exec vt id` → `uid=10001(app) gid=10001(app)`

| Variante | Base | Taille |
| --- | --- | --- |
| livrée | `python:3.12-slim` | 197 MB |
| comparaison | `python:3.12` | 1,64 GB |

L'image complète est environ huit fois plus lourde : elle embarque compilateurs et paquets Debian inutiles à l'exécution. L'image livrée reste sur `slim`.

### Image 1.0.0 publiée

Le tag Git `v1.0.0` a lancé le workflow CD. Le paquet GHCR `ghcr.io/romainabde/vincitasks` est public et porte les tags `1.0.0` et `sha-1755104`.

Digest de l'image `1.0.0` : `sha256:COLLE_ICI`.

Un tag est un nom qu'on peut redéplacer vers une autre image. Le digest identifie le contenu exact de cette image et ne change pas si le tag `1.0.0` est réattribué.

### Déploiement recette puis production

La fusion sur `main` (commit `96d01ab`) a lancé le workflow CD. Le job Image a publié `ghcr.io/romainabde/vincitasks@sha256:d1814aa159fdab8ed132da8bcbacad6f3280754b05c20c1261f496630b153b88`. La version écrite dans l'image est `sha-96d01ab` : ce run part d'un push sur `main`, sans tag `v*.*.*`, donc `metadata-action` retient le tag de commit.

La recette a enchaîné toute seule (12 s) et son test de fumée a vérifié cette version. La production est restée en attente : l'environnement exige une revue de `romainabde`.

![Image et recette vertes, production en attente](captures/etape7-attente-approbation.png)

![Revue demandée pour l'environnement production](captures/etape7-revue-production.png)

Après approbation, le même digest a été déployé et le test de fumée a réussi. Le résumé du job indique l'image, la version `sha-96d01ab`, le commit `96d01ab6daca1c8ee4568f6d1a0bd8ac4373d969` et l'auteur `romainabde`.

![Résumé du déploiement production](captures/etape7-resume-production.png)

### Release v1.1.0

Le tag `v1.1.0` a relancé le CD. Après approbation de la production, le job `release` a créé la release GitHub du même nom.

C'est un incrément mineur. La `1.0.0` est la première version livrable. La `1.1.0` ajoute le champ `priorite` (`basse`, `normale`, `haute`), déjà présent depuis le jour 1. Un client qui n'envoie pas ce champ reçoit `normale` : l'ancien comportement reste valide. Ce n'est ni un correctif (`1.0.1`) ni un changement majeur (`2.0.0`).

### Retour arrière vers 1.0.0

La 1.1.0 est déclarée défectueuse à 16 h 07 min 15 s. Le workflow Rollback production, lancé depuis `main` avec la version `1.0.0`, a attendu l'approbation de l'environnement production. Le test de fumée est vert à 16 h 09 min 31 s. Le temps de restauration mesuré est de **2 min 16 s**. Une partie de ce délai vient de la recherche des boutons, pas seulement de l'exécution du job.

Deux façons de le réduire :

- Écrire la procédure à l'avance : lien direct vers Rollback production et version `1.0.0` déjà notée. La recherche dans l'interface disparaît.
- Prévenir tout de suite la personne qui approuve, et réutiliser une image déjà tirée au lieu de la retélécharger sur une machine vierge. L'attente humaine et le `docker pull` sont les deux plus longues étapes.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
