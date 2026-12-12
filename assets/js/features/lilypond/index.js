export default function initLilypond() {
    const selector = 'audio.lilypond-audio';
    if (!document.querySelector(selector)) return;

    document.addEventListener('play', event => {
        if (!event.target.matches(selector)) return;

        document.querySelectorAll(selector).forEach(audio => {
            if (audio !== event.target) audio.pause();
        });
    }, true);
}
