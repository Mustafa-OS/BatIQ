"""Write the API's OpenAPI document to packages/contracts/openapi.json (no server needed)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    from batiq_api.main import create_app

    spec = create_app().openapi()
    out = ROOT / "packages" / "contracts" / "openapi.json"
    out.write_text(json.dumps(spec, indent=2, sort_keys=False) + "\n")
    print(f"wrote {out.relative_to(ROOT)} ({len(spec['paths'])} paths, {len(spec['components']['schemas'])} schemas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
