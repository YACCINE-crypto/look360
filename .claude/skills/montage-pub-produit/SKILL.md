---
name: montage-pub-produit
description: Monte des pubs produit verticales (9:16) à partir des vidéos d'un produit et d'une voix off (audio fourni, ou script texte transformé en voix française via Kie.ai). Transcrit la voix, analyse et indexe chaque vidéo, associe les meilleurs plans à chaque phrase, coupe et cale sur la voix, sous-titres mot par mot (blancs sur boîte noire arrondie), musique douce, CTA « Paiement à la livraison », export 1080×1920. Chaque nouveau script du même produit = nouvelle version avec les mêmes vidéos. Fait aussi le motion design (karaoké, badges, écrans chiffres), les pubs 100 % IA (Histoire IA) et les images publicitaires (Nano Banana Pro). Use when the user says montage pub produit, pub produit, nouvelle version de la pub, nouveau script pour <produit>, monte ces vidéos sur cette voix off, or sends product videos with a voice-over or a script, or asks for ad images / visuels pub.
---

# Montage pub produit

Une pub = des **rushes du produit** (réutilisés d'une version à l'autre) + une **voix off** (une par version).
Tout est calé sur la voix : elle fixe la durée, chaque plan couvre un morceau de phrase.

Scripts dans `scripts/` (lance-les avec `python3 -I`) :
- `analyze.py <produit>` : indexe les rushes (taille, durée, son, découpe en plans par détection de coupes, planche contact numérotée par rush dans `library/Rxx.jpg`).
- `transcribe.py <version>` : whisper.cpp en français, mots horodatés, recalage sur `script.txt` si présent → `words.json` (+ liste des phrases P1, P2…).
- `render.py check|table|render <version>` : contrôle le plan, affiche le découpage plan par plan, fait le rendu.

## Les 5 styles de vidéo (l'utilisateur dit juste « fais le style X ») + images publicitaires (§7)
| Style | Ce que c'est | Coût Kie typique |
|---|---|---|
| **Classique** | Rushes du produit + voix off (fournie ou TTS). Sous-titres mot par mot blancs sur boîte noire, musique douce, CTA vert « Paiement à la livraison », texte du haut optionnel (ex. Noël). Ex. : un gadget filmé sous plusieurs angles. | 0 cr (voix fournie) ou ~5-8 cr de TTS |
| **Remix** | Comme Classique, mais avec des pubs existantes en rushes : bande floutée (`mask`) sur leurs sous-titres incrustés, on écarte blouses / autres marques / chiffres médicaux. Ex. : pubs concurrentes d'un complément alimentaire. | 0 cr (voix fournie) ou ~5-8 cr |
| **Témoignage** | Un personnage IA parle face caméra pendant toute la pub, avec sa propre voix (Veo 3.1 Lite, image→vidéo, clips de 8 s), + quelques B-rolls IA. Ex. : un personnage âgé qui raconte son expérience. | ~35 cr par clip de 8 s en 1080p (150 en 4K), ~1 clip pour 7 s de texte |
| **Motion** | Le personnage parle en accroche (Kling Avatar, lèvres sur la voix TTS), puis sa voix continue sur les rushes + motion design : karaoké, badges, écrans chiffres, grille d'icônes, carte produit, CTA flèche (`motion.py`). Retours face caméra courts (2-3 s) au milieu ou à la fin. Ex. : une conseillère IA qui présente un complément. | voix ~5-8 cr + 10,1 cr par seconde face caméra (ex. accroche 3 s + 2 retours de 2 s ≈ 75 cr) |
| **Histoire IA** | Toute la pub est générée par IA : un même personnage joue une mini-histoire en 10-14 scènes de 3-4 s (problème → découverte du produit → rituel → résultat / avant-après → entourage qui remarque → CTA), sur une voix off témoignage à la 1re personne. Sous-titres mot par mot, étiquettes en haut, petit CTA permanent. Voir §6. Ex. : un homme qui raconte comment il a retrouvé un ventre plus léger. | ~12 images (18 cr) + ~12 clips de 4-6 s (Grok ~18 cr, ou Veo Lite ~35 cr) + voix ~5-12 cr → **~440 cr** (éco) à **~650 cr** (qualité) pour 40 s |

Le moins cher avec un personnage : **Motion**, en gardant le face caméra court. **Témoignage** seulement si la pub doit être entièrement face caméra.
Pour chaque style : annonce le modèle + le prix, attends l'OK, montre le découpage avant le rendu.

## Règles qui ne bougent pas

1. **Avant toute génération Kie.ai (voix off ou autre) : annonce le modèle + le prix, et attends le OK explicite.**
2. **Avant le rendu final : montre toujours le découpage plan par plan** (`render.py table`), et attends le OK.
3. Montre toujours le script final en texte lisible, séparé de toute technique, avant de générer la voix.
4. On ne régénère jamais les vidéos du produit pour une nouvelle version : on réutilise la bibliothèque.
5. Rendu toujours en 9:16 (1080×1920, 30 i/s). Sous-titres mot par mot, blancs sur boîte noire arrondie, en bas au centre. Musique douce très basse sous la voix (-14 LUFS pour la voix). CTA vert « Paiement à la livraison 🚚 ».
6. Les badges et textes à l'écran n'inventent rien : chiffres et promesses seulement s'ils sont dans le script ou sur l'emballage.
7. Avant / après autorisés. Interdits : résultat en un temps irréaliste, promesse sexuelle (dire plutôt « retrouver de l'énergie au quotidien »), blouse ou faux médecin. Signale toute promesse de guérison.
8. Toute modification de texte (script, voix réparée, badges) est montrée clairement, séparée des prompts techniques, et validée avant de continuer.
9. Le CTA est celui demandé par l'utilisateur (« Paiement à la livraison », « Cliquez sur En savoir plus », « Clique sur le caddie orange »…) : demande-le si la boutique ou la plateforme n'est pas claire.

## Dossiers

```
~/pubs/<produit>/            (slug simple : complement-x, creme-x…)
  rushes/                    les vidéos et photos du produit envoyées par l'utilisateur
  library.json               index des rushes et de leurs plans (desc/tags remplis par toi)
  library/Rxx.jpg            planches contact
  versions/v1/ v2/ …         une version = une voix off
    script.txt               le texte (si fourni ou si la voix vient d'un script)
    voice.(wav|mp3|m4a)      la voix off
    words.json               transcription horodatée
    plan.json                le montage
    pub.mp4  pub.srt  contact.jpg
```

Le conteneur cloud est éphémère : `~/pubs` est perdu à la fin de la session. Dis-le à l'utilisateur à la première pub d'un produit. Les rushes devront être renvoyés dans une nouvelle session. `library.json` et les `plan.json` sont petits : propose de les garder, par exemple en les renvoyant à l'utilisateur.

## Étapes

### 1. Les rushes (une fois par produit, puis à chaque nouvel envoi)
- Copie les fichiers envoyés (là où Claude Code les a reçus) vers `~/pubs/<produit>/rushes/` (noms simples, sans espaces).
- `python3 -I scripts/analyze.py ~/pubs/<produit>` : seuls les fichiers nouveaux ou modifiés sont analysés.
- **Regarde chaque planche** (`library/Rxx.jpg`, outil Read). Pour **chaque plan** de `library.json`, remplis :
  - `desc` : ce qu'on voit, en une phrase (« gros plan du sachet tenu en main, fond cuisine »).
  - `tags` : par exemple `produit`, `packaging`, `texture`, `utilisation`, `personne`, `visage`, `résultat`, `ambiance`, `logo`, `texte-incrusté`.
  - `quality` : de 1 à 5 (net, stable, bien cadré = 5 ; flou, tremblé, filigrane = 1).
  - `note` : les défauts (« le sachet sort du cadre après 4 s », « texte en anglais incrusté »).
- Une image fixe donne un plan sans fin : elle prend la durée qu'on lui donne, avec un zoom lent automatique.

### 2. La voix off (une par version)
- Crée `versions/vN` (N = numéro suivant).
- **Voix fournie** : copie-la en `voice.<ext>`. Si l'utilisateur donne aussi le texte, mets-le dans `script.txt` : les sous-titres en seront plus justes.
- **Script texte** : mets le texte final dans `script.txt` et montre-le à l'utilisateur. Écris les nombres comme on veut les voir en sous-titre (« 20 mois », « 7500 mg »). Pour la voix, écris-les en lettres si le modèle les lit mal. Ensuite, génère la voix française via Kie.ai, **après annonce du prix et OK** :
  - Par défaut : `mcp__kie__generate_tts`, avec `model: multilingual-v2`, `language_code: fr`, `download_dir: <version>`, `filename: voice.mp3`. Prix : 12 crédits par tranche de 1 000 caractères entamée. Calcule-le d'après la longueur du texte, et confirme-le si possible sur la grille officielle (POST `https://api.kie.ai/client/v1/model-pricing/page`).
  - Propose 2 ou 3 voix adaptées : `voice_id`, par nom. Un nom inconnu renvoie le catalogue.
  - Si ElevenLabs échoue chez Kie : `mcp__kie__generate_gemini_tts` (`flash`, environ 4,2 crédits par minute d'audio). Mets une consigne en français dans `sample_context` (« Voix chaleureuse, accent ivoirien naturel, ton sincère »). Annonce ce nouveau prix avant de le lancer.
  - Écoute le résultat : transcris-le. Si un mot est faux ou sauté, dis-le avant d'aller plus loin.
- `python3 -I scripts/transcribe.py <version>` : vérifie que les phrases affichées correspondent au texte.
- **Réparer une voix fournie** (mot en trop, bégaiement, mot mal prononcé, phrase de fin hors sujet comme « passez une bonne journée ») : montre à l'utilisateur ce que tu veux couper et attends son OK. Garde l'original (`orig_voix/`), puis coupe au mot près avec les temps de `words.json` : `ffmpeg -i orig.mp3 -af "aselect='not(between(t,A,B))',asetpts=N/SR/TB" voice.wav` (une plage par coupe, reliées par `+`). Pour couper la fin : `-t FIN` + un fondu de 0,15 s. Réécoute les raccords en transcrivant de petits extraits autour de chaque coupe, puis supprime `words.json` et relance `transcribe.py`. Si un mot manque (ex. « Commandez maintenant »), demande à l'utilisateur de le régénérer avec la même voix plutôt que de l'inventer.
- **Plusieurs voix off pour un même produit** : analyse chacune (ton, rythme, structure, accroche) et donne à chaque version **son propre style** (kit, police, couleurs, ouverture, éléments motion, ordre des plans). Présente un tableau récap « version → angle → style → éléments motion » avant le découpage.

### 3. Associer les plans aux phrases
Pour chaque phrase (P1, P2…), choisis dans `library.json` les plans qui **montrent ce qui est dit** :
- La phrase parle du produit → `produit`/`packaging`.
- Elle parle de l'usage → `utilisation`.
- Elle parle d'un bienfait → `résultat`/`personne`.
- Elle parle du prix ou de la livraison → produit bien visible.

Règles de montage :
- **Les 2 premières secondes** prennent le plan le plus fort (mouvement, produit net, visage). C'est l'accroche.
- Durée par plan : entre 1,2 et 3,5 s. Coupe sur un début de mot (les `t` de `words.json`), jamais au milieu d'un mot. Une phrase longue = 2 ou 3 plans.
- Ne mets pas deux fois de suite le même plan. Varie les cadrages (large / serré / détail).
- `in` = où commencer dans le rush. Prends le meilleur passage, pas forcément le début. Évite les passages notés dans `note`.
- **Le CTA** (`cta.from`) démarre sur la phrase d'appel à l'action (« Commande… », « Paiement à la livraison… »). À ce moment-là, le produit doit être à l'écran.
- `end_card` facultatif : 1 s sur la meilleure image du produit, à la fin.
- **Petites vidéos IA d'illustration** : si aucun rush ne montre ce que dit une phrase (une scène de problème, d'émotion, un usage en situation), propose 2 à 4 clips IA courts à glisser entre les vrais rushes. Image Nano Banana Pro 2K 9:16 (18 cr), puis animation `grok-imagine-video-1-5-preview` 6 s (~18 cr), soit ~36 cr le clip. Décors et personnages qui ressemblent à la cible, pas de texte ni de logo dans le prompt. Regarde chaque clip (logos de marque, mains, objets bizarres) : recadre avec `fx.punch` ce qui cloche. Ajoute-les à `library.json` comme rushes d'un plan. Annonce le prix total et attends l'OK.
- **Nouvelle version d'un produit déjà monté** : relis les `plan.json` des versions précédentes. Garde les mêmes rushes, mais varie l'accroche et l'ordre quand le texte s'y prête.
- `caption_y` par plan, si le sujet est en bas de l'image : place les sous-titres là où ils ne cachent ni le produit ni un visage (par défaut : 1380 sur 1920).
- Produits santé et compléments alimentaires : pense à `top_text` (« Complément alimentaire. Ne remplace pas un traitement médical. »). Signale à l'utilisateur toute promesse de guérison dans le script, sans le réécrire à sa place.

`plan.json` :
```json
{
 "top_text": "Complément alimentaire.<br>Ne remplace pas un traitement médical.",
 "cta": {"text": "Paiement à la livraison 🚚", "from": 24.3, "y": 1700},
 "captions": {"y": 1380, "words_max": 3},
 "shots": [
  {"from": 0,   "to": 2.1, "shot": "R03.2", "in": 4.0, "why": "accroche : sachet ouvert en gros plan"},
  {"from": 2.1, "to": 4.6, "shot": "R01.1", "move": "zoom_in", "why": "photo du produit"},
  {"from": 4.6, "to": 7.0, "shot": "R02.3", "caption_y": 930, "why": "…"}
 ],
 "end_card": {"shot": "R05.1", "dur": 1.0},
 "music": {"file": null, "db": -11}
}
```
- `shots` : les plans se suivent sans trou, du 0 à la fin de la voix (`words.json` → `dur`).
- `move` : `zoom_in` ou `zoom_out`, facultatif. Les images fixes zooment toujours.
- `fit` : `blur` pour un rush horizontal ou carré (fond flouté + image entière). C'est automatique si le format est loin du 9:16.
- `mask` : `[y, h]` ou plusieurs bandes `[[y1, h1], [y2, h2], …]`, par plan ou global. Floute des bandes pleine largeur, pour cacher des textes déjà incrustés dans un rush (souvent un titre en haut ET des sous-titres en bas). Repère les bandes sur la planche du rush et note-les une fois par rush, puis réutilise-les dans chaque version. Mets `caption_y` sur une bande. Marche aussi dans `end_card`.
- `grade` : filtre ffmpeg d'étalonnage, par plan ou global. Ex. début terne pour un « avant » (`eq=saturation=0.45:brightness=-0.03`), puis couleurs normales quand le produit arrive.
- `top_size` / `top_y` : taille (34 par défaut) et position du texte du haut, par exemple 56 pour un texte d'accroche comme « 🎄 L'idée cadeau de Noël ».
- `music.file` : une musique fournie par l'utilisateur (chemin dans la version). Sinon, une nappe douce est synthétisée. `db` règle son volume, -11 par défaut, donc très basse.

### 4. Découpage → OK → rendu
1. `render.py check <version>` : corrige jusqu'à « Plan OK ».
2. `render.py table <version>` : **montre ce tableau à l'utilisateur**, avec la durée, le CTA et les points d'attention (raccords visibles, plans réutilisés). **Attends son OK.**
3. `render.py render <version>` : environ 1 min pour 45 s de pub. Puis **regarde `contact.jpg`** (une image par plan) : sous-titres lisibles, rien de caché, produit visible sur le CTA. Corrige et relance si besoin.
4. Envoie `pub.mp4` et `pub.srt` (SendUserFile). Indique la durée, le niveau sonore et les crédits dépensés, s'il y en a eu.

Les retouches (plans, textes, positions, volume, musique) ne coûtent aucun crédit : modifie `plan.json` et relance le rendu.

### 5. Variante « motion design » (badges, écrans chiffres, karaoké)
Quand l'utilisateur veut un style pub TikTok animé (personnage qui parle au début, puis sa voix sur des plans et des animations) :
- Plans parlés : Kling AI Avatar (`kling/ai-avatar-standard`, 10,1 cr/s en 720p) depuis l'image du personnage + l'extrait de voix. Image et extrait doivent être en ligne : envoie-les avec `mcp__kie__upload_file` (ou l'API d'upload de Kie.ai, avec la clé de l'utilisateur). Regarde chaque clip reçu : Kling invente parfois un faux texte dans un coin (efface-le avec le filtre ffmpeg `delogo`). Voix entière d'abord (Gemini TTS), puis on découpe les passages face caméra (2-3 s chacun hors accroche) pour ne payer que ceux-là. Ajoute les fichiers générés à `library.json` comme rushes d'un seul plan.
- Dans `plan.json`, ajoute `"karaoke": {"y": 1590, "words_max": 3}` et `"motion": [...]`. Types :
  - `badge` `{t, end, color: g|r|b|y|k, text, sub, sub_t, y}` : pastille qui rebondit + petit texte dessous.
  - `stamp` `{t, end, text, y, rot}` : tampon rouge incliné.
  - `counter` `{t0, t1, bg: navy|bordeaux, title, steps: [{t, from, to, suffix, dur, label} ou {t, text, label}], icons: {t, n, e, off, step, y}, source}` : écran plein, chiffre jaune qui compte, icônes qui se remplissent.
  - `grid` `{t0, t1, img, title, items: [{t, e, label, color}], stamp}` : image floutée derrière, icônes une par une, tampon à la fin.
  - `card` `{t0, t1, img, card_y, pill_y, pills: [{t, text, color}]}` : photo produit dans un cadre blanc incliné, pastilles qui tombent.
  - `cta` `{t0, t1, img, pill_t, pay_t, arrow_t, pill, pay, sub}` : « COMMANDE MAINTENANT », paiement à la livraison, flèche jaune.
  - **CTA « En savoir plus » (boutiques Shopify, pubs Facebook/Instagram)** : si l'utilisateur veut « Cliquez sur En savoir plus pour avoir plus d'informations » à la place de « Paiement à la livraison », mets un `badge` en haut (`y` ≈ 190) dans les 10-15 dernières secondes, et un `cta` final (`pill` « CLIQUEZ SUR 👇 », `pay` « « EN SAVOIR PLUS » », `sub` « pour avoir plus d'informations »). **Coupe ce badge en plusieurs morceaux** pour qu'il disparaisse pendant les écrans pleins (`counter`, `grid`, `card`, `cta`) au lieu de passer par-dessus.
  - `cart` `{t, end, x, y, text, col}` : pastille orange 🛒 en bas à gauche (par défaut x 150, y 1700) + flèche courbe qui y descend, pour les CTA « caddie orange » (TikTok Shop). En kit `doux`, `cta` fait l'écran final crème avec « Clique sur le caddie orange » (`pill`, `pay` facultatif) et la même flèche vers le caddie (`cart_x`, `cart_y`).
  Les chemins `img` sont relatifs au dossier de la version (ex. `../../rushes/g_sachet.png`).
- `motion.py preview <version> 2.0,9.5,…` : images fixes du calque (gratuit, quelques secondes) → vérifie avant le rendu.
- `motion.py render <version>` : plans + calque capturé image par image (~6 s de calcul par seconde de pub).
- **Identité visuelle propre à chaque produit (obligatoire)** : un nouveau produit ne reprend jamais l'habillage d'une pub déjà faite. Choisis `"theme"` dans `plan.json` :
  - `"classic"` (défaut) : pastilles arrondies qui rebondissent, Inter, karaoké jaune, écrans bleu nuit / bordeaux, carte produit en cadre blanc. Personnalisable : `{"kit": "classic", "c1": …, "c2": …, "dark": …, "hl": …, "big1": …, "cta": …}` (c1 = badges `b`, fond des écrans et tampon ; c2 = badges `y` et icônes ; hl = mot du karaoké et flèche ; big1 = gros chiffres ; cta = badges `g`).
  - `"piment"` : kit `brut`, étiquettes inclinées à ombre dure qui glissent depuis les côtés, police Anton, karaoké surligné orange, tampon autocollant, écrans charbon avec lueur de flamme, carte produit sur rayons tournants, barre de progression en haut.
  - `"maison"` : kit `doux`, style témoignage UGC/TikTok : stickers blancs/orange arrondis qui rebondissent, police ronde Fredoka, karaoké en casse normale (mot dit en orange), écrans crème avec halos orange, grands chiffres en dégradé orange → terracotta, pas de barre de progression. Couleurs des badges : `w` (blanc), `o` (c2), `r` (c1), `c` (crème), `k` (foncé). Badge : `x` facultatif pour le décaler.
  - Thème sur mesure : `{"kit": "brut", "doux" ou "classic", "font": "Anton", "font2": "Archivo Black", "c1": "#…", "c2": "#…", "dark": "#…", "light": "#…", "hl": "#…", "hl_fg": "#…", "big1": "#…", "big2": "#…", "progress": true}` (ou `{"preset": "piment", "c1": …}` pour partir d'un thème). Prends les couleurs de l'emballage du produit. Couleurs des badges en kit brut : `r` (c1), `o` (c2), `k` (noir), `c` (clair).
  - Varie aussi les rushes : n'enchaîne pas les mêmes B-rolls IA d'une pub à l'autre. Si tu en réutilises, étalonne-les aux couleurs du produit avec `"grade"` (filtre ffmpeg, par plan ou global, ex. `colorbalance=rs=.14:bs=-.16,eq=saturation=1.2`).
  - Remix d'un rush déjà utilisé : `"fx": {"flip": true, "speed": 0.75, "punch": [cx, cy, z]}` par plan (miroir, ralenti, recadrage serré centré sur cx, cy en fractions, zoom z). Pas de `flip` s'il y a du texte à l'image (il serait à l'envers). Un `punch` déplace les sous-titres incrustés : recalcule `mask` (y' = (y - cy·1920)·z + 960) ou cadre-les hors champ.
  - Ne place jamais un rush réutilisé au même moment du texte que dans la pub d'origine : prends d'autres passages, d'autres phrases.
  - Annonce le thème choisi (couleurs, police, animations) dans le découpage, avant le rendu.
- Les textes des badges ne doivent rien inventer : chiffres et promesses seulement s'ils sont dans le script ou sur l'emballage.

### 6. Style « Histoire IA » (pub entièrement générée, personnage + avant/après)
Inspiré de pubs « témoignage IA » qui marchent très bien en Afrique de l'Ouest. Aucun rush n'est filmé : chaque scène est une image IA animée.

**Recette mesurée sur 4 pubs de référence (33 à 51 s) :**
- **Durée** 35-50 s, **10-14 scènes** de 2,5 à 4 s, coupe franche ou **flash lumineux** (lumière orange/rouge qui passe 3-4 images) entre deux scènes.
- **Un seul personnage**, toujours le même (visage, barbe, carrure), qui ressemble à la cible : homme ou femme africain(e) de 35-60 ans, décors réalistes d'Afrique de l'Ouest (chambre, salle de bain, cuisine, rue animée, marché) + quelques décors modernes (vitrine en ville, appartement clair). Sa femme / ses proches apparaissent dans 2-4 scènes.
- **Mouvement réel** dans chaque scène (il boit son verre, se tient le ventre, sourit, prend le flacon) : image → vidéo, caméra presque fixe. Pas de dialogue dans les clips : tout passe par la voix off.
- **Voix off** : témoignage à la 1re personne, ton complice et direct (« Les gars… », « Conseil de frère… »), ~3 mots/s, 11-13 phrases. Structure :
  1. Accroche résultat (« Voici le secret qui… », « De cet état à ce résultat… »).
  2. Le problème, concret, avec 3-4 douleurs du quotidien + l'impact sur le couple / le travail.
  3. La fausse croyance (« Je croyais que c'était juste l'âge… »).
  4. La découverte (« Sur les conseils de mes amis… »).
  5. Le rituel simple (« 2 gélules le soir avec un verre d'eau, c'est tout »).
  6. Comment ça agit, en une image (« ça travaille pendant que tu dors »).
  7. Le résultat + l'entourage qui remarque (« Elle a tout de suite vu la différence »).
  8. Conseil + CTA (« Cliquez sur En savoir plus… / paiement à la livraison »).
- **Avant / après visuels (autorisés et voulus)** : le client doit se projeter. Idées : reflet dans une vitrine ou un miroir (le reflet montre l'avant, lui l'après), même pièce terne puis lumineuse, même tenue ample puis ajustée, split-screen gauche/droite, la femme qui le regarde autrement. **Limites** : pas de délai irréaliste (« en 1 minute »), pas de promesse sexuelle (« puissance », « au lit ») : on dit « retrouver de l'énergie au quotidien », « un ventre plus léger », « se sentir bien dans son corps ». Pas de blouse ni de faux médecin.
- **Habillage** (choisir UN des 4 looks, ou un nouveau, selon l'identité du produit) :
  1. *Cinéma chaud* : étalonnage orange/teal, un seul mot à la fois au centre, grosse police à empattements, blanc ombré.
  2. *Étiquettes* : petites étiquettes blanches arrondies en haut avec emoji (« Fatigue chronique 😩 », « 2 gélules le soir 💊 »), + 1 plan 3D explicatif (organe, mécanisme) au milieu.
  3. *Naturel* : image réaliste peu étalonnée, sous-titres sobres en bas, CTA en gras.
  4. *Choc* : pastilles vertes en haut (« 100 % naturel 🌿 », « Stock limité »), karaoké condensé (Anton) blanc avec le mot-clé en rouge.
  Dans tous les cas : **petit CTA permanent** (boîte noire, texte blanc gras sur 2 lignes « Cliquez sur En savoir plus / pour avoir plus d'informations », sous le centre) à partir du premier tiers, et une dernière scène produit en main face caméra.
- **Son** : voix forte et claire, musique très discrète.

**Fabrication avec Kie.ai (annonce le prix et attends l'OK à chaque étape) :**
1. **Script** (règle 3) puis tableau des scènes : n°, phrase couverte, ce qu'on voit, avant/après ou pas. Montre-les et attends l'OK.
2. **Voix** : `generate_gemini_tts` (~4-5 cr/min) ou ElevenLabs (12 cr / 1000 caractères). Transcris-la : la durée réelle fixe la durée des scènes.
3. **Personnage** : 1 portrait de référence (Nano Banana Pro, 2K, 9:16, 18 cr). Si l'utilisateur a déjà un personnage, on le réutilise (ne jamais le recréer). Pour un produit physique, envoie aussi la photo du produit en référence pour que le flacon / la boîte soit fidèle.
4. **Images des scènes** : Nano Banana Pro avec le portrait (+ le produit) en `image_urls`, une image par scène, 9:16, même personnage, mêmes vêtements quand la scène l'exige. Pour l'avant / après : même prompt, seul le corps / l'expression / la lumière change. ~18 cr l'image. Regarde chaque image (mains, visage, texte du flacon) et régénère ce qui cloche.
5. **Animation** : image → vidéo, 9:16, 4-6 s, sans dialogue, mouvement simple décrit en une phrase. Modèles par prix : `grok-imagine-video-1-5-preview` (~3 cr/s, test rapide), `wan/flash-image-to-video` (~6 cr/s), `gemini-omni/flash-1-2` 720p (~9 cr/s), Veo 3.1 Lite 1080p (~35 cr le clip de 8 s, le plus beau). Fais d'abord **1 scène test** pour valider le modèle.
6. **Montage** : ajoute les clips à `library.json` comme rushes d'un plan, puis `plan.json` + `motion.py` comme au §5 : `karaoke` (`words_max: 1` pour le look mot par mot), `badge` en haut (`y` ≈ 230) pour les étiquettes, `badge` noir petit pour le CTA permanent, `cta` à la fin. Thème propre au produit.

**Budget type (40 s, 12 scènes)** : éco ≈ 12 images × 18 + 12 clips Grok × 18 + voix 5 ≈ **440 cr** ; qualité (Veo Lite) ≈ **650 cr**. Garde ~15 % de marge pour les régénérations.

### 7. Images publicitaires (visuels fixes, sans montage)
Pour des visuels de campagne (Facebook, Instagram, page produit, packaging, packshots) :
- **Modèle** : Nano Banana Pro (`nano-banana-pro`), 2K, 18 cr l'image (4K plus cher : vérifie le prix). Annonce le nombre d'images × le prix et attends l'OK.
- **Brief d'abord** : tableau image par image (n°, format, scène, personne, produit, ambiance). Respecte à la lettre les contraintes de l'utilisateur.
- **Référence produit** : envoie la vraie photo du produit (et le logo s'il le faut) en `image_urls` avec `mcp__kie__upload_file`, pour que l'emballage soit fidèle. Sans référence : **pas de fausse marque** inventée sur les flacons ou les boîtes.
- **Par défaut aucun texte, logo, filigrane ou étiquette lisible** dans l'image (`no text, no letters, no logos, no watermark` dans le prompt) : les textes s'ajoutent après, proprement.
- **Casting varié** : pas deux fois le même visage dans une série, âges, carnations et styles différents, adaptés à la cible.
- **Avant / après autorisé**, mêmes limites qu'au §6 (pas de délai irréaliste, pas de promesse sexuelle, pas de faux médecin).
- **Contrôle** : regarde chaque image (mains, doigts, reflets, miroirs dans le bon sens, texte parasite, produit déformé). Régénère seulement ce qui cloche, après avoir annoncé le prix. Fais une **planche contact** de la série (ffmpeg `tile` ou PIL) et montre-la avant la livraison.
- **Export** : aux tailles exactes demandées (recadrage centré sur le sujet, ex. 1080×1350, 1080×1920, 1200×1200), en WebP (`cwebp -q 85` ou PIL) ou JPG, noms clairs (`01-scene.webp`). Envoie un .zip.

## Dépendances
ffmpeg ; polices Anton, Archivo Black et Fredoka dans `fonts/` (licence OFL, fournies) ; `whisper-cli` et le modèle `~/.cache/whisper-cpp/ggml-large-v3-turbo-q5_0.bin` (voir les variables `WHISPER_BIN` et `WHISPER_MODEL`) ; Node + Playwright avec Chromium, pour les sous-titres ; Python 3 + numpy, pour la musique ; le serveur MCP `kie`, pour la voix. S'il manque quelque chose, installe-le, ou dis à l'utilisateur ce qui bloque.
