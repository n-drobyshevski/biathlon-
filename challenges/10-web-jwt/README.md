# 10 · Identifiants forgés — `Web` · Difficile · 175 pts

> Pendant l'audit post-incident, l'équipe découvre la **Results API** de DécaFlop,
> le service JSON qui remplace l'ancienne admin web des résultats. Elle délivre un
> jeton de session à qui le demande, et les résultats officiels sont « réservés à
> l'admin ». Un jeton invité ne suffit pas.

**Connexion :** `http://<CTF-HOST>:8010`

Obtenez un jeton invité sur `/api/token`, puis accédez à `/api/results` en tant
qu'**admin**. Il vous faudra forger votre propre jeton.

_Autre piste : la clé de signature a peut-être fuité ailleurs dans l'infrastructure
de DécaFlop. La trouver là vous évite de la casser, mais il faut toujours forger
le jeton admin et appeler l'API vous-même._

**Format du flag :** `TRIATHLON{...}`

<details><summary>Indice 1 (−20)</summary>Le jeton a trois parties séparées par des points (<code>header.payload.signature</code>), encodées en base64url. La charge utile contient un <code>role</code>. Décodez-la.</details>
<details><summary>Indice 2 (−40)</summary>Il est signé en <b>HS256</b>, qui utilise un seul secret partagé. Cassez-le hors ligne : <code>jwt_tool &lt;jeton&gt; -C -d wordlist.txt</code> ou <code>hashcat -m 16500 token.txt wordlist.txt</code>. Signez ensuite une charge utile avec <code>role:admin</code>.</details>
<details><summary>Indice 3 (−50)</summary>Le secret HS256 est faible. Essayez la wordlist /usr/share/wordlists/jwt_secrets.txt avec hashcat -m 16500, ou récupérez-le depuis le .git de la mission 11.</details>
<details><summary>Indice 4 (−70)</summary>Le secret est <code>DecaFlop2026</code>. Forgez <code>{"role":"admin"}</code> signé en HS256 avec ce secret et envoyez-le dans l'en-tête <code>Authorization: Bearer</code>.</details>
