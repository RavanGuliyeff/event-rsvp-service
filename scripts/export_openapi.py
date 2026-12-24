"""Write docs/openapi.yaml from the application. Run after changing the API."""

import os
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("DATABASE_PATH", ":memory:")

from rsvp.main import create_app  # noqa: E402

spec = create_app().openapi()
(ROOT / "docs" / "openapi.yaml").write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
print("docs/openapi.yaml updated")
