% ============================================================
% Metadata
% ============================================================

\version "2.26.0"

\header {
  title = \pieceTitle
  subtitle = \pieceSubtitle
  composer = \composer
  tagline = \tagline
}

\paper {
  % justifie verticalement le système
  % ragged-bottom = ##f
  % ragged-last-bottom = ##f
}


% ============================================================
% Partition
% ============================================================

\score {
  <<
    \new ChordNames \with {
      % augmenter l'espace entre accord et portée - default = %0.5
      \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.padding = #1.5
    } {
      \harmonies
    }

    \new PianoStaff <<
      \new Staff = "right" {
        \new Voice = "melodie" {
          \global
          \clef treble
          \melody
        }
      }

      \new Lyrics \lyricsto "melodie" {
        \paroles
      }

      \new Staff = "left" {
        \global
        \clef bass
        \set fingeringOrientations = #'(down)
        \override Fingering.direction = #DOWN
        \bass
      }
    >>


  >>

  \layout {
    % ne pas avoir d'indentation sur la première portée
    indent = 0
    short-indent = 0

    \context {
      \Score

      % Affiche 1, 5, 9, 13, ...
      barNumberVisibility = #(modulo-bar-number-visible 4 1)

      % Autorise les numéros au milieu et au début d'une ligne.
      \override BarNumber.break-visibility = ##(#f #t #t)
    }
  }
}


% ============================================================
% Playback
% ============================================================

\score {
  <<
    \new Staff \with {
      midiInstrument = "acoustic grand"
    } {
      \unfoldRepeats {
        \global
        \bass
      }
    }

    \new Staff \with {
      midiInstrument = "acoustic grand"
    } {
      \unfoldRepeats {
        \global
        \melody
      }
    }
  >>

  \midi { }
}
