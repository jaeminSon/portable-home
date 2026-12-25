"""catalog.toml: what can be bought. The page gets the same table."""
import tomllib
from pathlib import Path

CATALOG = tomllib.loads((Path(__file__).resolve().parent.parent / "catalog.toml").read_text(encoding="utf-8"))
