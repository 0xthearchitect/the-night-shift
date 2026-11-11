"""Passa a cena de teste para o jogo: levels/museum.tscn = museum_gallery_test.tscn com a IA dos guardas, os papéis
e o ponto de partida do ladrão (o teste não os tem: foi feito antes da IA e põe o ladrão na Great Gallery).
Uso: python3 art/concepts/src/promote_test.py"""
import re
from pathlib import Path
s = Path('levels/museum_gallery_test.tscn').read_text()
s = s.replace('instance=ExtResource("1_main")]\n', 'instance=ExtResource("1_main")]\nsmart_guards = true\n', 1)
for node, role in {'Guard2': 'inspector', 'Guard3': 'doorman', 'Guard6': 'runner', 'Reinforcement1': 'runner', 'Reinforcement2': 'inspector'}.items():
    s, k = re.subn(rf'(\[node name="{node}"[^\n]*\]\n(?:[^\[\n][^\n]*\n)*?guard_name = "[^"]*"\n)', rf'\1role = "{role}"\n', s, count=1)
    assert k == 1, node
s, k = re.subn(r'(\[node name="Accomplice" parent="\." index="3"\]\n)position = Vector2\([^)]*\)', r'\1position = Vector2(56, 504)', s)
assert k == 1
Path('levels/museum.tscn').write_text(s)
print('levels/museum.tscn atualizado a partir do teste')
