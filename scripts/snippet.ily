% Taille générale des portées (défaut : 20 pt)
% #(set-global-staff-size 20)

\header {
  tagline = ##f                         % Supprimer la signature LilyPond
}

\paper {
  % line-width = 160\mm                 % Largeur disponible pour un système
  print-page-number = ##f               % Supprimer les numéros de page
}

\layout {
  indent = 0\mm                         % Supprimer le retrait initial
  short-indent = 0\mm                   % Retrait des systèmes suivants

  ragged-right = ##t                    % Conserver l'espacement naturel
  % ragged-last = ##t                    % Ne pas justifier le dernier système

  \context {
    \Score
    % \remove "Bar_number_engraver"     % Supprimer les numéros de mesure
  }

  \context {
    \Voice
    % \override Fingering.font-size = #-5
  }

  \context {
    \ChordNames
    % \override ChordName.font-size = #0
  }
}
