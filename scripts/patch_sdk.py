"""Local compatibility experiment, not an upstream OpenMinion release."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "pyproject.toml"
s = p.read_text()
old = '"Pillow>=11,<13"'
assert s.count(old) == 1, "Unexpected upstream dependency metadata"
p.write_text(s.replace(old, '"Pillow>=13,<14"'))
(root / "CORTEXPAY-PATCH.txt").write_text(
    "CortexPay experimental modification: Pillow dependency range only. "
    "Upstream Apache-2.0 license retained. Compatibility requires testing.\n"
)
