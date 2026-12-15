# 13 · Enregistré par confort — `SAP` · Facile · 75 pts

> Sur un portable de l'équipe, l'audit trouve un **raccourci SAP GUI** (`.sap`)
> vers le DFlop ERP. Quelqu'un a coché « enregistrer le mot de passe » pour ne
> plus avoir à le taper. Pratique, et lisible.

**Connexion :** `http://<CTF-HOST>:8020`, partage interne **Intranet DécaFlop**, dossier `IT / Sauvegardes postes / portable-equipe-03` (`dflop_erp.sap`). Identifiants : à retrouver via le défi 01 (cachés sur le site DécaFlop).

Téléchargez le raccourci : il contient un mot de passe enregistré. Retrouvez-le.

Le raccourci vise le système **DFL**, mandant **001** : l'ERP de production de
DécaFlop. C'est le même système que celui de l'export USR02 du défi 09 et du
gateway SAP du défi 14.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−10)</summary>Un raccourci <code>.sap</code> est un simple fichier texte. Ouvrez-le et regardez le champ <code>Password</code>.</details>
<details><summary>Indice 2 (−20)</summary>Le mot de passe enregistré est encodé en Base64. Décodez-le : <code>echo &lt;valeur&gt; | base64 -d</code>.</details>
