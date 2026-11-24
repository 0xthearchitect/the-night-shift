# Efeitos do jogo: python3 tools/game_sounds.py [pasta] -> <pasta>/sfx_*.wav (por omissão audio/)
# Sintetizados como os dos mini-jogos (tools/minigame_sounds.py); os toques musicais estão em tools/music.py.
import math, os, random, struct, sys, wave

RATE = 22050
OUT = sys.argv[1] if len(sys.argv) > 1 else 'audio'
random.seed(11)


def save(name, samples):
    k = min(1, 0.9 / max(map(abs, samples)))  # nunca satura: o que passa dos 90% desce todo por igual
    samples = [v * k for v in samples]
    with wave.open(f'{OUT}/sfx_{name}.wav', 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, s)) * 30000)) for s in samples))


def env(t, attack, decay):
    return min(1, t / attack) * math.exp(-t / decay) if attack else math.exp(-t / decay)


def make(secs, f):
    return [f(i / RATE) for i in range(int(secs * RATE))]


def noise():
    return random.uniform(-1, 1)


class Low:  # passa-baixo de um polo; band = low(k1) - low(k2)
    def __init__(self, k):
        self.k, self.y = k, 0.0

    def __call__(self, x):
        self.y += (x - self.y) * self.k
        return self.y


def radio():  # o walkie-talkie: estalido, chiado de rádio, estalido
    a, b = Low(0.5), Low(0.08)

    def f(t):
        n = noise()
        hiss = (a(n) - b(n)) * 1.6 * (1 if 0.03 < t < 0.33 else 0) * (0.7 + 0.3 * math.sin(t * 90))
        clicks = sum(0.8 * env(t - c, 0, 0.002) * noise() for c in (0.0, 0.33) if t >= c)
        return 0.6 * hiss + clicks
    return make(0.4, f)


def alarm():  # peça descoberta: sirene de dois tons, abafada como se viesse de outra sala
    lp = Low(0.25)

    def f(t):
        freq = 880 if int(t / 0.22) % 2 == 0 else 660
        sq = 1 if math.sin(t * 2 * math.pi * freq) > 0 else -1
        return 0.5 * lp(sq) * min(1, t / 0.01) * min(1, (1.4 - t) / 0.2)
    return make(1.4, f)


def step(seed):  # passo de sapato no chão do museu
    random.seed(seed)
    lp = Low(0.15)
    pitch = random.uniform(85, 110)
    return make(0.14, lambda t: 0.8 * math.sin(t * 2 * math.pi * (pitch - 200 * t)) * env(t, 0.002, 0.03)
                + 0.5 * lp(noise()) * env(t, 0.001, 0.02) + 0.15 * noise() * env(t, 0, 0.004))


def sneak(seed):  # o cúmplice, de ténis: mais curto, mais abafado, mais baixo
    random.seed(seed + 50)
    lp = Low(0.08)
    pitch = random.uniform(140, 170)
    return make(0.09, lambda t: 0.35 * math.sin(t * 2 * math.pi * pitch) * env(t, 0.004, 0.015) + 0.3 * lp(noise()) * env(t, 0.003, 0.02))


def cam():  # trocar de câmara: um "chhh" curto de neve, sem pancada (com estalido forte soava a tiro)
    a, b = Low(0.5), Low(0.15)

    def f(t):
        n = noise()
        hiss = (a(n) - b(n)) * min(1, t / 0.015) * math.exp(-max(0, t - 0.03) / 0.05)
        tick = 0.12 * math.sin(t * 2 * math.pi * 900) * env(t, 0.001, 0.006)  # o comutador, ao de leve
        return 0.5 * hiss + tick
    return make(0.2, f)


def blip():  # a voz dos guardas: uma sílaba curta; o tom muda no Godot (pitch_scale) para cada um
    lp = Low(0.3)

    def f(t):
        saw = 2 * ((t * 220) % 1) - 1
        return 0.6 * lp(saw) * (1 + 0.5 * math.sin(t * 2 * math.pi * 660)) * min(1, t / 0.005) * min(1, (0.06 - t) / 0.02)
    return make(0.06, f)


def creak(secs, f0, f1, wobble):  # madeira ou mola a ranger: serra rápida com o tom a tremer
    lp, ph = Low(0.35), [0.0]

    def f(t):
        ph[0] += (f0 + (f1 - f0) * t / secs + 25 * math.sin(t * wobble)) / RATE
        pulse = 1 if (ph[0] % 1) < 0.12 else 0  # impulsos = o "estalar" da madeira
        return 0.7 * lp(pulse - 0.12) * min(1, t / 0.02) * min(1, (secs - t) / 0.08)
    return make(secs, f)


def door(opening):  # porta da sala de segurança: trinco + dobradiça; a fechar, a pancada
    lp = Low(0.12)
    hinge = creak(0.5, 240, 170, 23) if opening else []
    latch = make(0.05, lambda t: 0.8 * noise() * env(t, 0, 0.004) + 0.4 * math.sin(t * 2 * math.pi * 1900) * env(t, 0, 0.01))
    if opening:
        return latch + [0.0] * 600 + hinge
    thud = make(0.35, lambda t: 0.9 * math.sin(t * 2 * math.pi * (70 - 30 * t)) * env(t, 0.002, 0.08) + 0.5 * lp(noise()) * env(t, 0, 0.05))
    return [a + (latch[i - 300] if 300 <= i < 300 + len(latch) else 0) for i, a in enumerate(thud)]


def click():  # botão das respostas e dos menus
    return make(0.04, lambda t: 0.5 * noise() * env(t, 0, 0.0015) + 0.4 * math.sin(t * 2 * math.pi * 1400) * env(t, 0, 0.008))


def heartbeat():  # suspeita alta: tum-tum; o Godot repete-o mais depressa à medida que sobe
    def beat(t):
        return math.sin(t * 2 * math.pi * (55 - 20 * t)) * env(t, 0.004, 0.06) if t >= 0 else 0
    return make(0.6, lambda t: 0.9 * beat(t) + 0.6 * beat(t - 0.18))


def steal():  # peça simples para o saco: pano a roçar e o tilintar do que vai lá dentro
    a, b = Low(0.4), Low(0.05)

    def f(t):
        n = noise()
        swish = (a(n) - b(n)) * math.sin(math.pi * min(1, t / 0.25))
        return 0.6 * swish * (t < 0.25) + (0.3 * math.sin(t * 2 * math.pi * 2600) * env(t - 0.22, 0, 0.05) if t > 0.22 else 0)
    return make(0.4, f)


def reinforce():  # reforço: a campainha da entrada principal e a porta pesada
    lp = Low(0.1)

    def f(t):
        buzz = (1 if math.sin(t * 2 * math.pi * 120) > 0 else -1) * 0.25 * (t < 0.45) * min(1, (0.45 - t) / 0.03)
        slam = (0.9 * math.sin(t * 2 * math.pi * (55 - 20 * t)) + 0.4 * lp(noise())) * env(t - 0.6, 0.002, 0.12) if t > 0.6 else 0
        return lp(buzz) * 2 + slam
    return make(1.1, f)


def room():  # zumbido da sala de segurança, em loop de 4 s: ventoinha, rede elétrica e o relógio da parede
    lp, lp2 = Low(0.02), Low(0.3)

    def f(t):
        hum = 0.06 * math.sin(t * 2 * math.pi * 50) + 0.03 * math.sin(t * 2 * math.pi * 100)  # ciclos inteiros em 4 s
        fan = 0.25 * lp(noise()) * (1 + 0.2 * math.sin(t * 2 * math.pi * 3))
        tick = sum(0.35 * lp2(noise()) * env(t - s, 0, 0.004) for s in (0, 1, 2, 3) if 0 <= t - s < 0.03)
        return hum + fan + tick
    return make(4.0, f)


def power(down):  # falha de luz: o relé dispara e o zumbido morre; ao voltar, o relé e as lâmpadas a pestanejar
    def f(t):
        relay = 0.8 * noise() * env(t, 0, 0.006)
        if down:
            hz = 100 * max(0.05, 1 - t / 0.9)
            return relay + 0.5 * math.sin(t * 2 * math.pi * hz) * max(0, 1 - t / 1.0)
        flicker = 0.4 * noise() * env((t - 0.15) % 0.17, 0, 0.01) * (0.15 < t < 0.7)
        return relay + flicker + 0.35 * math.sin(t * 2 * math.pi * 100) * min(1, t / 0.8)
    return make(1.1, f)


def static_loop():  # câmara avariada: neve contínua, baixa, com estalidos; loop de 2 s
    a, b = Low(0.7), Low(0.1)

    def f(t):
        n = noise()
        crackle = 0.5 * noise() * (random.random() < 0.002)
        return 0.3 * (a(n) - b(n)) + crackle
    return make(2.0, f)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    save('radio', radio())
    save('alarm', alarm())
    for k in range(3):
        save(f'step{k + 1}', step(k))
        save(f'sneak{k + 1}', sneak(k))
    save('cam', cam())
    save('blip', blip())
    save('door_open', door(True))
    save('door_close', door(False))
    save('chair', creak(0.35, 380, 300, 40))
    save('click', click())
    save('heartbeat', heartbeat())
    save('steal', steal())
    save('reinforce', reinforce())
    save('room', room())
    save('power_down', power(True))
    save('power_up', power(False))
    save('static', static_loop())
