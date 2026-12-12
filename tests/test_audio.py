"""Local tests: python tests/test_audio.py (Mido; FFmpeg for the encoding test)."""
from pathlib import Path
from unittest.mock import patch
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import music_audio as audio
import mido

spec = importlib.util.spec_from_file_location('render_music', Path(sys.path[0]) / 'render-music.py')
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


def example(n=4, d=4, explicit=None, end=None):
    ppq = 480
    end = end or n * ppq * 4 // d
    midi = mido.MidiFile(ticks_per_beat=ppq)
    midi.tracks.append(mido.MidiTrack([
        mido.MetaMessage('time_signature', numerator=n, denominator=d),
        mido.MetaMessage('set_tempo', tempo=explicit or audio.DEFAULT_MARKER),
        mido.MetaMessage('end_of_track', time=end),
    ]))
    midi.tracks.append(mido.MidiTrack([
        mido.Message('program_change', program=0),
        mido.Message('note_on', note=60, velocity=100),
        mido.Message('note_off', note=60, time=120),
        mido.MetaMessage('end_of_track', time=end-120),
    ]))
    return midi


def clicks(midi):
    tick = 0
    result = []
    for msg in midi.tracks[-1]:
        tick += msg.time
        if msg.type == 'note_on':
            result.append((tick, msg.note))
    return result


class AudioTests(unittest.TestCase):
    def test_binary(self):
        midi = example()
        self.assertAlmostEqual(audio.prepare_midi(midi, 'rhythm', 80, True), 3)
        self.assertEqual(clicks(midi), [(0, 76), (480, 77), (960, 77), (1440, 77)])
        self.assertEqual(midi.tracks[1][1].channel, 9)
        self.assertEqual(midi.tracks[1][1].note, 37)
        self.assertEqual(midi.tracks[1][1].velocity, 100)
        self.assertEqual(midi.tracks[1][2].time, 120)

    def test_compound(self):
        for n in (6, 9, 12):
            midi = example(n, 8)
            self.assertAlmostEqual(audio.prepare_midi(midi, 'snippet', 80, True), n/3*.75)
            self.assertEqual([t for t, note in clicks(midi)], list(range(0, n*240, 720)))
            self.assertEqual(midi.tracks[1][1].note, 60)

    def test_explicit_and_trailing_rest(self):
        midi = example(6, 8, explicit=600000)
        self.assertAlmostEqual(audio.prepare_midi(midi, 'snippet', 80, False), 1.8)
        self.assertEqual(len(midi.tracks), 2)
        self.assertEqual(midi.tracks[0][1].tempo, 600000)

    def test_meter_and_tempo_change(self):
        midi = example(end=3360)
        midi.tracks[0] = mido.MidiTrack([
            mido.MetaMessage('time_signature', numerator=4, denominator=4),
            mido.MetaMessage('set_tempo', tempo=audio.DEFAULT_MARKER),
            mido.MetaMessage('time_signature', numerator=6, denominator=8, time=1920),
            mido.MetaMessage('set_tempo', tempo=500000),
            mido.MetaMessage('end_of_track', time=1440),
        ])
        self.assertAlmostEqual(audio.prepare_midi(midi, 'snippet', 80, True), 4.5)
        self.assertEqual(clicks(midi), [(0,76),(480,77),(960,77),(1440,77),(1920,76),(2640,77)])

    def test_attributes(self):
        self.assertEqual(render.attributes(''), {})
        self.assertEqual(render.attributes('{mode="rhythm" audio=true loop=true tempo=80}')['tempo'], '80')
        for raw in ('{audio=yes}', '{tempo=0}', '{tempo=80.5}', '{loop=1}'):
            with self.assertRaises(ValueError):
                render.attributes(raw)

    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            content = root / 'content'; content.mkdir()
            md = content / 'example.md'
            md.write_text('```lily\nc4 d e f\n```\n```lily {audio=true loop=true}\nc4 d e f\n```\n')
            output = root / 'assets/music'; cache = root / '.cache/lilypond'
            def fake_svg(code, mode, target): target.write_text('svg')
            def fake_audio(source, mode, attrs, target, font, script_dir): target.write_text('audio')
            with patch.multiple(render, ROOT=root, CONTENT=content, OUTPUT=output, CACHE=cache,
                                REVISION=root/'data/revision.json', SNIPPET=root/'snippet.ily'), \
                 patch.object(render.subprocess, 'check_output', return_value=b'lily'), \
                 patch.object(render, 'compile_svg', side_effect=fake_svg) as svg, \
                 patch.object(audio, 'compile_audio', side_effect=fake_audio) as aud, \
                 patch.object(audio, 'soundfont', return_value=root/'font.sf2'), \
                 patch.object(audio, 'environment', return_value=b'audio'):
                render.SNIPPET.write_text('')
                render.build(); render.build()
                self.assertEqual((svg.call_count, aud.call_count), (1, 1))
                md.write_text(md.read_text().replace('loop=true', 'loop=true tempo=100'))
                render.build(clean=True)
                self.assertEqual((svg.call_count, aud.call_count), (1, 2))
                self.assertEqual(len(list(output.glob('*.flac'))), 1)
                md.write_text('```lily\nc4 d e f\n```\n')
                render.build(clean=True)
                self.assertEqual(len(list(output.glob('*.flac'))), 0)
                self.assertEqual(len(list(output.glob('*.svg'))), 1)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg absent')
    def test_loop_samples(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d)/'input.wav'; target = Path(d)/'loop.flac'
            with wave.open(str(source), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(audio.RATE)
                w.writeframes(b'\x11\x01' * (audio.RATE * 4))
            audio.encode_audio(source, target, 1.5, True)
            raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(target),'-f','s16le','-'])
            self.assertEqual(len(raw)//2, round(1.5*audio.RATE))


if __name__ == '__main__':
    unittest.main(verbosity=2)
