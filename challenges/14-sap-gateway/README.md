# 14 · Le gateway ouvert — `SAP` · Moyen · 150 pts

> L'audit arrive au **gateway SAP du DFlop ERP**. Son moniteur est accessible
> depuis le réseau de l'événement, et l'équipe Basis n'a jamais pris le temps de
> verrouiller qui peut s'y connecter.

**Connexion :** `http://<CTF-HOST>:8014`

Lisez l'état de sécurité du gateway, puis faites ce qu'une ACL absente vous
permet de faire.

> Ce défi *simule* l'exposition reginfo/secinfo d'un gateway SAP pour une session
> de formation. Il reproduit seulement la fuite d'informations et le contrôle
> d'enregistrement ouvert : aucun vrai protocole RFC ni d'enregistrement n'est en jeu.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−25)</summary>Les listes d'accès <code>reginfo</code>/<code>secinfo</code> du gateway décident quels programmes externes peuvent s'enregistrer. Lisez <code>/sap/gw/reginfo</code> : que signifie une ACL vide ?</details>
<details><summary>Indice 2 (−40)</summary>Sans ACL, n'importe quel programme externe peut s'enregistrer. Enregistrez-en un avec le formulaire du moniteur (nom de programme au choix) : le gateway lui fait confiance.</details>
