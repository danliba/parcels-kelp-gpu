"""Second batch of planted defects for scratch copies (never the repository). Usage: mutate2.py <copy dir> <name>"""
import sys
from pathlib import Path

root = Path(sys.argv[1])
name = sys.argv[2]
MUT = {
    # step accepts any time_dir (G2.2a step pin)
    "timedir_accept": ("src/parcels/gpu/step/_cpu.py", "    if float(time_dir) not in (1.0, -1.0):\n", "    if False:\n"),
    # the KELP kernel may appear twice (G2.3a K2)
    "kelp_twice": ("src/parcels/_core/kernel.py", "    if n > 1:\n", "    if False:\n"),
    # an import of kelp hidden in a never-called function (G2.3a PK3)
    "pk3_plant": ("src/parcels/kelp/io/_io.py", "def kelp_output_codes", "def _never():\n    import kelp  # planted\n\n\ndef kelp_output_codes"),
}
path, old, new = MUT[name]
p = root / path
s = p.read_text()
assert s.count(old) == 1, (name, s.count(old))
p.write_text(s.replace(old, new))
print(f"planted {name} in {path}")
