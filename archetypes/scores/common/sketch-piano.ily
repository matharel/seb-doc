\score {
  <<
    \new ChordNames \harmonies

    \new PianoStaff <<
      \new Staff = "right" {
        \new Voice = "melodie" {
          \global
          \clef treble
          \melody
        }
      }

      \new Lyrics \lyricsto "melodie" \paroles

      \new Staff = "left" {
        \global
        \clef bass
        \set fingeringOrientations = #'(down)
        \override Fingering.direction = #DOWN
        \bass
      }
    >>
  >>

  \layout {}
}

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

  \midi {}
}
