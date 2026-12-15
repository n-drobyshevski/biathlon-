# 05 · La cabine de chronométrage — `Forensics` · Moyen · 100 pts

> La cabine de chronométrage envoie les temps intermédiaires sur le Wi-Fi du staff,
> et sa connexion passe encore en HTTP en clair. Nous avons capturé le trafic
> radio. Voyez ce que la cabine envoyait.

**Connexion :** `http://<CTF-HOST>:8020`, partage interne **Intranet DécaFlop**, dossier `Chronométrage / Captures` (`timing_booth.pcap`). Identifiants : à retrouver via le défi 01 (cachés sur le site DécaFlop).

Téléchargez la capture et retrouvez les identifiants utilisés par la cabine. Le mot de passe est le flag.

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−15)</summary>Ouvrez-la dans Wireshark et regardez les en-têtes des requêtes HTTP.</details>
<details><summary>Indice 2 (−30)</summary>L'authentification HTTP Basic envoie <code>Authorization: Basic &lt;base64&gt;</code>. Décodez le base64 : le format est <code>utilisateur:motdepasse</code>. La cabine a essayé plusieurs fois : gardez les identifiants que le serveur a <b>acceptés</b> (réponse <code>200 OK</code>).</details>
