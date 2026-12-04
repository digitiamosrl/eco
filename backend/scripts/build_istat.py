"""Quota di imprese italiane che usano l'IA, da Eurostat a data/processed/istat/.

È la rilevazione ISTAT «Imprese e ICT», pubblicata da Eurostat (isoc_eb_ai, isoc_eb_ain2):
solo percentuali aggregate, nessun dato personale. Solo libreria standard. Da backend/:
    python -m scripts.build_istat
"""

import argparse
import itertools
import json
import urllib.request
from pathlib import Path
from typing import Any

from app.config import REPO_ROOT

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
QUERY = "?geo=IT&indic_is=E_AI_TANY&unit=PC_ENT"
OUT = REPO_ROOT / "data" / "processed" / "istat" / "ai_imprese.json"
# Classi di Eurostat con le etichette di persona.schema.json; le micro (<10) non sono rilevate.
SIZES = {"10-49": "piccola", "50-249": "media", "GE250": "grande", "GE10": "totale"}


def _fetch(dataset: str) -> dict[str, Any]:
    with urllib.request.urlopen(API.format(dataset=dataset) + QUERY, timeout=60) as response:
        return json.load(response)


def series(data: dict[str, Any], dimension: str) -> dict[str, dict[str, float]]:
    """Dal formato JSON-stat di Eurostat a {anno: {categoria della dimensione: valore}}."""
    dims, sizes = data["id"], data["size"]
    strides = [1] * len(dims)
    for i in range(len(dims) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]
    indexes = [data["dimension"][d]["category"]["index"].items() for d in dims]
    out: dict[str, dict[str, float]] = {}
    for combo in itertools.product(*indexes):
        flat = sum(position * strides[i] for i, (_, position) in enumerate(combo))
        value = data["value"].get(str(flat))
        if value is not None:
            keys = dict(zip(dims, (code for code, _ in combo), strict=True))
            out.setdefault(keys["time"], {})[keys[dimension]] = round(value, 1)
    return out


def build(by_size: dict[str, Any], by_sector: dict[str, Any]) -> dict[str, Any]:
    sizes, sectors = series(by_size, "size_emp"), series(by_sector, "nace_r2")
    year = max(set(sizes) & set(sectors))
    labels = by_sector["dimension"]["nace_r2"]["category"]["label"]
    return {
        "source": "ISTAT, rilevazione «Imprese e ICT», via Eurostat isoc_eb_ai e isoc_eb_ain2",
        "license": "Eurostat: riuso libero con citazione della fonte",
        "measure": "% di imprese con almeno 10 addetti che usano almeno una tecnologia di IA",
        "year": int(year),
        "by_size": {SIZES[code]: value for code, value in sizes[year].items() if code in SIZES},
        "by_sector": dict(sorted(sectors[year].items())),
        "sector_labels": {code: labels[code] for code in sorted(sectors[year])},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    data = build(_fetch("isoc_eb_ai"), _fetch("isoc_eb_ain2"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"Anno {data['year']}, per dimensione: {data['by_size']}. Scritto {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
