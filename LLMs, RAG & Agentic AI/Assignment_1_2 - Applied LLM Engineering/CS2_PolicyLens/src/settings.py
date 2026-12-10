"""Load config.yaml and resolve paths against the CS2_PolicyLens folder."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
PIPELINE_VERSION = "1.2"


def load_config(path=None):
    cfg = yaml.safe_load(Path(path or ROOT / "src" / "config.yaml").read_text())
    for k, v in cfg["paths"].items():
        cfg["paths"][k] = (ROOT / v).resolve()
    cfg["embed"]["cache_dir"] = str(Path(cfg["embed"]["cache_dir"]).expanduser())
    return cfg


def strategy_for(cfg, collection):
    """Which chunking strategy a collection holds (collections are named in config.yaml)."""
    for strategy, name in cfg["index"]["collections"].items():
        if name == collection:
            return strategy
    raise SystemExit(f"unknown collection {collection!r}; config.yaml defines {cfg['index']['collections']}")
