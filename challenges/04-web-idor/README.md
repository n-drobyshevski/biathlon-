# 04 · Pas votre profil — `Web` · Moyen · 100 pts

> Le portail athlètes de DécaFlop permet à chaque concurrent de consulter son
> propre profil. Vous êtes connecté avec le dossard invité **n° 1042**. Le staff
> et les admins utilisent le même portail, et la rumeur dit que le profil admin
> garde un journal de qui a touché aux listes de départ.

**Connexion :** `http://<CTF-HOST>:8001`, en partant du site DécaFlop : les concurrents
accèdent au portail athlètes depuis la page du championnat (`/triathlon`).

Lisez un profil qui n'est pas le vôtre. Le flag (et un indice important pour
l'enquête) se trouve sur un compte dont le numéro est bien plus bas que le vôtre.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−15)</summary>Regardez l'URL après la connexion. Que contient-elle ?</details>
<details><summary>Indice 2 (−30)</summary>C'est une IDOR. Changez l'identifiant dans <code>/profile/1042</code>. Le staff et les admins ont des numéros bas, comme 1000 ou 1001.</details>
