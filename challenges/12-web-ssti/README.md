# 12 · Imprimez le vôtre — `Web` · Difficile · 175 pts

> DécaFlop permet aux finishers de générer un certificat à leur nom. Le
> générateur prend un peu trop au pied de la lettre le nom que vous lui donnez.

**Connexion :** `http://<CTF-HOST>:8012`

Le nom saisi est rendu côté serveur. Faites afficher au serveur quelque chose
qu'il ne devrait pas montrer.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−20)</summary>Mettez <code>{{7*7}}</code> dans le champ du nom. Si le certificat affiche <b>49</b>, le serveur évalue votre saisie comme un modèle (SSTI).</details>
<details><summary>Indice 2 (−40)</summary>C'est un modèle Jinja2. Depuis un modèle, on atteint l'objet de configuration de l'application : <code>{{ config }}</code> l'affiche.</details>
<details><summary>Indice 3 (−70)</summary>Le flag est une clé de la configuration : <code>{{ config['FLAG'] }}</code> (ou <code>{{ config.FLAG }}</code>).</details>
