# 02 · Partagez partout — `Stégano` · Facile · 50 pts

> Le marketing de DécaFlop a publié l'affiche officielle de la course sur le site
> du sponsor et demande à tout le monde de la « partager partout ! ». L'affiche a
> l'air normale. Elle est quand même un peu lourde pour une simple affiche.

**Connexion :** `http://<CTF-HOST>:8001`

L'affiche est publiée dans l'espace presse de DécaFlop (« Espace presse »).
Téléchargez-la : quelque chose est collé à la fin de l'image. Extrayez-le.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−10)</summary>Un PNG se termine à son bloc <code>IEND</code>. Et s'il reste des octets après ? <code>pngcheck -v</code> vous le dira.</details>
<details><summary>Indice 2 (−20)</summary>Essayez <code>unzip decaflop_poster.png</code> ou <code>binwalk</code>.</details>
