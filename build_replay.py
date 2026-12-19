"""Generate the static evidence viewer from the application UI."""

import shutil
from pathlib import Path

out = Path("dist")
out.mkdir(exist_ok=True)
page = Path("index.html").read_text()
needle = 'location.pathname.endsWith("replay.html")'
assert needle in page
(out / "index.html").write_text(page.replace(needle, "true"))
for file in ["logo.svg", "examples.json", "Demo.mp4"]:
    shutil.copyfile(file, out / file)
