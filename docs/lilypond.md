# LilyPond dans Hugo

Le thème permet d'intégrer des partitions LilyPond dans les documents Markdown.
Les partitions sont compilées localement en SVG, mises en cache et intégrées aux
pages par un render hook Hugo. Aucun JavaScript n'est nécessaire.

## Installation dans un site

Prérequis : Hugo (version compatible avec `hugo.Data` et la nouvelle
organisation des layouts), Python 3, LilyPond 2.26 et GNU Make, accessibles dans
le `PATH`.

Créer un `Makefile` à la racine du site :

```makefile
THEME := ../themes/seb-doc/main
include $(THEME)/scripts/lilypond.mk
```

Adapter le chemin du thème si nécessaire. Lancer les commandes depuis la racine
du site.

Ajouter au `.gitignore` du site :

```gitignore
/assets/music/
/.cache/lilypond/
/data/lilypond_revision.json
```

Le répertoire `assets/music/` est réservé aux partitions générées. Ces
exclusions supposent que le script est exécuté avant chaque build, y compris
lors du déploiement.

## Commandes

| Commande     | Fonction                                                                         |
| ------------ | -------------------------------------------------------------------------------- |
| `make serve` | Compiler les partitions, lancer Hugo et surveiller les modifications.            |
| `make build` | Compiler les partitions puis générer le site statique.                           |
| `make clean` | Compiler si nécessaire et supprimer les SVG obsolètes répertoriés dans le cache. |
| `Ctrl+C`     | Arrêter le serveur et le watcher.                                                |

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
```lily {caption="Exemple 1 — Gamme de do majeur" source=true zoom=1.8}
c4 d e f g a b c
```
````

| Attribut  | Fonction                                                                        | Défaut       |
| --------- | ------------------------------------------------------------------------------- | ------------ |
| `caption` | Légende de la partition, sous le SVG.                                           | Aucune       |
| `source`  | Afficher un volet dépliable contenant le code source coloré par Chroma.         | `false`      |
| `zoom`    | Facteur d'agrandissement à l'écran (nombre strictement positif, au maximum 10). | CSS du thème |
| `mode`    | `snippet` ou `full`.                                                            | `snippet`    |

Utiliser les titres et les paragraphes Markdown pour structurer le document.
Réserver `caption` aux légendes utiles. Les attributs peuvent être combinés dans
n'importe quel ordre.

### Partition complète

````markdown
```lily {mode="full"}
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
automatique. La configuration commune du thème reste incluse.

## Configuration et architecture

| Fichier dans le thème                        | Responsabilité                                               |
| -------------------------------------------- | ------------------------------------------------------------ |
| `scripts/render-music.py`                    | Extraction, compilation, cache, watcher et nettoyage.        |
| `scripts/snippet.ily`                        | Configuration de gravure commune.                            |
| `scripts/lilypond.mk`                        | Règles Make mutualisées.                                     |
| `layouts/_markup/render-codeblock-lily.html` | Intégration du SVG, légende et code source.                  |
| CSS/SCSS du thème                            | Taille d'affichage, alignement, espacements et présentation. |

Les SVG sont générés dans `assets/music/` du site et identifiés par une
empreinte SHA-256 du code musical et du mode. Le cache dans `.cache/lilypond/`
tient compte du script, de la configuration et de la version de LilyPond. Les
attributs de présentation ne déclenchent pas à eux seuls de recompilation.

Le watcher surveille `content/**/*.md` et les fichiers `.ily` sous `scripts/` du
thème. Après compilation, Python actualise `data/lilypond_revision.json` pour
notifier Hugo. Le render hook vérifie l'existence des SVG avant de les demander
à `resources.Get`, afin d'éviter la mise en cache des ressources absentes.

## Dépannage

- **Partition non compilée** : consulter le terminal de `make serve`. Corriger
  le code puis enregistrer le Markdown. En développement, une erreur LilyPond
  n'arrête pas le serveur.
- **Modification du rendu musical** : modifier `snippet.ily` (gravure) ou le CSS
  du thème (affichage). Le cache est invalidé si la configuration LilyPond
  change.
- **Déploiement** : utiliser `make build` au lieu de `hugo` et installer les
  prérequis dans l'environnement de build.

## Limites

Les blocs `lily` doivent se trouver au premier niveau du document Markdown, sans
indentation. Les dépendances LilyPond externes au dossier `scripts/` ne sont pas
surveillées automatiquement. Les blocs contenant une commande `\include` sont
recompilés lors des passages du script plutôt que suivis individuellement par le
cache.
