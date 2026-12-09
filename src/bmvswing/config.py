from pathlib import Path
import yaml

def load_config(path=None):
    p = Path(path) if path else Path(__file__).resolve().parents[2] / "config" / "config.yaml"
    with open(p, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
