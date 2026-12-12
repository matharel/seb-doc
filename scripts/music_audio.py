"""Audio backend: LilyPond interprets music, Mido edits MIDI, FluidSynth renders it."""
from fractions import Fraction
from importlib.metadata import version
from pathlib import Path
import hashlib
import os
import subprocess
import tempfile

import mido

RATE = 44100
LOOP_DURATION = 180  # seconds
DEFAULT_MARKER = round(60_000_000 / 7)


def soundfont():
    paths = [os.environ['LILYPOND_SOUNDFONT']] if 'LILYPOND_SOUNDFONT' in os.environ else [
        '/usr/share/soundfonts/FluidR3_GM.sf2',
        '/usr/share/soundfonts/default.sf2',
        '/usr/share/sounds/sf2/default-GM.sf2',
        '/usr/share/sounds/sf2/FluidR3_GM.sf2',
    ]
    for path in paths:
        candidate = Path(path).expanduser().resolve()
        if candidate.is_file():
            return candidate
    raise ValueError('SoundFont GM introuvable : définir LILYPOND_SOUNDFONT')


def environment(font):
    """Called only when at least one audio block exists."""
    with font.open('rb') as stream:
        sf_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    return b'\0'.join([
        Path(__file__).read_bytes(),
        (Path(__file__).parent / 'audio.ily').read_bytes(),
        version('mido').encode(), sf_hash.encode(),
        subprocess.check_output(['fluidsynth', '--version']),
        subprocess.check_output(['ffmpeg', '-version']),
    ])


def beat_length(numerator, denominator, ppq):
    """Standard compound meters have three denominator units per beat."""
    group = 3 if numerator >= 6 and numerator % 3 == 0 else 1
    return Fraction(4 * ppq * group, denominator)


def add_clicks(midi, signatures, end):
    track = mido.MidiTrack()
    midi.tracks.append(track)
    last = 0
    ppq = midi.ticks_per_beat
    for i, (start, (num, den)) in enumerate(signatures):
        stop = signatures[i + 1][0] if i + 1 < len(signatures) else end
        step = beat_length(num, den, ppq)
        measure = Fraction(4 * ppq * num, den)
        beat = Fraction(start)
        while beat < stop:
            tick = round(beat)
            if tick >= stop:
                break
            strong = (beat - start) % measure == 0
            # GM high/low wood block; distinct from the played side stick.
            note = 76 if strong else 77
            off = min(stop, tick + max(1, round(min(step / 4, Fraction(ppq, 16)))))
            track.append(mido.Message('note_on', channel=9, note=note,
                                      velocity=84 if strong else 65, time=tick-last))
            track.append(mido.Message('note_off', channel=9, note=note, time=off-tick))
            last = off
            beat += step
    track.append(mido.MetaMessage('end_of_track', time=end-last))


def prepare_midi(midi, mode, tempo, metronome):
    """Keep LilyPond's event timing, velocities and end-of-track (including rests)."""
    signatures = {0: (4, 4)}
    end = 0
    explicit_at_start = False
    marker_found = False
    for track in midi.tracks:
        tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == 'time_signature':
                signatures[tick] = (msg.numerator, msg.denominator)
            elif msg.type == 'set_tempo' and tick == 0:
                if abs(msg.tempo - DEFAULT_MARKER) <= 2:
                    marker_found = True
                else:
                    explicit_at_start = True
        end = max(end, tick)
    if end <= 0:
        raise ValueError('durée musicale MIDI nulle')
    beat = beat_length(*signatures[0], midi.ticks_per_beat)
    fallback = round(Fraction(60_000_000 * midi.ticks_per_beat, tempo) / beat)
    for track in midi.tracks:
        tick = 0
        for i, msg in enumerate(track):
            tick += msg.time
            if msg.type == 'set_tempo' and abs(msg.tempo - DEFAULT_MARKER) <= 2:
                if tick == 0 and explicit_at_start:
                    # No duplicate tempo at the start overriding the actual mark.
                    track[i] = mido.MetaMessage('text', text='', time=msg.time)
                else:
                    track[i] = msg.copy(tempo=fallback)
            elif mode == 'rhythm' and msg.type in ('note_on', 'note_off'):
                track[i] = msg.copy(channel=9, note=37)
            elif mode == 'rhythm' and hasattr(msg, 'channel'):
                # Avoid piano programs/controllers on the percussion channel.
                track[i] = mido.MetaMessage('text', text='', time=msg.time)
    if not explicit_at_start and not marker_found:
        midi.tracks[0].insert(0, mido.MetaMessage('set_tempo', tempo=fallback))
    if metronome:
        add_clicks(midi, sorted((t, sig) for t, sig in signatures.items() if t < end), end)
    return midi.length

def encode_audio(source, target, duration, loop):
    filters = []

    if loop:
        samples = round(duration * RATE)
        if samples < 1:
            raise ValueError('audio : boucle trop courte')

        fade = min(round(RATE * .003), samples // 2)
        filters = ['apad', f'atrim=end_sample={samples}']

        if fade:
            filters.append(f'afade=t=out:ss={samples-fade}:ns={fade}')

        # Repeat complete patterns for at least LOOP_DURATION seconds.
        repetitions = (LOOP_DURATION * RATE + samples - 1) // samples

        if repetitions > 1:
            filters.append(f'aloop=loop={repetitions-1}:size={samples}')

    pending = target.with_suffix('.tmp')
    try:
        command = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
                   '-i', str(source)]
        if filters:
            command += ['-af', ','.join(filters)]
        subprocess.run(command + ['-c:a', 'flac', '-f', 'flac', str(pending)], check=True)
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)

def compile_audio(source, mode, attrs, target, font, script_dir):
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        (tmp / 'audio.ly').write_text(
            '\\version "2.26.0"\n\\include "snippet.ily"\n'
            '\\include "audio.ily"\n\n' + source + '\n', encoding='utf-8')
        subprocess.run(['lilypond', '-I', str(script_dir), '-dno-print-pages',
                        'audio.ly'], cwd=tmp, check=True)
        files = sorted(tmp.glob('*.midi')) + sorted(tmp.glob('*.mid'))
        if len(files) != 1:
            raise ValueError(f'audio : une seule partition MIDI attendue, {len(files)} obtenue(s)')
        midi = mido.MidiFile(files[0])
        duration = prepare_midi(midi, mode, int(attrs.get('tempo', '80')),
                                attrs.get('metronome') == 'true')
        midi.save(tmp / 'play.mid')
        subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', '0.5',
                        '-r', str(RATE), '-F', str(tmp / 'play.wav'), '-T', 'wav',
                        str(font), str(tmp / 'play.mid')], cwd=tmp, check=True)
        encode_audio(tmp / 'play.wav', target, duration, attrs.get('loop') == 'true')
