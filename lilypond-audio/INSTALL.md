# Extension audio LilyPond — installation

- Copier `scripts/render-music.py`, `scripts/music_audio.py`, `scripts/audio.ily`
  et `layouts/_markup/render-codeblock-lily.html` aux mêmes chemins dans le thème.
- Conserver `scripts/snippet.ily`, `scripts/lilypond.mk` et le Makefile du site.
- Remplacer la documentation existante par `lilypond.md` (à son emplacement
  actuel, qui n'était pas fourni).
- Fusionner l'entrée `mediaTypes` décrite dans la documentation dans la
  configuration Hugo existante.
- Copier le dossier `tests/` dans le thème si souhaité. Les tests utilisent le
  `snippet.ily` présent dans le thème.
- Installer les dépendances audio, puis exécuter `make serve` depuis le site.

Les tests Python/Mido et FFmpeg ont réussi ici (7 tests), mais pas de test réel
LilyPond → FluidSynth → Hugo faute de binaires dans l'environnement.
