"""Moves the test scene into the game: levels/museum.tscn = museum_gallery_test.tscn plus the guard AI, the roles
and the thief's starting point (the test scene doesn't have them: it predates the AI and starts the thief in the Great Gallery).
Usage: python3 art/concepts/src/promote_test.py"""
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
print('levels/museum.tscn updated from the test scene')
