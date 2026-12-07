"""The online demo, as a Vercel Python function: skyydb over made-up databases built in
/tmp when it starts. SKYYDB_DEMO makes the app refuse every change and fetch nothing."""

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(tempfile.mkdtemp(prefix="skyydb-demo-"))

os.environ["SKYYDB_DEMO"] = "1"
os.environ["SKYYDB_PALETTE"] = str(SITE / "no-palette.json")
os.environ["TZ"] = "Asia/Kuala_Lumpur"
time.tzset()

sys.path.insert(0, str(ROOT))
from demo.seed import seed  # noqa: E402

for folder in ("plugins", "templates", "static"):
    shutil.copytree(ROOT / folder, SITE / folder, ignore=shutil.ignore_patterns("__pycache__"))
shutil.copytree(ROOT / "schema", SITE / "schema")
for name in ("datasette.yaml", "metadata.yaml"):
    shutil.copy(ROOT / name, SITE / name)
shutil.copytree(ROOT / "demo" / "themes", SITE / "themes")
seed(SITE)

from datasette.app import Datasette  # noqa: E402

app = Datasette([], config_dir=SITE).app()
