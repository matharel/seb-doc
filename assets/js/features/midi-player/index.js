import { Sequencer, WorkletSynthesizer } from 'spessasynth_lib';

export default function initMidiPlayer() {
    const root = document.querySelector('[data-midi-player]');
    if (!root) return;

    const $ = name => root.querySelector(`[data-${name}]`);
    const baseBpm = Number(root.dataset.tempo);
    let bpm = baseBpm;
    let context, synth, sequencer;
    let playing = false;
    const volumes = [...root.querySelectorAll('[data-channel]')];

    function setBpm(value) {
        bpm = Math.max(20, Math.min(300, value));
        $('bpm').textContent = `${bpm} BPM`;
        if (sequencer) sequencer.playbackRate = bpm / baseBpm;
    }

    function setGain(input) {
        input.nextElementSibling.textContent = `${input.value} %`;
        if (sequencer) {
            synth.midiChannels[Number(input.dataset.channel)]
                .setSystemParameter('gain', Number(input.value) / 100);
        }
    }

    function applySettings() {
        if (!sequencer) return;
        sequencer.playbackRate = bpm / baseBpm;
        sequencer.loopCount = $('loop').checked ? Infinity : 0;
        synth.midiChannels[0].setSystemParameter('keyShift', Number($('transpose').value));
        volumes.forEach(setGain);
    }

    function showPlaying(value) {
        playing = value;
        $('play').textContent = value ? 'Pause' : 'Lecture';
        $('status').textContent = value ? 'Lecture en cours.' : 'En pause.';
    }

    function pause() {
        if (!sequencer || !playing) return;
        sequencer.pause();
        showPlaying(false);
    }

    async function fetchBinary(url) {
        const response = await fetch(url);
        if (!response.ok) throw new Error(`${url} : HTTP ${response.status}`);
        return response.arrayBuffer();
    }

    async function init() {
        context = new AudioContext();
        await context.resume();
        await context.audioWorklet.addModule(root.dataset.worklet);
        synth = new WorkletSynthesizer(context);
        synth.connect(context.destination);
        await synth.soundBankManager.addSoundBank(await fetchBinary(root.dataset.soundfont), 'main');
        await synth.isReady;
        sequencer = new Sequencer(synth);
        const binary = await fetchBinary(root.dataset.src);
        const ready = new Promise((resolve, reject) => {
            sequencer.eventHandler.addEvent('songChange', 'midi-ready', resolve);
            sequencer.eventHandler.addEvent('midiError', 'midi-error', reject);
        });
        sequencer.loadNewSongList([{ binary }]);
        await ready;
        sequencer.skipToFirstNoteOn = false;
        sequencer.eventHandler.addEvent('songEnded', 'midi-ended', () => showPlaying(false));
    }

    $('slower').onclick = () => setBpm(bpm - 5);
    $('faster').onclick = () => setBpm(bpm + 5);
    $('reset').onclick = () => setBpm(baseBpm);
    $('loop').onchange = applySettings;
    $('transpose').onchange = applySettings;
    volumes.forEach(input => input.addEventListener('input', () => setGain(input)));

    document.addEventListener('keydown', event => {
        if (event.defaultPrevented || event.ctrlKey || event.altKey || event.metaKey) return;
        if (!sequencer && !root.contains(event.target)) return;
        if (event.target.closest('input, select, textarea, [contenteditable], audio, video, a[href]')) return;

        if (event.key === ' ' || event.key === 'Enter') {
        // Preserve native keyboard activation of other buttons.
        if (event.target.closest('button:not([data-play])')) return;

        event.preventDefault();

        if (event.repeat || $('play').disabled) return;

        if (event.key === ' ') {
        if (playing) {
        pause();
        sequencer.currentTime = 0;
        $('status').textContent = 'Arrêté.';
        return;
        }

        if (sequencer) sequencer.currentTime = 0;
        }

        $('play').click();
        return;
        }
        if (event.key === '-') setBpm(bpm - 5);
        else if (event.key === '+') setBpm(bpm + 5);
        else if (event.key === '=') setBpm(baseBpm);
        else return;
        event.preventDefault();
    });

    document.addEventListener('play', event => {
        if (event.target.matches('audio.lilypond-audio')) pause();
    }, true);

    $('play').onclick = async () => {
        $('play').disabled = true;
        try {
            if (!sequencer) {
                $('status').textContent = 'Chargement de la SoundFont…';
                await init();
            }
            if (playing) {
                pause();
            } else {
                await context.resume();
                if (sequencer.isFinished) sequencer.currentTime = 0;
                document.querySelectorAll('audio.lilypond-audio').forEach(audio => audio.pause());
                applySettings();
                sequencer.play();
                showPlaying(true);
            }
        } catch (error) {
            console.error('MIDI:', error);
            if (context) await context.close().catch(() => {});
            context = synth = sequencer = undefined;
            showPlaying(false);
            $('status').textContent = `Erreur : ${error?.message || String(error)}`;
        } finally {
            $('play').disabled = false;
        }
    };
}

initMidiPlayer();
