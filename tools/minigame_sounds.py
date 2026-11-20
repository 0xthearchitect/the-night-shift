# Sons dos mini-jogos (teste): python3 tools/minigame_sounds.py -> audio/mg_*.wav
import math, random, struct, wave

RATE = 22050
random.seed(7)


def save(name, samples):
    with wave.open(f'audio/mg_{name}.wav', 'w') as w:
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


lp = 0.0


def low(x, k):  # filtro passa-baixo simples
    global lp
    lp += (x - lp) * k
    return lp


save('tick', make(0.03, lambda t: 0.25 * noise() * env(t, 0, 0.003) + 0.15 * math.sin(t * 2 * math.pi * 2400) * env(t, 0, 0.006)))
save('click', make(0.12, lambda t: 0.7 * noise() * env(t, 0, 0.004) + 0.5 * math.sin(t * 2 * math.pi * 3100) * env(t, 0, 0.03)
                   + 0.3 * math.sin(t * 2 * math.pi * 1800) * env(t, 0, 0.05)))
save('clunk', make(0.35, lambda t: 0.9 * math.sin(t * 2 * math.pi * (110 - 60 * t)) * env(t, 0.002, 0.09) + 0.5 * low(noise(), 0.2) * env(t, 0, 0.05)))
save('crash', make(0.7, lambda t: 0.9 * low(noise(), 0.35) * env(t, 0.003, 0.18) + 0.4 * math.sin(t * 2 * math.pi * 70) * env(t, 0, 0.12)))
save('rip', make(0.35, lambda t: 0.7 * low(noise(), 0.5) * env(t, 0.03, 0.12) * (0.6 + 0.4 * math.sin(t * 2 * math.pi * 45))))
save('tink', make(0.25, lambda t: 0.5 * math.sin(t * 2 * math.pi * 4200) * env(t, 0, 0.06) + 0.3 * math.sin(t * 2 * math.pi * 6100) * env(t, 0, 0.04)))
save('pop', make(0.12, lambda t: 0.7 * math.sin(t * 2 * math.pi * (500 - 2500 * t)) * env(t, 0.004, 0.03)))
save('beep', make(0.5, lambda t: 0.45 * (1 if math.sin(t * 2 * math.pi * 1300) > 0 else -1) * (1 if (t % 0.25) < 0.15 else 0) * 0.6))
save('key', make(0.05, lambda t: 0.4 * math.sin(t * 2 * math.pi * 900) * env(t, 0, 0.012)))
save('ok', make(0.35, lambda t: 0.4 * math.sin(t * 2 * math.pi * (880 if t < 0.12 else 1320)) * env(t % 0.12 if t < 0.24 else t - 0.12, 0.003, 0.08)))


def vault(t):  # três trincos a correr e depois a porta pesada a abrir, a ranger
    bolts = sum(0.6 * random.uniform(-1, 1) * env(t - k, 0, 0.012) + 0.4 * math.sin((t - k) * 2 * math.pi * 900) * env(t - k, 0, 0.03)
                for k in (0.0, 0.12, 0.24) if t >= k)
    creak = 0.35 * math.sin(t * 2 * math.pi * (180 + 40 * math.sin(t * 23))) * env(t - 0.6, 0.15, 0.5) if t > 0.6 else 0
    return bolts + creak


save('vault', make(1.6, vault))


def locker(t):  # o vigia verdadeiro aos pontapés dentro do cacifo de metal: duas pancadas surdas e a chapa a vibrar
    out = 0.0
    for k, amp in ((0.0, 1.0), (0.2, 0.75)):
        if t >= k:
            u = t - k
            out += amp * (0.8 * math.sin(u * 2 * math.pi * (75 - 40 * u)) * env(u, 0.002, 0.07)
                          + 0.5 * low(noise(), 0.15) * env(u, 0, 0.03)
                          + 0.12 * sum(math.sin(u * 2 * math.pi * f) for f in (330, 517, 802)) * env(u, 0.001, 0.12))
    return out


save('locker', make(0.6, locker))
