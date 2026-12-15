# 03 · En transition — `Forensics` · Facile · 75 pts

> DécaFlop a publié sur son site une photo prise par son équipe de course. Une
> photo d'événement comme une autre, mais un appareil photo se souvient de plus
> de choses qu'il n'en montre, et beaucoup de sites publient les photos sans
> jamais effacer ces informations. Quand et *où* a-t-elle été prise, et par qui ?

**Connexion :** `http://<CTF-HOST>:8001`

La photo est publiée dans la rubrique « Actualités » de DécaFlop. Enregistrez
l'original en pleine taille et lisez ses métadonnées : le flag s'y trouve.
(L'horodatage, la position GPS et la signature du photographe serviront plus
tard : notez-les.)

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−10)</summary>Les photos portent des métadonnées EXIF. Un site les retire rarement.</details>
<details><summary>Indice 2 (−25)</summary><code>exiftool transition_shot.jpg</code> : regardez les champs Image Description, Artist, Date/Time et GPS.</details>
