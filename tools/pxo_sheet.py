#!/usr/bin/env python3
"""pxo_sheet.py entrada.pxo saida.png: achata um .pxo numa folha, uma linha por etiqueta.

Lê o .pxo e não o gerador, por isso os retoques feitos à mão no Pixelorama passam para o jogo.
"""
import json
import sys
import zipfile
from PIL import Image

z = zipfile.ZipFile(sys.argv[1])
d = json.loads(z.read('data.json'))
w, h, layers = d['size_x'], d['size_y'], len(d['layers'])
tags = d['tags']
sheet = Image.new('RGBA', (w * max(t['to'] - t['from'] + 1 for t in tags), h * len(tags)))
for row, t in enumerate(tags):
    for col, f in enumerate(range(t['from'], t['to'] + 1)):
        for j in range(1, layers + 1):
            sheet.alpha_composite(Image.frombytes('RGBA', (w, h), z.read(f'image_data/frames/{f}/layer_{j}')), (col * w, row * h))
sheet.save(sys.argv[2])
print(sheet.size, ', '.join(f"{t['name']} {t['to'] - t['from'] + 1}" for t in tags))
