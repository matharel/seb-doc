% LilyPond 2.26 — mise en page
% Décommenter uniquement les réglages nécessaires.
% Les valeurs commentées sont des exemples, pas nécessairement les valeurs par défaut.

% Taille globale de la notation : 20 pt par défaut. 18 = compact ; 23 = grand.
#(set-global-staff-size 20)

\paper {
  % NOTE:--- Diagnostic ------------------------------------------------
  % annotate-spacing = ##t             % Afficher les distances sur le PDF (temporaire)

  % forcer la partition à tenir sur une seule page
  page-count = 1

  % --- Format et marges ------------------------------------------
  % #(set-paper-size "a4")             % Portrait (format par défaut)
  % #(set-paper-size "a4" 'landscape)  % Paysage (alternative)

  top-margin = 10\mm                 % Marge haute
  bottom-margin = 10\mm              % Marge basse
  left-margin = 15\mm                % Marge gauche
  right-margin = 15\mm               % Marge droite
  % line-width = 180\mm                % Largeur utile (alternative aux deux marges)
  % Vérifier les marges imprimables de l'imprimante (notamment à 5 mm).

  % Recto-verso / reliure (remplace les marges gauche et droite)
  % two-sided = ##t
  % inner-margin = 15\mm               % Marge intérieure
  % outer-margin = 10\mm               % Marge extérieure
  % binding-offset = 5\mm              % Supplément côté reliure

  % --- Justification verticale -----------------------------------
  ragged-bottom = ##f                % Répartir les systèmes sur la hauteur
  ragged-last-bottom = ##f           % Idem sur la dernière page (même page unique)

  % Espace minimal entre le bloc de titre et la musique
  markup-system-spacing.padding = 3


  % --- Espacement entre systèmes et textes -----------------------
  % Unité : interligne de portée, et non mm.
  % basic-distance   : écart naturel entre points de référence.
  % minimum-distance : limite de compression entre points de référence.
  % padding          : blanc minimal entre les objets (anti-collision).
  % stretchability   : facilité relative d'étirement (0 = non extensible sauf collision).

  % system-system-spacing.basic-distance = 12
  % system-system-spacing.minimum-distance = 8
  % system-system-spacing.padding = 2
  % system-system-spacing.stretchability = 60

  % markup-system-spacing.basic-distance = 6  % Titre ou texte -> système suivant
  % markup-system-spacing.padding = 2          % Blanc minimal sous le titre
  % score-markup-spacing.padding = 2      % Dernier système -> texte qui suit
  % score-system-spacing.padding = 3      % Entre deux scores sans texte intermédiaire
  % top-markup-spacing.padding = 1        % Haut de zone imprimable -> titre
  % top-system-spacing.padding = 1        % Haut de zone imprimable -> système
  % last-bottom-spacing.padding = 1       % Dernier système/texte -> bas de zone imprimable

  % --- Pagination ------------------------------------------------
  % page-count = 1                     % Imposer une page (vérifier le rendu)
  % system-count = 4                   % Imposer 4 systèmes pour le score
  % systems-per-page = 4               % Imposer 4 systèmes par page
  % max-systems-per-page = 5           % Limiter le nombre de systèmes par page
  % min-systems-per-page = 3           % Risque de débordement si trop élevé
  % Éviter de cumuler les contraintes de pagination.

  % page-breaking = #ly:one-page-breaking % Hauteur de PDF variable, PAS un A4 forcé

  % --- Numéros de page -------------------------------------------
  % print-page-number = ##f            % Masquer les numéros de page
  % print-first-page-number = ##t      % Afficher le numéro sur la première page
  % first-page-number = 1              % Numéro de départ
}

\layout {
  % --- Largeur et alignement des systèmes ------------------------
  indent = 0                           % Pas de retrait au premier système
  short-indent = 0                     % Pas de retrait aux systèmes suivants
  % ragged-right = ##f                 % Étendre tous les systèmes à la largeur utile
  % ragged-last = ##t                  % Dernier système à sa longueur naturelle (##f = justifié)

  \context {
    \Score

    % --- Numéros de mesure ---------------------------------------
    barNumberVisibility = #(modulo-bar-number-visible 4 1) % Sélection 1, 5, 9...
    \override BarNumber.break-visibility = ##(#f #t #t) % Milieu/début, pas fin de ligne
    % \override BarNumber.font-size = #-2             % Taille des numéros
    % \override BarNumber.stencil = ##f              % Masquer tous les numéros

    % --- Densité horizontale des notes ----------------------------
    % \override SpacingSpanner.spacing-increment = #1.0       % Plus compact (défaut 1.2)
    % \override SpacingSpanner.shortest-duration-space = #1.8 % Espace des notes les plus brèves
    % \override SpacingSpanner.base-shortest-duration = \musicLength 16
    % Pour base-shortest-duration : durée de référence plus longue = espacement plus serré.
    % Tester un réglage à la fois.
  }

  \context {
    \ChordNames
    \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.padding = #1.5 % Accord -> portée
    % \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.basic-distance = #3
    \override ChordName.font-size = #0              % Taille des symboles d'accords default #1
  }

  % --- Piano : espace entre les deux portées ---------------------
  % \context {
  %   \PianoStaff
  %   \override StaffGrouper.staff-staff-spacing.basic-distance = #10
  %   \override StaffGrouper.staff-staff-spacing.minimum-distance = #7
  %   \override StaffGrouper.staff-staff-spacing.padding = #1.5
  % }

  % --- Paroles ---------------------------------------------------
  \context {
    \Lyrics
    % \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.basic-distance = #4
    % \override VerticalAxisGroup.nonstaff-relatedstaff-spacing.padding = #1 % Vers la portée associée
    % \override VerticalAxisGroup.nonstaff-unrelatedstaff-spacing.padding = #1 % Vers l'autre portée
    % \override VerticalAxisGroup.nonstaff-nonstaff-spacing.padding = #1     % Entre couplets superposés
    \override LyricText.font-size = #-1            % Taille du texte default = #1
    % \override LyricSpace.minimum-distance = #0.8 % Espacement entre syllabes
  }

  % --- Doigtés ---------------------------------------------------
  \context {
    \Voice
    \override Fingering.font-size = #-6            % Taille des doigtés (défaut : -5)
  }
}

% Sauts manuels : écrire \break ou \pageBreak aux barres de mesure dans la musique.
% Pour gagner une page : ajuster les marges, puis les espacements, puis la taille
% des portées si nécessaire. Garder la lisibilité prioritaire, surtout pour débutants.
% Documentation : https://lilypond.org/doc/v2.26/Documentation/notation/page-layout
