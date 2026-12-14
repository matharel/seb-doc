% Taille générale des portées (défaut : 20 pt)
#(set-global-staff-size 22)

\header {
  tagline = ##f                         % Supprimer la signature LilyPond
}

\paper {
  % line-width = 160\mm                 % Largeur disponible pour un système
  print-page-number = ##f               % Supprimer les numéros de page

    % Marges
  top-margin = 1\mm
  bottom-margin = 1\mm
  left-margin = 0\mm
  right-margin = 0\mm

  % Espacement entre les systèmes
  system-system-spacing.basic-distance = #16
  system-system-spacing.padding = #4

  % Hauteur automatique de la page
  page-breaking = #ly:one-page-breaking
}

\layout {
  indent = 0\mm                         % Supprimer le retrait initial
  short-indent = 0\mm                   % Retrait des systèmes suivants

  % ragged-right = ##f                    % Conserver l'espacement naturel
  % ragged-last = ##f                    % Ne pas justifier le dernier système

  \context {
    \Score
    \remove "Bar_number_engraver"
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
% --- Custom fingering functions ---

cf = #(define-event-function (n) (integer?)
  (make-music 'FingeringEvent 'text
    (markup #:circle (number->string n))))

uf = #(define-event-function (n) (integer?)
  (make-music 'FingeringEvent 'text
    (markup #:underline (number->string n))))
