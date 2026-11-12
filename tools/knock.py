#!/usr/bin/env python3
"""Gera audio/knock.wav: duas pancadas de nós dos dedos numa porta de madeira ("knock knock").
Só biblioteca padrão. Correr outra vez reescreve o ficheiro."""
import math, random, struct, wave
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parent.parent / 'audio/knock.wav'


def knock(n):
    """Uma pancada: um clique seco e três modos da porta, cada um a morrer mais depressa que o anterior."""
    out = []
    rnd = random.Random(n)
    for i in range(int(RATE * 0.16)):
        t = i / RATE
        body = (math.sin(2 * math.pi * 150 * t) * math.exp(-t * 38)
                + 0.55 * math.sin(2 * math.pi * 345 * t) * math.exp(-t * 60)
                + 0.3 * math.sin(2 * math.pi * 620 * t) * math.exp(-t * 95))
        click = (rnd.random() * 2 - 1) * math.exp(-t * 900)
        out.append(0.75 * body + 0.45 * click)
    return out


def main():
    total = [0.0] * int(RATE * 0.55)
    for k, at in enumerate((0.0, 0.19)):  # a segunda um pouco mais fraca, como quem bate a sério
        for i, v in enumerate(knock(k)):
            total[int(at * RATE) + i] += v * (1.0 if k == 0 else 0.85)
    peak = max(abs(v) for v in total)
    OUT.parent.mkdir(exist_ok=True)
    with wave.open(str(OUT), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', int(v / peak * 0.8 * 32767)) for v in total))
    print(OUT, len(total) / RATE, 's')


if __name__ == '__main__':
    main()
