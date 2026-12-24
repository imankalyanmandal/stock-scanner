"""Load a config file. A market file can build on another one with `extends: config.yaml`.

  extends: config.yaml         # start from these values ...
  replace: [market.benchmarks] # ... but take these blocks only from this file, not merged
  tracker: {target_pct: 30}    # everything else is merged key by key

So config_us.yaml holds only what differs from the India scan, and both share the same rules.
"""
import copy
from pathlib import Path

import yaml


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(path: str) -> dict:
    p = Path(path)
    over = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    parent = over.pop("extends", None)
    replace = over.pop("replace", None) or []
    if not parent:
        return over
    base = load_config(str(p.parent / parent))
    for dotted in replace:
        node, keys = base, dotted.split(".")
        for k in keys[:-1]:
            node = node.get(k) or {}
        node.pop(keys[-1], None)
    return deep_merge(base, over)
