\version "2.26.0"

\header {
  \include "../common/header.ily"
  subtitle = ""
}

\include "../common/global.ily"
\include "../common/layout.ily"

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

\include "../common/sketch.ily"
% \include "../common/sketch-piano.ily"
