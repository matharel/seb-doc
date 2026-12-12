# LilyPond dans Hugo

Le thème permet d'intégrer des partitions LilyPond dans les documents Markdown.
Les partitions sont compilées localement en SVG et, sur demande, en audio FLAC.
Les fichiers sont mis en cache et intégrés aux pages par un render hook Hugo.

Le code musical reste indépendant du rendu et de la génération audio. La lecture
utilise le lecteur HTML natif du navigateur. Un petit module JavaScript du thème
empêche la lecture simultanée de plusieurs extraits, sans bibliothèque externe.

## Installation dans un site

### Prérequis

Hugo (version compatible avec `hugo.Data` et la nouvelle organisation des
layouts), Python 3, LilyPond 2.26 et GNU Make, accessibles dans le `PATH`.

Pour utiliser `audio=true`, il faut également FluidSynth, FFmpeg, une SoundFont
General MIDI et le module Python Mido. Sous Arch Linux :

```bash
sudo pacman -S --needed fluidsynth ffmpeg soundfont-fluid python-mido
```

Les dépendances audio ne sont vérifiées que si au moins un bloc demande de
l'audio. La SoundFont `FluidR3_GM.sf2` est détectée automatiquement dans les
chemins usuels. Pour en choisir une autre :

```bash
export LILYPOND_SOUNDFONT=/chemin/vers/ma-soundfont.sf2
```

### Configuration Hugo

Déclarer le type MIME FLAC dans la configuration du thème ou du site
(`hugo.toml` au format TOML) :

```toml
[mediaTypes."audio/flac"]
suffixes = ["flac"]
```

Si le site utilise `config/_default/mediaTypes.toml`, ajouter plutôt :

```toml
["audio/flac"]
suffixes = ["flac"]
```

Ne pas remplacer une configuration existante : ajouter seulement l'entrée.

### Makefile

Créer un `Makefile` à la racine du site :

```makefile
THEME := ../themes/seb-doc/main
include $(THEME)/scripts/lilypond.mk
```

Adapter le chemin du thème si nécessaire. Lancer les commandes depuis la racine
du site.

### Fichiers générés

Ajouter au `.gitignore` du site :

```gitignore
/assets/music/
/.cache/lilypond/
/data/lilypond_revision.json
```

Le répertoire `assets/music/` est réservé aux partitions et audios générés. Ces
exclusions supposent que le script est exécuté avant chaque build, y compris
lors du déploiement.

## Commandes

| Commande     | Fonction                                                                       |
| ------------ | ------------------------------------------------------------------------------ |
| `make serve` | Compiler les ressources, lancer Hugo et surveiller les modifications.          |
| `make build` | Compiler les ressources puis générer le site statique.                         |
| `make clean` | Compiler si nécessaire et supprimer les SVG et FLAC obsolètes connus du cache. |
| `Ctrl+C`     | Arrêter le serveur et le watcher.                                              |

Recompilation forcée, depuis la racine du site :

```bash
python ../themes/seb-doc/main/scripts/render-music.py --force
```

## Syntaxe Markdown

### Fragment musical (mode par défaut)

````markdown
```lily
\key e \minor
e4-1 fis g-3 a-1 b c d e-5
e d c b a-1 g-3 fis e-1
```
````

Le mode `snippet` encapsule automatiquement les notes dans une portée en
notation relative (`\relative c'`). Les apostrophes et virgules restent
utilisables pour modifier l'octave lorsque nécessaire.

### Attributs facultatifs

````markdown
```lily {caption="Gamme de do majeur" source=true zoom=1.8}
c4 d e f g a b c
```
````

| Attribut    | Fonction                                                                                                                                                              | Défaut       |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ |
| `mode`      | `snippet`, `rhythm` ou `full`.                                                                                                                                        | `snippet`    |
| `caption`   | Légende de la partition, sous le SVG.                                                                                                                                 | Aucune       |
| `source`    | Volet dépliable contenant le code source coloré par Chroma.                                                                                                           | `false`      |
| `zoom`      | Facteur d'agrandissement à l'écran (nombre strictement positif, au maximum 10).                                                                                       | CSS du thème |
| `audio`     | Générer un FLAC et afficher un lecteur audio.                                                                                                                         | `false`      |
| `loop`      | Ajouter les barres de reprise en mode `snippet` ou `rhythm` ; si l'audio est activé, répéter le motif pendant au moins trois minutes et activer la boucle du lecteur. | `false`      |
| `metronome` | Ajouter une pulsation audible à l'audio.                                                                                                                              | `false`      |
| `tempo`     | Tempo de pulsation initial en l'absence de `\tempo` explicite (entier de 20 à 400).                                                                                   | `80`         |

Les attributs peuvent être combinés dans n'importe quel ordre. `metronome` et
`tempo` sont sans effet sur la génération si `audio` n'est pas activé. `loop`
agit également sur la gravure en mode `snippet` ou `rhythm`, même sans audio.
Les booléens s'écrivent `true` ou `false`.

Utiliser les titres et les paragraphes Markdown pour structurer le document.
Réserver `caption` aux légendes utiles.

### Audio mélodique

````markdown
```lily {audio=true tempo=72 metronome=true}
c8 d e f g4( a) | b8 c b a g2
```
````

Le piano acoustique General MIDI est l'instrument mélodique par défaut. LilyPond
génère automatiquement le MIDI : aucune commande `\midi` n'est à ajouter au code
musical.

### Mode rythmique

````markdown
```lily {mode="rhythm" audio=true loop=true metronome=true}
c8-> c c16 c c8 r8 c c4
```
````

Le mode `rhythm` encapsule automatiquement le fragment dans une `RhythmicStaff`.
Les hauteurs sont remplacées dans le MIDI par une percussion GM (side stick),
sans modifier les instants ni les vélocités des notes. Ce mode est destiné aux
rythmes monodiques. Les valeurs rythmiques, silences et accents s'écrivent avec
la syntaxe habituelle de LilyPond.

### Pulsation et tempo

````markdown
```lily {mode="rhythm" audio=true loop=true metronome=true tempo=80}
\time 6/8
c8-> c c c-> c c
```
````

Le métronome suit la métrique. Il utilise deux woodblocks, avec un son et une
vélocité distincts pour le premier temps de la mesure. Sans indication de
métrique, le 4/4 est utilisé.

| Métrique initiale | Pulsation     | Durée d'une mesure à `tempo=80` |
| ----------------- | ------------- | ------------------------------: |
| 2/4               | Noire         |                          1,50 s |
| 3/4               | Noire         |                          2,25 s |
| 4/4               | Noire         |                          3,00 s |
| 2/2               | Blanche       |                          1,50 s |
| 6/8               | Noire pointée |                          1,50 s |
| 9/8               | Noire pointée |                          2,25 s |
| 12/8              | Noire pointée |                          3,00 s |

Un `\tempo` explicite au début de la musique est prioritaire sur l'attribut
`tempo`. Les changements de tempo et de métrique encodés dans le MIDI sont
conservés. Une métrique seule ne change pas la vitesse des noires en cours de
morceau : le métronome adapte son unité de pulsation à la nouvelle métrique.

### Lecture en boucle

````markdown
```lily {mode="rhythm" audio=true loop=true metronome=true}
c8 c c c c c c c
```
````

Avec `loop=true` :

- Les modes `snippet` et `rhythm` ajoutent automatiquement des barres de reprise
  graphiques (`\bar ".|:"` et `\bar ":|."`). Il est inutile d'écrire ces barres
  ou une barre finale `\bar "||"` dans le code musical.
- Avec `audio=true`, le motif est ajusté à sa durée musicale exacte puis répété
  par FFmpeg jusqu'à obtenir au moins trois minutes de son, sans couper de
  motif.
- Le lecteur affiche l'indication « ↻ Lecture en boucle » et utilise l'attribut
  HTML `loop` pour recommencer indéfiniment.

Les barres de reprise classiques indiquent normalement deux exécutions. Dans ce
contexte pédagogique, elles signalent que le motif est à répéter à volonté.
Elles n'ajoutent pas de répétition au MIDI : la répétition audio est réalisée
par FFmpeg.

| Durée du motif | Nombre de répétitions (exécutions totales) | Durée du FLAC |
| -------------: | -----------------------------------------: | ------------: |
|          1,5 s |                                        120 |         3 min |
|            3 s |                                         60 |         3 min |
|            7 s |                                         26 |    3 min 02 s |
|           12 s |                                         15 |         3 min |
|           32 s |                                          6 |    3 min 12 s |

La continuité rythmique est assurée entre les motifs à l'intérieur du fichier.
Le navigateur peut encore introduire un léger retard au redémarrage du FLAC
entier, mais celui-ci ne se produit plus à chaque motif. Ce compromis permet de
conserver le lecteur natif, sans lecteur personnalisé ni Web Audio API. Les
fichiers sont plus volumineux ; `preload="none"` limite leur chargement initial.
Le navigateur conserve la possibilité de gérer lui-même le préchargement.

### Partition complète

````markdown
```lily {mode="full" audio=true}
\score {
  \new PianoStaff <<
    \new Staff \relative c'' {
      c4 d e f
    }
    \new Staff \relative c {
      \clef bass
      c4 g' c g
    }
  >>
}
```
````

Le mode `full` n'ajoute pas d'encapsulation musicale ni de notation relative
automatique. La configuration commune du thème reste incluse. L'auteur garde la
maîtrise de la gravure, notamment des barres de reprise : `loop=true` n'ajoute
aucune barre dans ce mode. La répétition audio et son indicateur restent
disponibles.

L'option `audio=true` reconstruit automatiquement une sortie MIDI standard. Il
est inutile d'ajouter un bloc `\midi`. Le rendu audio est prévu pour une
partition produisant un seul fichier MIDI ; une configuration MIDI personnalisée
n'est pas reprise (voir les limites).

## Lecteur audio et JavaScript

Le lecteur est un élément HTML `<audio>` avec les attributs `controls` et
`preload="none"`, sans `autoplay`. En mode boucle, il reçoit aussi `loop`. Le
render hook affiche un libellé au-dessus du lecteur (`lilypond-audio-label`).

Le module `assets/js/features/lilypond/index.js` met en pause les autres
lecteurs LilyPond lorsqu'un nouvel extrait est lancé. La position des lecteurs
mis en pause est conservée. Il ne concerne pas les autres lecteurs audio du
site.

```javascript
export default function initLilypond() {
  const selector = "audio.lilypond-audio";
  if (!document.querySelector(selector)) return;

  document.addEventListener(
    "play",
    (event) => {
      if (!event.target.matches(selector)) return;

      document.querySelectorAll(selector).forEach((audio) => {
        if (audio !== event.target) audio.pause();
      });
    },
    true,
  );
}
```

Dans `assets/js/main.js`, ajouter l'import dans la section des fonctionnalités :

```javascript
import initLilypond from "./features/lilypond/index.js";
```

Puis l'appel dans la section d'initialisation des fonctionnalités :

```javascript
initLilypond();
```

Le module est initialisé une seule fois par page. Il ne fait rien sur les pages
sans lecteur LilyPond. L'extension reste utilisable sans JavaScript ; seule
l'exclusivité des lecteurs est alors perdue.

## Configuration et architecture

| Fichier dans le thème                        | Responsabilité                                                                      |
| -------------------------------------------- | ----------------------------------------------------------------------------------- |
| `scripts/render-music.py`                    | Extraction, validation des attributs, compilation SVG, cache, watcher et nettoyage. |
| `scripts/snippet.ily`                        | Configuration de gravure commune.                                                   |
| `scripts/audio.ily`                          | Adaptation des partitions pour la sortie MIDI.                                      |
| `scripts/music_audio.py`                     | Traitement MIDI, métronome, synthèse et encodage FLAC.                              |
| `scripts/lilypond.mk`                        | Règles Make mutualisées.                                                            |
| `layouts/_markup/render-codeblock-lily.html` | Intégration du SVG, lecteur audio, indicateur de boucle, légende et code source.    |
| `assets/js/features/lilypond/index.js`       | Exclusivité des lecteurs audio LilyPond.                                            |
| `assets/js/main.js`                          | Initialisation des fonctionnalités JavaScript.                                      |
| CSS/SCSS du thème                            | Taille d'affichage, alignement, espacements et présentation.                        |
| `tests/test_audio.py`                        | Tests automatisés de l'extension.                                                   |
| `tests/audio-demo.md`                        | Page de démonstration et de validation manuelle.                                    |

### Chaîne de génération

```text
Markdown (bloc lily)
  ├─ LilyPond → SVG
  └─ si audio=true :
       LilyPond → MIDI → Mido → FluidSynth → WAV → FFmpeg → FLAC
```

LilyPond interprète le code musical et génère le MIDI. Mido adapte le tempo
initial de secours, les sons de percussion et le métronome, et calcule la durée
musicale. Il ne réinterprète pas les notes à partir du texte LilyPond.

Le traitement `articulate.ly` a été abandonné : lors de nos tests, il allongeait
les intervalles entre notes et désynchronisait le métronome. L'extension utilise
les événements MIDI natifs de LilyPond, sans transformation `\articulate`.

FluidSynth synthétise le MIDI avec la SoundFont GM, à 44 100 Hz, sans
réverbération ni chorus ajoutés par FluidSynth. FFmpeg encode le résultat en
FLAC. En mode boucle, il ajuste le motif à son nombre exact d'échantillons (avec
un court fondu final pouvant atteindre 3 ms), puis le répète avec le filtre
`aloop`. La durée minimale est définie par `LOOP_DURATION = 180` dans
`music_audio.py`.

### Cache

Les SVG et les FLAC sont générés dans `assets/music/` et identifiés par des
empreintes SHA-256. Les données de validation du cache se trouvent dans
`.cache/lilypond/`.

L'empreinte musicale de base dépend du mode et du code musical. Le SVG utilise
cette empreinte, sauf avec `loop=true` dans les modes `snippet` et `rhythm`, où
une empreinte distincte tient compte des barres de reprise. L'audio possède sa
propre empreinte, calculée à partir de l'empreinte musicale de base (et non de
celle du SVG modifié), du tempo, du métronome et de la boucle.

| Modification d'un bloc existant      | SVG                | FLAC (si audio activé)           |
| ------------------------------------ | ------------------ | -------------------------------- |
| Code musical ou mode                 | Nouvelle empreinte | Nouvelle empreinte               |
| `loop` en mode `snippet` ou `rhythm` | Nouvelle empreinte | Nouvelle empreinte               |
| `loop` en mode `full`                | Inchangé           | Nouvelle empreinte               |
| `tempo` ou `metronome`               | Inchangé           | Nouvelle empreinte               |
| `caption`, `source` ou `zoom`        | Inchangé           | Inchangé                         |
| Activation de `audio` seule          | Inchangé           | Généré si absent du cache valide |

Une nouvelle empreinte peut réutiliser un résultat déjà en cache. Les anciennes
ressources restent disponibles jusqu'à `make clean`.

Le cache tient également compte de l'environnement de compilation : script
principal, configuration LilyPond et version de LilyPond. Le cache audio tient
compte en plus de `music_audio.py`, `audio.ily`, des versions de Mido,
FluidSynth et FFmpeg, et du contenu de la SoundFont. Une modification du script
principal peut donc invalider aussi bien les SVG que les FLAC ; une modification
du seul backend audio n'invalide pas les SVG.

Le watcher surveille `content/**/*.md`, les fichiers `.ily` sous `scripts/` et
les deux scripts Python. Après compilation, Python actualise
`data/lilypond_revision.json` pour notifier Hugo. Le render hook vérifie
l'existence des ressources avant d'utiliser `resources.Get`, et applique
`fingerprint` aux ressources publiées.

## Dépannage

- **Partition ou audio non compilé** : consulter le terminal de `make serve`,
  corriger le code puis enregistrer le Markdown. En développement, une erreur de
  compilation n'arrête pas le serveur. En production, utiliser `make build`.
- **SoundFont introuvable** : installer une SoundFont GM ou définir la variable
  `LILYPOND_SOUNDFONT`.
- **Désynchronisation progressive du métronome** : vérifier que `audio.ily`
  n'utilise plus `articulate.ly` ni `\articulate`. La musique et le clic doivent
  être synchronisés dans le même MIDI avant le rendu par FluidSynth.
- **Micro-décalage de boucle** : vérifier qu'il ne survient qu'au redémarrage du
  fichier entier (environ trois minutes), et non entre les motifs internes.
- **Plusieurs lecteurs jouent simultanément** : vérifier l'import et l'appel de
  `initLilypond()` dans `main.js`, ainsi que la classe `lilypond-audio`.
- **Modification du rendu musical** : modifier `snippet.ily` pour la gravure ou
  le CSS du thème pour l'affichage.
- **Déploiement** : utiliser `make build` au lieu de `hugo` et installer les
  prérequis nécessaires dans l'environnement de build.

## Tests

Les fichiers du dossier `tests/` ne sont pas nécessaires au fonctionnement du
site. Ils servent uniquement au développement et à la validation de l'extension.

### Tests automatisés

Depuis la racine du thème :

```bash
python tests/test_audio.py
```

Les tests couvrent les attributs, le traitement MIDI, les métriques binaires et
composées, les changements de métrique et de tempo, le cache, le nettoyage et la
durée du FLAC (avec FFmpeg).

Si le fichier de tests date de la première version audio, l'adapter aux nouveaux
comportements : `test_loop_samples` doit attendre 180 secondes pour un motif de
1,5 s ; `test_cache` doit tenir compte de deux SVG distincts pour un même
fragment avec et sans `loop=true`, et de la signature de `compile_svg` qui
accepte maintenant `loop=False`. Ces anciens tests ne constituent pas une
validation de la version actuelle tant qu'ils n'ont pas été actualisés.

### Validation manuelle

Copier `tests/audio-demo.md` dans `content/` du site puis lancer `make serve`.
La page de démonstration d'origine peut contenir des barres finales explicites ;
elles peuvent être retirées des fragments bouclés.

Vérifier notamment :

- Le rendu SVG des anciens blocs sans audio et sans boucle.
- Les modes `snippet`, `rhythm` et `full`, avec et sans audio.
- La synchronisation du métronome en 4/4, en 6/8 et lors d'un changement de
  métrique.
- Les nuances, accents, silences et liaisons de prolongation.
- Les barres de reprise automatiques en mode `snippet` et `rhythm`, et leur
  absence d'ajout en mode `full`.
- La continuité rythmique des motifs au sein d'un FLAC étendu et le libellé de
  boucle.
- La mise en pause automatique des autres lecteurs et la conservation de leur
  position.
- Le fonctionnement de `make build` et `make clean`.

Pour vérifier la durée d'un FLAC (remplacer `fichier.flac` par le chemin réel) :

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 fichier.flac
```

Un motif de 12 secondes avec `loop=true` doit produire un FLAC de 180 secondes.

## Limites

- Les blocs `lily` doivent se trouver au premier niveau du document Markdown,
  sans indentation. Ils peuvent être placés dans un volet HTML dépliable si Hugo
  rend bien leur contenu Markdown et si les clôtures de blocs restent au premier
  niveau.
- Le métronome se base sur les signatures MIDI et commence au début de
  l'extrait. Les anacrouses et groupements irréguliers personnalisés (par
  exemple 2+3/8) ne sont pas interprétés spécifiquement. Les métriques simples
  et composées conventionnelles sont prises en charge.
- Pour une boucle régulière, écrire un motif dont la durée correspond à un
  nombre entier de pulsations (et de mesures pour conserver l'accent métrique).
  La queue de résonance est conservée hors mode boucle. En mode boucle, elle est
  coupée à la durée musicale ; les répétitions sont des copies du motif audio,
  et non de nouvelles interprétations MIDI.
- Le lecteur HTML peut introduire un retard lors du redémarrage du FLAC entier.
  La répétition préalable pendant au moins trois minutes réduit fortement la
  fréquence de ce raccord, sans garantir une boucle infinie sans latence.
- Le réalisme des articulations et nuances dépend du MIDI natif de LilyPond et
  de la SoundFont. Les liaisons de phrasé ne sont pas interprétées comme par un
  instrumentiste ; les liaisons de prolongation restent musicales. Un son de
  percussion ne restitue pas la durée d'une note tenue comme un son de piano.
- En mode `full`, une configuration `\midi` personnalisée n'est pas reprise. Les
  indications `\tempo` et `midiInstrument` dans la musique restent applicables.
  Le tempo interne de secours de 7 noires/minute est réservé au backend.
- Les dépendances LilyPond externes à `scripts/` ne sont pas surveillées
  automatiquement. Les blocs contenant une commande `\include` sont recompilés
  lors des passages du script plutôt que suivis individuellement par le cache.
- Un changement de SoundFont est détecté au prochain build, pas directement par
  le watcher.
