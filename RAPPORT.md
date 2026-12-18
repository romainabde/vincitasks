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

### Inventaire des secrets

`gitleaks git -v` a parcouru 25 commits et n'a signalé qu'une fuite.

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
| --- | --- | --- | --- |
| `app/config.py:10` | `generic-api-key` | Vrai secret | La valeur est affectée à `STORAGE_SECRET_ACCESS_KEY`. Ce n'est ni un exemple de documentation ni un jeu de tests. Elle est dans l'historique depuis le commit `a714413`. Empreinte : `a714413bf5dc492684172da76cc29f7672999442:app/config.py:generic-api-key:10`. |

`python -m bandit -r app wsgi.py` signale cinq alertes, dont deux B105 (sévérité basse) :

| Fichier et ligne | Règle | Valeur |
| --- | --- | --- |
| `app/config.py:8` | B105 | `SECRET_KEY = "vinci-super-secret-key-2026"` |
| `app/config.py:10` | B105 | `STORAGE_SECRET_ACCESS_KEY` |

Les deux outils ne trouvent pas les mêmes choses. Le seul point commun est `app/config.py:10`.

gitleaks lit l'historique Git et ne garde une chaîne que si elle ressemble à un jeton connu ou si son entropie est assez haute. `vinci-super-secret-key-2026` est une phrase lisible, donc il l'ignore. L'identifiant d'accès au stockage, lui, a été reconnu plus tard dans ce rapport par la règle `aws-access-token`. Cette citation a été retirée du texte.

Bandit lit le code actuel, pas l'historique. B105 se déclenche quand une chaîne est affectée à une variable dont le nom contient `secret`, `password` ou `token`. D'où l'alerte sur `SECRET_KEY`. `STORAGE_ACCESS_KEY_ID` ne contient aucun de ces mots : Bandit ne la signale pas non plus.

Bandit voit en plus trois failles qui ne sont pas des secrets, invisibles pour gitleaks : B104 sur `wsgi.py:6`, B608 sur `app/routes.py:69` et B506 sur `app/routes.py:77` .

### Procédure de remédiation

Si ces trois valeurs étaient de vrais secrets, l'ordre serait celui-ci.

1. **Révoquer d'abord**. Désactiver `STORAGE_ACCESS_KEY_ID` chez le fournisseur de stockage et faire tourner `STORAGE_SECRET_ACCESS_KEY` et `SECRET_KEY`.
2. **Prévenir.** Le RSSI, le propriétaire du compte de stockage, l'auteur du commit et toute personne qui a cloné le dépôt.
3. **Vérifier l'usage.** Dans les logs du fournisseur , chercher depuis le 16 décembre 2026, date du commit `a714413`, toute requête faite avec cet identifiant : adresse IP inconnue, région inhabituelle, création de ressources. Pour `SECRET_KEY`, contrôler les sessions de l'application si cette clé a servi en production.
4. **Remplacer dans le code.** Lire les nouvelles valeurs depuis les secret d'environnement GitHub, pas depuis `app/config.py`.
5. **Décider de l'historique ensuite seulement.**

Réécrire l'historique retire la chaîne des commits et fait taire gitleaks sur un clone neuf. Ici ce serait un mauvais choix. `main` interdit le force push, les tags `v1.0.0` et `v1.1.0` et les images déjà publiées pointent vers ces commits, et chaque clone local garderait l'ancienne copie.

### gitleaks en CI

Le secret historique de `app/config.py` est ignoré grâce à `.gitleaksignore`. Le job échoue quand même : gitleaks lit l'identifiant AWS cité plus haut dans ce rapport (`RAPPORT.md:127`, règle `aws-access-token`).

### Pre-commit

Le hook gitleaks, installé avec `pre-commit`, refuse un commit qui ajoute `jeton.txt` contenant un faux jeton `ghp_`. Règle `github-pat`, entropie 5,22. Le commit n'est pas créé.

![Refus du commit par gitleaks](captures/jour3-etape4-refus-gitleaks.png)

### Contrôles obligatoires et alertes

La ruleset de `main` exige maintenant `Secrets (gitleaks)`, `Bandit`, `SCA` et `Image`, en plus du lint et des tests. Sur la [PR #15](https://github.com/romainabde/vincitasks/pull/15), ces quatre jobs échouent. SAST (Semgrep) reste vert : il est non bloquant.

![Échec des jobs Security](captures/jour3-etape8-checks-echecs.png)

| Outil         | Règle / Identifiant                                                                                                       | Fichier            | Sévérité                                |
| ------------- | ------------------------------------------------------------------------------------------------------------------------- | ------------------ | --------------------------------------- |
| Bandit        | B104, écoute sur toutes les interfaces                                                                                    | `wsgi.py:6`        | moyenne                                 |
| Bandit        | B608, SQL concaténé                                                                                                       | `app/routes.py:69` | moyenne                                 |
| Bandit        | B506, `yaml.load`                                                                                                         | `app/routes.py:77` | moyenne                                 |
| gitleaks      | `aws-access-token`                                                                                                        | `RAPPORT.md:127`   | secret                                  |
| pip-audit     | `PYSEC-2026-2151`, Flask 3.0.3                                                                                            | `requirements.txt` | correctif en 3.1.3                      |
| pip-audit     | `PYSEC-2026-1860`, `2045`, `3417`, `2046`, `2044`, `2320`, `4312`, Werkzeug 3.0.3                                         | `requirements.txt` | correctifs de 3.0.6 à 3.1.9             |
| pip-audit     | `PYSEC-2026-1475`, `1472`, `1471`, Jinja2 3.1.4                                                                           | `requirements.txt` | correctifs en 3.1.5 et 3.1.6            |
| pip-audit     | `PYSEC-2026-1873`, `1872`, `2275`, requests 2.31.0                                                                        | `requirements.txt` | correctifs de 2.32.0 à 2.33.0           |
| Trivy (image) | `CVE-2026-136270` glibc, `CVE-2026-107494` et `CVE-2026-124709` OpenSSL, `CVE-2026-124851` zstd, `CVE-2026-150246` shadow | image Debian       | haute, 11 occurrences, toutes corrigées |

L'onglet Code scanning de la PR compte 24 alertes Semgrep. Les trois failles applicatives recoupent Bandit. Le reste vise les workflows : tags d'actions non épinglés, cooldown Dependabot absent, et `inputs.version` interpolé dans `run` (`rollback.yml:50`).

### Corrections

Branche `fix/securite`. Les tests de `tests/test_security.py` ont d'abord échoué sur l'ancien code : la recherche `' OR '1'='1` renvoyait la tâche légitime, l'import `!!python/object/apply:os.system` levait une `TypeError` au lieu d'un 400, et `wsgi.py` contenait `debug=True` et `0.0.0.0`.

Après correction, les trois tests passent. La recherche est paramétrée, l'import passe par `yaml.safe_load` et refuse le document, le serveur de développement écoute sur `127.0.0.1` avec `debug=False`. Le test de fumée du rollback reçoit la version par `env`, plus par interpolation dans `run`. L'identifiant qui faisait échouer gitleaks a été retiré de ce texte ; l'occurrence déjà poussée est listée dans `.gitleaksignore`.

### Dépendances

`requirements.txt` passe aux dernières versions sans alerte `pip-audit` : Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, requests 2.34.2, PyYAML 6.0.5, gunicorn 27.0.1. Les 11 tests passent et `pip-audit -r requirements.txt` ne remonte plus rien.

### Exception Trivy

`.trivyignore` contient une exception fictive, entièrement commentée : identifiant `CVE-2026-0000`, justification, validation par le RSSI, expiration le 2027-01-16. Les CVE hautes de l'image ont un correctif, donc aucune n'est ignorée. Le `Dockerfile` lance `apt-get upgrade` au build pour installer ces correctifs Debian (glibc, OpenSSL, zstd, shadow), absents de `python:3.12-slim`.

### Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
| --- | --- | --- | --- | --- |
| R1 | gitleaks sur tout l'historique, et le hook pre-commit | Job `Secrets (gitleaks)` à chaque PR et push sur `main` ; hook local | Échec du job ou du commit ; `.gitleaksignore` pour les secrets déjà révoqués | Une phrase peu entropique passe. La révocation sous 24 h reste manuelle. L'historique garde la valeur. |
| R2 | Pull request obligatoire. L'environnement `production` exige une approbation | Ruleset `main` ; jobs `deploy-production` et `rollback` | Historique de la PR et de la revue d'environnement | 0 approbation : l'auteur peut fusionner et approuver sa propre mise en production. La personne distincte n'est pas imposée. |
| R3 | `pip-audit` et Trivy, seuils HIGH et CRITICAL, `ignore-unfixed: true` | Jobs `SCA` et `Image`, checks obligatoires | Échec du check ; `requirements.txt` à jour | Une CVE haute sans correctif ne bloque pas. Le job CD republie une image sans nouveau scan. |
| R4 | Bandit, sévérité moyenne ou plus, bloquant. Semgrep en rapport | Jobs `Bandit` et `SAST (Semgrep)` | Journal Bandit ; onglet Code scanning | Semgrep ne bloque pas (`continue-on-error`). Bandit ne lit que `app` et `wsgi.py`. |
| R5 | Image `python:3.12-slim`, utilisateur `10001`, scan Trivy de l'image | `Dockerfile` ; job `Image` avant fusion | Échec du check si une CVE haute corrigée est présente | Le scan n'est pas refait dans le job qui pousse vers GHCR. `slim` n'est pas une image minimale type distroless. |
| R6 | SBOM CycloneDX de l'image | Job `Image`, après le scan, même si le scan échoue | Artefact `sbom`, conservé 90 jours | L'artefact disparaît au bout de 90 jours. Il n'est pas attaché au tag publié. |
| R7 | `permissions: {}` puis droits par job. `persist-credentials: false`. `SECRET_KEY` dans l'environnement `production` | Tous les workflows ; `scripts/deploy.sh` | Journaux des jobs ; secret absent du code | Plusieurs actions restent sur un tag mutable. Le coffre est celui de GitHub, pas un coffre externe. |
| R8 | non couverte | — | `.trivyignore` montre le format (identifiant, justification, RSSI, 30 jours) mais la ligne est commentée | Proposition : faire échouer le job si une entrée active n'a pas de `exp:` ou si cette date dépasse 30 jours. |
| R9 | non couverte | — | Aucune. Le DAST est prévu au jour 4 | Proposition : lancer OWASP ZAP sur la recette et bloquer la production tant que ce job n'est pas vert. |
| R10 | Rétention 90 jours de l'artefact SBOM. Journaux GitHub Actions conservés 90 jours par défaut | Job `Image` (`retention-days: 90`) ; réglage du dépôt | Artefact et journaux de la PR | Seul le SBOM fixe la durée dans le workflow. Un réglage du dépôt plus court effacerait les autres preuves. |

## Jour 4 – DAST, non-régression, performance du pipeline
