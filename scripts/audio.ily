% A recognizable fallback, replaced in Python by the requested beat tempo.
hugoAudioMidi = \midi { \tempo 4 = 7 }

#(define (hugo-audio-score score)
   (if (ly:score? score)
       (let* ((music (ly:score-music score))
              (played music)
              (result (ly:make-score played)))
         (ly:score-add-output-def! result (ly:output-def-clone (ly:parser-lookup 'hugoAudioMidi)))
         result)
       score))

#(set! toplevel-score-handler
   (lambda (score) (collect-scores-for-book (hugo-audio-score score))))
#(set! book-score-handler
   (lambda (book score) (ly:book-add-score! book (hugo-audio-score score))))
#(set! bookpart-score-handler book-score-handler)
#(set! toplevel-music-handler
   (lambda (music) (collect-music-aux toplevel-score-handler music)))
#(set! book-music-handler
   (lambda (book music)
     (collect-music-aux (lambda (score) (book-score-handler book score)) music)))
#(set! bookpart-music-handler book-music-handler)
