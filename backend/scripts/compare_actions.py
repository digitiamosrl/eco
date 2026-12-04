"""Azioni del panel contro i tassi reali delle analytics LinkedIn, sugli stessi post.

Il panel sceglie la prima cosa che farebbe vedendo il post (reazione, commento, condivisione o
scorri oltre): è un'azione per visualizzazione, come reazioni / impressioni nelle analytics.
Una visualizzazione non è una persona (si può vedere un post più volte, e reagire e commentare):
il confronto vale come ordine di grandezza, non al decimale.
Legge un checkpoint di calibrate con il campo `action`. Da backend/:
    python -m scripts.compare_actions --posts POSTS.json --checkpoint VOTI.jsonl
"""

import argparse
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from app.report.calibration import kendall_tau_b
from scripts.calibrate import PublishedPost, checkpoint_rows, load_posts

# Azione del panel → conteggio delle analytics che le corrisponde.
REAL_FIELD = {"react": "reactions", "comment": "comments", "share": "reposts"}


def panel_actions(rows: Iterable[Mapping[str, object]]) -> dict[str, Counter[str]]:
    """Per post, quante personas hanno scelto ciascuna azione. Righe senza azione ignorate."""
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        if row.get("action"):
            counts[str(row["post"])][str(row["action"])] += 1
    return counts


def compare(posts: Sequence[PublishedPost], counts: Mapping[str, Counter[str]]) -> dict:
    """Quote complessive panel contro reali e, per ogni azione, tau tra i due ordinamenti."""
    answered = [p for p in posts if counts.get(p.id)]
    if not answered:
        raise ValueError("Checkpoint senza azioni: rilancia calibrate con questa versione.")
    impressions = sum(p.impressions for p in answered)
    total = sum(sum(counts[p.id].values()) for p in answered)
    result: dict[str, dict[str, float | None]] = {}
    for action, field in REAL_FIELD.items():
        panel = [counts[p.id][action] / sum(counts[p.id].values()) for p in answered]
        real = [getattr(p, field) / p.impressions for p in answered]
        result[action] = {
            "panel": sum(counts[p.id][action] for p in answered) / total,
            "real": sum(getattr(p, field) for p in answered) / impressions,
            "tau": kendall_tau_b(panel, real) if len(answered) >= 2 else None,
        }
    result["scroll"] = {
        "panel": sum(counts[p.id]["scroll"] for p in answered) / total,
        "real": 1 - sum(r["real"] for r in result.values()),
        "tau": None,
    }
    return {"posts": len(answered), "answers": total, "actions": result}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--posts", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary = compare(load_posts(args.posts), panel_actions(checkpoint_rows(args.checkpoint)))
    except ValueError as error:
        print(error)
        return 1
    print(f"{summary['posts']} post, {summary['answers']} risposte con azione")
    print(f"{'azione':10} {'panel':>8} {'reale':>8} {'tau':>6}")
    for action, row in summary["actions"].items():
        tau = "" if row["tau"] is None else f"{row['tau']:+.2f}"
        print(f"{action:10} {row['panel']:8.1%} {row['real']:8.2%} {tau:>6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
