# 09 · Qui a truqué la course ? — `SAP` · Difficile · 250 pts · 🏁 FINALE

> La table des résultats `ZRACE_RESULT` du SAP DFlop ERP a été modifiée la veille
> de la finale. L'équipe Basis a exporté la table des utilisateurs du système,
> **USR02** : chaque compte, sa dernière connexion et son hachage de mot de passe
> (ancien et faible). Prouvez qui a fait le coup.

**Connexion :** `http://<CTF-HOST>:8020`, partage interne **Intranet DécaFlop**. Les fichiers sont répartis dans plusieurs dossiers : `Basis SAP / Exports` (`SAP_USR02_export.csv`, `sap_hint.txt`), `IT / Outils` (`wordlist.txt`) et `Direction de course / Dossier incident` (`case_file.zip`). Identifiants : à retrouver via le défi 01 (cachés sur le site DécaFlop).

Cet export vient du système **DFL**, mandant **001** : le même ERP de production
que celui visé par le raccourci SAP GUI enregistré du défi 13.

1. Trouvez le compte dont la **dernière connexion** correspond à la fenêtre du
   sabotage (recoupez avec l'horodatage de la photo de transition, défi 03).
2. Cassez l'ancien hachage du mot de passe de ce compte (voir `sap_hint.txt`).
3. Le mot de passe retrouvé ouvre **`case_file.zip`** (dans `Direction de course / Dossier incident`),
   qui contient le flag final et nomme le saboteur.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−25)</summary>Dans USR02, les colonnes <code>TRDAT</code>/<code>LTIME</code> donnent la date et l'heure de dernière connexion. Quel utilisateur s'est connecté le 2026-11-01 vers 18:42 ?</details>
<details><summary>Indice 2 (−40)</summary>Ici, <code>BCODE</code> vaut MD5(MAJUSCULES(mot de passe)). Cassez le hachage de VLINDQVIST avec <code>wordlist.txt</code> en mettant chaque mot en majuscules : <code>hashcat -m 0 -j u hash.txt wordlist.txt</code> ou <code>john --format=Raw-MD5 --wordlist=wordlist.txt --rules=:u hash.txt</code>.</details>
<details><summary>Indice 3 (−70)</summary>Le mot de passe cassé est <code>CHIP7</code>. Lancez <code>unzip -P CHIP7 case_file.zip</code>.</details>
<details><summary>Indice 4 (−75)</summary>Le hash BCODE utilise MD5(MOT_DE_PASSE_EN_MAJUSCULES). Utilisez la wordlist courte /usr/share/wordlists/sap_default.txt dans le terminal. Ne lancez PAS rockyou.txt.</details>
