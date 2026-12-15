# 07 · La clé USB de l'arbitre — `Forensics` · Moyen · 125 pts

> Un arbitre a oublié sa clé USB dans la cabine de chronométrage. Il jure avoir
> « tout supprimé de sensible ». Supprimer un fichier n'efface pas ses octets :
> le système oublie seulement où ils sont. Nous avons fait une image de la clé.
> Récupérez ce qui a été effacé.

**Connexion :** `http://<CTF-HOST>:8020`, partage interne **Intranet DécaFlop**, dossier `Arbitrage / Pièces` (`referee_usb.img`). Identifiants : à retrouver via le défi 01 (cachés sur le site DécaFlop).

Téléchargez l'image disque. Un fichier en a été supprimé. Récupérez-le et lisez le flag.
(Chercher le flag avec grep ne marchera pas : les octets utiles ne sont pas du texte.)

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−15)</summary>Deux approches. Le file carving retrouve des fichiers à leurs octets magiques dans les données brutes. Et la clé est un vrai système de fichiers FAT16 : les outils d'investigation savent lister les entrées supprimées.</details>
<details><summary>Indice 2 (−30)</summary><code>binwalk -e referee_usb.img</code> ou <code>foremost referee_usb.img</code>. Cherchez un PNG intégré, extrayez-le et ouvrez-le. Ou avec The Sleuth Kit : <code>fls -rd referee_usb.img</code> liste les fichiers supprimés, puis <code>icat referee_usb.img &lt;inode&gt; &gt; out.png</code>.</details>
