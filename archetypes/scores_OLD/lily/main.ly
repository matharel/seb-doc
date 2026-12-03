% --------------------------------------------------------------------
% LilyPond — aide-mémoire
%
% Rythme:
%   c4~ c8                     liaison de prolongation
%   \tuplet 3/2 { c8 d e }     triolet
%   \grace { c16 d } e4        notes d'agrément
%
% Structure:
%   \partial 4 e4 |             anacrouse d'une noire
%   \section                    nouvelle section
%   \repeat unfold 2 { ... }    duplique réellement le passage (utile avec gimmick répétitif)
%
%   \repeat volta 2 {           reprise notée avec barre de reprise
%     ...
%     \alternative {
%       \volta 1 { ... }
%       \volta 2 { ... }
%     }
%   }
%
% Changements en cours de morceau:
%   \time 3/4
%   \key e \minor
%   \tempo 4 = 120
%
% Accords:
%   c a:m g:7 c:maj7 a:m7 b:dim c:aug c/g (do avec sol à la basse)
%
% Attention ! Dans la composition l'utilisation de `\repeat volta` désynchronise
% les mesures affichées dans la partition et celles jouées par le lecteur
% --------------------------------------------------------------------


pieceTitle = ""
pieceSubtitle = ""
composer = "Sébastien Matharel"
tagline = "Licence CC BY-NC-SA"

global = {
  \time 4/4
  \tempo 4 = 100
  \key c \major
}

melody = \relative c'' {

  \include "melody.ily"

}

bass = \relative c {
    \include "bass.ily"
}

harmonies = \chordmode {

  \include "harmony.ily"

}

paroles = \lyricmode {
  \include "lyrics.ily"
}

\include "sketch.ily"
% \include "sketch-piano.ily"
