# 15 · En dur — `SAP` · Moyen · 150 pts

> Dernier constat de l'audit : un rapport ABAP spécifique, `ZDFLOP_RESULT_EXPORT`,
> qui pousse les résultats par RFC. Son jeton d'export n'est « pas versionné »,
> sauf qu'il est bien là, dans la source, simplement pas écrit d'un seul tenant.

**Connexion :** `http://<CTF-HOST>:8020`, partage interne **Intranet DécaFlop**, dossier `Basis SAP / Développements` (`ZDFLOP_RESULT_EXPORT.abap`, avec une courte note `abap_lisezmoi.txt` à côté). Identifiants : à retrouver via le défi 01 (cachés sur le site DécaFlop).

Téléchargez le rapport, lisez-le et retrouvez le jeton d'export. L'ABAP vous est
inconnu ? La **Documentation Technique** de l'intranet a un article « Lire du code
ABAP », et `abap_lisezmoi.txt`, à côté du rapport, donne des conseils de lecture.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−15)</summary>Le jeton complet qu'on trouve avec grep n'est pas celui envoyé en production. Vérifiez quelle branche s'exécute sur <code>DFL</code>, le système de production indiqué dans l'en-tête.</details>
<details><summary>Indice 2 (−25)</summary>Dans la branche de production, cherchez l'instruction CONCATENATE : l'ordre des variables dans CONCATENATE a b c INTO resultat est l'ordre du jeton, pas l'ordre des affectations.</details>
<details><summary>Indice 3 (−30)</summary>Dans la branche de production, le jeton est <code>CONCATENATE lv_k3 lv_k1 lv_k2</code>, et <code>lv_k1</code> passe d'abord par <code>FORM normalize</code>, qui l'inverse (<code>reverse( )</code>). Retournez ce morceau, puis recollez les trois dans cet ordre.</details>
