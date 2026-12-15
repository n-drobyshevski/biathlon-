# 01 · Le secret du sponsor — `Web` · Facile · 50 pts

> DécaFlop, sponsor titre du championnat, jure que son site n'a rien à cacher.
> L'équipe a pourtant parlé d'un « espace interne ». Pour un truc interne, ils
> l'ont drôlement bien signalé aux moteurs de recherche.

**Connexion :** `http://<CTF-HOST>:8001`

Trouvez le portail du staff et lisez le flag.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−0)</summary>Regardez le fichier robots.txt et le code source JavaScript de la page.</details>
<details><summary>Indice 2 (−10)</summary>Quel fichier les robots d'indexation lisent-ils avant de parcourir un site ?</details>
<details><summary>Indice 3 (−20)</summary>Ouvrez <code>/robots.txt</code> et allez au chemin qu'il essaie de cacher.</details>
<details><summary>Indice 4 (−50)</summary>Un post-it sur le moniteur de l'accueil indique les identifiants du portail interne : `{{SHARE_USER}} / {{SHARE_PASSWORD}}`. Utilisez-les pour accéder à l'Intranet DécaFlop.</details>
<!-- Hint 4 is the soft-gate safety net (organisers: make it free after 45 min with
     `python3 scripts/ctfd-setup.py --unlock-gate`). {{SHARE_*}} are filled from .env. -->
