# 11 · Supprimé, pas effacé — `Web` · Difficile · 150 pts

> Le site de chronométrage de DécaFlop a été mis en ligne en vitesse, directement
> sur le serveur. Quelqu'un a retiré un secret d'export de sa configuration « par
> sécurité » juste avant la mise en ligne. Sur un déploiement fait aussi vite,
> « retiré » veut rarement dire disparu.

**Connexion :** `http://<CTF-HOST>:8011`

Retrouvez le secret d'export retiré de la configuration avant la mise en ligne.
Ce que vous récupérez contenait **plus que le jeton d'export** : lisez-le
jusqu'à la dernière ligne.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−15)</summary>Déployer avec git peut exposer le dépôt. Essayez d'ouvrir <code>/.git/</code>.</details>
<details><summary>Indice 2 (−30)</summary>Copiez-le et traitez-le comme un dépôt : <code>wget -r http://&lt;hôte&gt;:8011/.git/</code> (ou <code>git-dumper</code>), puis <code>git log</code>.</details>
<details><summary>Indice 3 (−50)</summary>Les secrets ont été retirés dans le dernier commit. Regardez celui d'avant : <code>git show HEAD~1:config.py</code>. Il contient le jeton d'export (le flag) <em>et</em> la clé de signature JWT de la Results API, utile pour le défi 10.</details>
