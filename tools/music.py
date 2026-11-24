# Música do jogo: python3 tools/music.py [pasta] -> <pasta>/music_*.ogg (por omissão audio/)
# Escrita nota a nota em MIDI e tocada pelo fluidsynth com o soundfont FluidR3 (MIT): pacman -S fluidsynth soundfont-fluid
# As músicas em loop dizem o loop_offset (segundos) a pôr no Godot: a entrada só toca na primeira vez.
import array, os, random, struct, subprocess, sys, tempfile, wave

SF2 = '/usr/share/soundfonts/FluidR3_GM.sf2'
TPB = 480  # ticks por batida
Q = TPB  # semínima
BASS, KEYS, LEAD, VIBES, STRINGS, DRUMS = 0, 1, 2, 3, 4, 9


def vlq(n):
    out = [n & 0x7F]
    while n > 127:
        n >>= 7
        out.insert(0, (n & 0x7F) | 0x80)
    return bytes(out)


class Song:
    def __init__(self, bpm, swing=0.66):
        self.bpm, self.swing, self.ev = bpm, swing, []  # (tick, bytes)

    def at(self, bar, eighth):  # colcheias com swing: a segunda de cada par chega atrasada
        beat, off = divmod(eighth, 2)
        return int((bar * 4 + beat + off * self.swing) * TPB)

    def secs(self, bar):
        return bar * 4 * 60 / self.bpm

    def program(self, ch, prog):
        self.ev.append((0, bytes([0xC0 | ch, prog])))

    def note(self, ch, tick, key, length, vel, human=12):
        tick = max(0, tick + random.randint(-human, human))
        vel = max(1, min(127, vel + random.randint(-8, 8)))
        self.ev.append((tick, bytes([0x90 | ch, key, vel])))
        self.ev.append((tick + length, bytes([0x80 | ch, key, 0])))

    def save(self, path):
        evs = sorted(self.ev, key=lambda e: (e[0], e[1][0] & 0xF0 == 0x90))  # desligar antes de ligar no mesmo tick
        data, last = bytearray(vlq(0) + b'\xFF\x51\x03' + struct.pack('>I', 60_000_000 // self.bpm)[1:]), 0
        for t, b in evs:
            data += vlq(t - last) + b
            last = t
        data += vlq(TPB * 4) + b'\xFF\x2F\x00'  # um compasso de cauda para a reverberação
        with open(path, 'wb') as f:
            f.write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, TPB) + b'MTrk' + struct.pack('>I', len(data)) + data)


def render(song, name, out_dir, loop=None):
    """loop = (compasso onde começa, compasso onde acaba). O corpo tem de estar escrito três vezes seguidas:
    fica a entrada mais a cópia do meio, que já traz a cauda da primeira e as notas adiantadas da terceira."""
    with tempfile.TemporaryDirectory() as tmp:
        song.save(f'{tmp}/a.mid')
        subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.5', '-r', '44100', '-F', f'{tmp}/a.wav', SF2, f'{tmp}/a.mid'],
                       check=True, stderr=subprocess.DEVNULL)
        with wave.open(f'{tmp}/a.wav') as w:
            rate, ch = w.getframerate(), w.getnchannels()
            pcm = array.array('h', w.readframes(w.getnframes()))
        if loop:
            a, b = (int(song.secs(x) * rate) * ch for x in loop)
            pcm = pcm[:a] + pcm[b:b + b - a]
            print(f'music_{name}.ogg  loop_offset={song.secs(loop[0]):.3f}  dura {len(pcm) / ch / rate:.1f}s')
        else:  # toque curto: corta o silêncio do fim
            end = max(i for i, v in enumerate(pcm) if abs(v) > 40) // ch * ch + int(0.15 * rate) * ch
            pcm = pcm[:end]
        k = 29000 / max(map(abs, pcm))  # pico a -1 dB
        pcm = array.array('h', (int(v * k) for v in pcm))
        with wave.open(f'{tmp}/b.wav', 'w') as w:
            w.setnchannels(ch)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm.tobytes())
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{tmp}/b.wav', '-c:a', 'libvorbis', '-q:a', '4',
                        f'{out_dir}/music_{name}.ogg'], check=True)


# Ré menor. Para o baixo: fundamental e notas do acorde no registo grave. Para o piano: sem a fundamental.
CHORD = {
    'Dm': ([38, 41, 45, 36], [53, 57, 60, 64]),
    'Bb': ([34, 38, 41, 45], [50, 53, 57, 60]),
    'A7': ([33, 37, 40, 43], [49, 55, 58, 64]),
    'Gm': ([31, 34, 38, 41], [53, 57, 58, 62]),
    'Eb': ([39, 43, 34, 38], [55, 58, 62, 65]),
    'Em7b5': ([40, 43, 46, 38], [50, 55, 58, 62]),
}
A = ['Dm', 'Dm', 'Bb', 'A7', 'Dm', 'Dm', 'Gm', 'A7']
B = ['Bb', 'Bb', 'Gm', 'A7', 'Eb', 'Eb', 'Em7b5', 'A7']
# Melodias: compasso -> (colcheia, nota, colcheias de duração)
MEL_A = {
    0: [(3, 69, 1), (4, 72, 1), (7, 74, 3)],
    1: [(2, 72, 1), (3, 69, 1), (4, 65, 3)],
    2: [(1, 65, 1), (2, 69, 1), (3, 72, 1), (4, 76, 2), (6, 74, 2)],
    3: [(0, 73, 3), (4, 70, 1), (5, 69, 3)],
    4: [(3, 69, 1), (4, 72, 1), (7, 74, 3)],
    5: [(2, 77, 1), (3, 76, 1), (4, 74, 3)],
    6: [(1, 70, 1), (2, 74, 1), (3, 77, 2), (6, 76, 1), (7, 74, 1)],
    7: [(0, 73, 4), (5, 69, 1), (6, 64, 1)],
}
MEL_A2 = {  # a segunda volta: o mesmo motivo, mais atrevido
    0: [(3, 69, 1), (4, 72, 1), (5, 74, 1), (6, 77, 2)],
    1: [(0, 76, 1), (1, 74, 1), (2, 72, 2), (4, 69, 3)],
    2: [(1, 65, 1), (2, 69, 1), (3, 72, 1), (4, 76, 3), (7, 74, 1)],
    3: [(0, 73, 2), (2, 76, 2), (4, 70, 1), (5, 69, 3)],
    4: [(3, 69, 1), (4, 72, 1), (7, 74, 3)],
    5: [(2, 77, 1), (3, 76, 1), (4, 74, 3)],
    6: [(1, 70, 1), (2, 74, 1), (3, 77, 2), (6, 76, 1), (7, 74, 1)],
    7: [(0, 73, 4), (6, 69, 2)],
}
MEL_B = {  # a ponte, no vibrafone: notas mais longas
    0: [(0, 74, 3), (3, 72, 1), (4, 69, 4)],
    1: [(2, 65, 1), (3, 67, 1), (4, 69, 1), (5, 72, 3)],
    2: [(0, 70, 4), (4, 74, 2), (6, 72, 2)],
    3: [(0, 73, 4), (4, 76, 2), (6, 73, 2)],
    4: [(0, 70, 3), (3, 74, 1), (4, 79, 4)],
    5: [(2, 77, 1), (3, 75, 1), (4, 74, 4)],
    6: [(0, 70, 2), (2, 67, 2), (4, 74, 2), (6, 70, 2)],
    7: [(0, 73, 3), (3, 69, 1), (4, 67, 1), (5, 64, 1), (6, 61, 2)],
}
NIGHT = [(A, MEL_A, LEAD), (A, MEL_A2, LEAD), (B, MEL_B, VIBES), (A, MEL_A, LEAD)]


def drums(s, bar, style, fill=False, crash=False):
    if style == 'title':
        return
    for e in range(8) if style == 'tense' else (0, 2, 3, 4, 6, 7):  # prato de condução
        s.note(DRUMS, s.at(bar, e), 51, Q // 2, 62 if e % 2 == 0 else 45)
    for e in (2, 6):  # pé de choques no 2 e no 4
        s.note(DRUMS, s.at(bar, e), 44, Q // 2, 55)
    if style == 'tense':
        for e in (0, 4):
            s.note(DRUMS, s.at(bar, e), 36, Q // 2, 55)
    for e in random.sample(range(8), 4 if style == 'tense' else 2):  # toques fantasma na tarola
        s.note(DRUMS, s.at(bar, e), 38, Q // 4, 28)
    if fill:
        for e in (4, 5, 6, 7):
            s.note(DRUMS, s.at(bar, e), 38, Q // 4, 35 + e * 6)
    if crash:
        s.note(DRUMS, s.at(bar, 0), 49, Q * 2, 55)


def bass(s, bar, chord, nxt, style):
    tones, target = CHORD[chord][0], CHORD[nxt][0][0]
    approach = target + random.choice((-1, 1))  # chega à fundamental seguinte por meio tom
    if style == 'title':  # a dois tempos
        s.note(BASS, s.at(bar, 0), tones[0], int(Q * 1.8), 85)
        s.note(BASS, s.at(bar, 4), tones[2], int(Q * 1.6), 75)
    elif style == 'tense':  # colcheias insistentes sobre a fundamental
        line = [tones[0], tones[0], random.choice(tones[1:]), tones[0], tones[0], random.choice(tones[1:]), tones[0], approach]
        for e, k in enumerate(line):
            s.note(BASS, s.at(bar, e), k, Q // 3, 95 if e % 2 == 0 else 78)
    else:  # a andar, uma semínima de cada vez
        for b, k in enumerate([tones[0], random.choice(tones[1:3]), random.choice(tones[1:]), approach]):
            s.note(BASS, s.at(bar, b * 2), k, int(Q * 0.85), 90 if b % 2 == 0 else 80)


def comp(s, bar, chord, style, long=False):
    v = CHORD[chord][1]
    if style == 'title':
        for k in v:
            s.note(KEYS, s.at(bar, 0), k, int(Q * 3.5), 38, human=20)
    elif long:  # na ponte, acordes deitados
        for e in (0, 4):
            for k in v:
                s.note(KEYS, s.at(bar, e), k, int(Q * 1.8), 40, human=6)
    else:  # curtos, à Charleston
        for e in (3, 7):
            for k in v:
                s.note(KEYS, s.at(bar, e), k, Q // 3 if style == 'tense' else Q // 2, 55 if style == 'tense' else 48, human=6)
    if style == 'tense':  # cordas em trémulo por baixo de tudo
        for k in v[:2]:
            s.note(STRINGS, s.at(bar, 0), k - 12, Q * 4 - 30, 42, human=0)


def body(s, bar, sections, style):
    random.seed(5)  # as duas cópias do corpo saem iguais, para o loop fechar
    chords = [c for sec in sections for c in sec[0]]
    for i, (chs, mel, inst) in enumerate(sections):
        for j, ch in enumerate(chs):
            b, n = bar + i * 8 + j, i * 8 + j
            drums(s, b, style, fill=(j == 7), crash=(j == 0 and inst == VIBES))
            bass(s, b, ch, chords[(n + 1) % len(chords)], style)
            comp(s, b, ch, style, long=(inst == VIBES))
            for e, k, d in mel.get(j, []):
                s.note(inst, s.at(b, e), k, int(d * Q / 2 * 0.9), 70 if inst == VIBES else 80)


def night(style='night'):
    """A noite: jazz noir de vassouras em ré menor. 'tense' é o mesmo, mais depressa, para quando o alerta sobe:
    os compassos batem certo, por isso dá para saltar de uma para a outra no mesmo sítio (tempo × 100/124)."""
    s = Song(124 if style == 'tense' else 100, swing=0.6 if style == 'tense' else 0.66)
    for ch, p in [(BASS, 32), (KEYS, 4), (LEAD, 59), (VIBES, 11), (STRINGS, 44), (DRUMS, 40)]:
        s.program(ch, p)
    random.seed(1)
    for bar in range(4):  # entrada: baixo a dois tempos e bateria
        drums(s, bar, style)
        s.note(BASS, s.at(bar, 0), 38, int(Q * 1.6), 92)
        s.note(BASS, s.at(bar, 4), 33, int(Q * 1.4), 84)
        if bar % 2:
            s.note(BASS, s.at(bar, 7), 37, Q // 2, 70)
    size = 8 * len(NIGHT)
    for k in range(3):
        body(s, 4 + k * size, NIGHT, style)
    return s, (4, 4 + size)


def title():
    """Ecrã de título: o mesmo tema, devagar, só piano e contrabaixo."""
    s = Song(84, swing=0.62)
    for ch, p in [(BASS, 32), (KEYS, 0), (LEAD, 0)]:
        s.program(ch, p)
    random.seed(2)
    for bar in range(2):
        comp(s, bar, 'Dm', 'title')
        bass(s, bar, 'Dm', 'Dm', 'title')
    sections = [(A, MEL_A, LEAD), (B, MEL_B, LEAD)]
    for k in range(3):
        body(s, 2 + k * 16, sections, 'title')
    return s, (2, 18)


def win():
    """Saíram pela porta das traseiras: a banda sobe e acaba em ré maior."""
    s = Song(120, swing=0.5)
    for ch, p in [(BASS, 32), (KEYS, 4), (LEAD, 56), (DRUMS, 40)]:  # trompete aberto: já não é preciso silêncio
        s.program(ch, p)
    for e, k in enumerate([62, 66, 69, 74]):
        s.note(LEAD, s.at(0, e), k, Q // 2, 90, human=4)
    for k in [62, 66, 69, 73, 76]:
        s.note(KEYS, s.at(0, 4), k, Q * 4, 70, human=4)
    s.note(LEAD, s.at(0, 4), 78, Q * 3, 100, human=0)
    s.note(BASS, s.at(0, 4), 38, Q * 3, 100, human=0)
    s.note(DRUMS, s.at(0, 4), 49, Q * 3, 90, human=0)
    s.note(DRUMS, s.at(0, 4), 36, Q, 90, human=0)
    return s


def busted():
    """Apanhados: o trombone desce, meio tom de cada vez."""
    s = Song(90, swing=0.5)
    s.program(LEAD, 57)
    s.program(BASS, 32)
    for e, k in enumerate([53, 52, 51]):
        s.note(LEAD, s.at(0, e * 2), k, int(Q * 0.9), 95, human=0)
        s.note(BASS, s.at(0, e * 2), k - 24, int(Q * 0.9), 85, human=0)
    s.note(LEAD, s.at(0, 6), 50, Q * 3, 95, human=0)
    s.note(BASS, s.at(0, 6), 26, Q * 3, 90, human=0)
    return s


def empty():
    """Empty Pockets: escapaste, mas de mãos a abanar. O vibrafone sobe, o trompete encolhe os ombros."""
    s = Song(90, swing=0.5)
    for ch, p in [(BASS, 32), (VIBES, 11), (LEAD, 59)]:
        s.program(ch, p)
    for e, k in enumerate([62, 65, 69, 71]):  # ré menor com sexta: fica no ar
        s.note(VIBES, s.at(0, e), k, Q * 3, 70, human=0)
    s.note(BASS, s.at(0, 0), 38, Q * 4, 80, human=0)
    s.note(LEAD, s.at(0, 4), 69, int(Q * 0.8), 80, human=0)
    s.note(LEAD, s.at(0, 6), 65, Q * 3, 75, human=0)
    return s


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'audio'
    os.makedirs(out, exist_ok=True)
    for name, made in [('night', night()), ('tense', night('tense')), ('title', title())]:
        render(made[0], name, out, loop=made[1])
    for name, song in [('win', win()), ('busted', busted()), ('empty', empty())]:
        render(song, name, out)
