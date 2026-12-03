\score {
  <<
    \new ChordNames \harmonies

    \new Staff {
      \new Voice = "melodie" {
        \global
        \melody
      }
    }

    \new Lyrics \lyricsto "melodie" \paroles
  >>

  \layout {}
}

\score {
  <<
    \new Staff \with {
      midiInstrument = "acoustic grand"
    } {
      \unfoldRepeats {
        \transpose c c, \harmonies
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

  \midi {}
}
