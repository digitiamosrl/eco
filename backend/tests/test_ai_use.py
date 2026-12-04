import json
from pathlib import Path

import pytest

from app.personas.ai_use import AI_RATES_PATH, AiRates, ai_use_probability, load_ai_rates
from app.personas.audience import AI_ATTITUDE_BY_USE, HYPOTHESES, pool_weights
from app.personas.sampler import sample_attributes
from scripts.build_istat import build

FIXTURES = Path(__file__).parent / "fixtures" / "eurostat"
AUDIENCE_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "processed" / "linkedin_audience.json"
)
RATES = AiRates(
    by_size={"piccola": 14.2, "media": 27.6, "grande": 53.1, "totale": 16.4},
    by_sector={"C10-S951_X_K": 16.4, "J62_J63": 53.0, "C": 14.7},
)


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text("utf-8"))


def test_build_reads_the_latest_year_from_eurostat() -> None:
    data = build(_fixture("isoc_eb_ai"), _fixture("isoc_eb_ain2"))
    assert data["year"] == 2025
    assert data["by_size"] == {"piccola": 14.2, "media": 27.6, "grande": 53.1, "totale": 16.4}
    assert data["by_sector"]["J62_J63"] == 53.0
    assert data["sector_labels"]["C"] == "Manufacturing"


def test_committed_rates_match_the_fixtures() -> None:
    committed = json.loads(AI_RATES_PATH.read_text("utf-8"))
    assert committed == build(_fixture("isoc_eb_ai"), _fixture("isoc_eb_ain2"))
    assert load_ai_rates().by_size["grande"] == 53.1


def test_probability_is_the_size_rate_for_an_average_sector() -> None:
    assert ai_use_probability(RATES, "media", "Banking") == pytest.approx(0.276, abs=1e-3)


def test_probability_grows_with_size_and_with_an_ai_heavy_sector() -> None:
    it = [ai_use_probability(RATES, s, "Software Development") for s in ("piccola", "grande")]
    factory = ai_use_probability(RATES, "piccola", "Manufacturing")
    assert factory < it[0] < it[1] < 1


def test_micro_companies_take_the_small_company_rate() -> None:
    assert ai_use_probability(RATES, "micro", "Retail") == ai_use_probability(
        RATES, "piccola", "Retail"
    )


def test_conditioned_attitudes_keep_the_hypothesis_labels() -> None:
    for distribution in AI_ATTITUDE_BY_USE.values():
        assert list(distribution) == list(HYPOTHESES["ai_attitude"])
        assert sum(distribution.values()) == pytest.approx(1.0)


def test_sampler_assigns_ai_use_from_the_data() -> None:
    weights = pool_weights(json.loads(AUDIENCE_PATH.read_text("utf-8")))
    people = sample_attributes(weights, 200, seed=1, ai_rates=load_ai_rates())
    users = [p for p in people if p.uses_ai]
    assert 0.25 < len(users) / len(people) < 0.75  # pubblico soprattutto informatico
    big = [p.uses_ai for p in people if p.company_size == "grande"]
    small = [p.uses_ai for p in people if p.company_size in ("micro", "piccola")]
    assert sum(big) / len(big) > sum(small) / len(small)
    indifferent = next(label for label in HYPOTHESES["ai_attitude"] if "indifferente" in label)
    others = [p for p in people if not p.uses_ai]
    share = [sum(p.ai_attitude == indifferent for p in g) / len(g) for g in (users, others)]
    assert share[0] < share[1]
    assert people == sample_attributes(weights, 200, seed=1, ai_rates=load_ai_rates())


def test_sampler_without_rates_leaves_ai_use_unknown() -> None:
    weights = pool_weights(json.loads(AUDIENCE_PATH.read_text("utf-8")))
    assert all(p.uses_ai is None for p in sample_attributes(weights, 10, seed=1))
