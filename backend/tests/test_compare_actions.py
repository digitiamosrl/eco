from pathlib import Path

import pytest

from scripts.calibrate import PublishedPost, checkpoint_rows
from scripts.compare_actions import compare, panel_actions


def _post(post_id: str, reactions: int, comments: int = 0) -> PublishedPost:
    return PublishedPost(
        id=post_id,
        text="Testo",
        published_at="2026-01-10",
        impressions=100,
        reactions=reactions,
        comments=comments,
        reposts=0,
    )


ROWS = [
    {"persona": "a", "post": "p1", "score": 4, "action": "react"},
    {"persona": "b", "post": "p1", "score": 3, "action": "comment"},
    {"persona": "a", "post": "p2", "score": 1, "action": "scroll"},
    {"persona": "b", "post": "p2", "score": 2, "action": "react"},
    {"persona": "c", "post": "p2", "score": 2},  # checkpoint vecchio: niente azione
]


def test_panel_actions_count_per_post_and_skip_rows_without_action() -> None:
    counts = panel_actions(ROWS)
    assert counts["p1"] == {"react": 1, "comment": 1}
    assert sum(counts["p2"].values()) == 2


def test_compare_puts_panel_shares_next_to_real_rates() -> None:
    summary = compare([_post("p1", 10, comments=2), _post("p2", 2)], panel_actions(ROWS))
    react = summary["actions"]["react"]
    assert react["panel"] == pytest.approx(0.5)
    assert react["real"] == pytest.approx(0.06)
    assert react["tau"] is None  # stessa quota di reazioni nei due post: ordine indefinito
    assert summary["actions"]["scroll"]["real"] == pytest.approx(1 - 0.06 - 0.01)
    assert summary["answers"] == 4


def test_compare_refuses_a_checkpoint_without_actions() -> None:
    with pytest.raises(ValueError, match="senza azioni"):
        compare([_post("p1", 10)], panel_actions([{"persona": "a", "post": "p1", "score": 2}]))


def test_checkpoint_rows_skip_a_truncated_line_and_keep_the_action(tmp_path: Path) -> None:
    path = tmp_path / "voti.jsonl"
    full = '{"persona": "a", "post": "p1", "score": 3, "action": "react"}'
    path.write_text(f'{full}\n{{"persona": "b", "po', "utf-8")
    assert panel_actions(checkpoint_rows(path))["p1"] == {"react": 1}
