# 06 · Admin résultats — `Web` · Moyen · 125 pts

> Les résultats officiels sont publiés via la page de connexion « Admin résultats »
> de DécaFlop. « Réservé au staff autorisé », dit la page. Le formulaire de
> connexion a visiblement été écrit à la hâte la veille de la course.

**Connexion :** `http://<CTF-HOST>:8006`

Entrez sans identifiants valides. Le flag est sur le tableau de bord, avec une
piste vers l'endroit où se trouvent les *vrais* résultats.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−15)</summary>Que se passe-t-il si vous mettez une apostrophe <code>'</code> dans le nom d'utilisateur ?</details>
<details><summary>Indice 2 (−30)</summary>Contournement d'authentification classique par injection SQL. Essayez le nom d'utilisateur <code>' OR '1'='1' -- </code> (avec l'espace final) et n'importe quel mot de passe.</details>
