import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from app.personas.ai_use import AiRates, ai_use_probability
from app.personas.audience import AI_ATTITUDE_BY_USE, quota

_OWNER_SENIORITIES = frozenset({"Owner", "Partner"})
_NO_COHERENT_MATCH = "Nessuna combinazione coerente di attributi per le personas."


@dataclass(frozen=True)
class Attributes:
    seniority: str
    company_size: str
    job_function: str
    industry: str
    region: str
    ai_attitude: str
    linkedin_use: str
    uses_ai: bool | None = None  # None: pool senza i dati ISTAT sull'uso dell'IA


def _coherent(seniority: str, company_size: str) -> bool:
    # shortcut: una sola regola (titolari e soci non guidano una grande azienda), servono
    # più regole solo se i dati reali mostrano altre combinazioni impossibili.
    return not (seniority in _OWNER_SENIORITIES and company_size == "grande")


def is_coherent(attributes: Attributes) -> bool:
    return _coherent(attributes.seniority, attributes.company_size)


def _repaired_sizes(seniorities: Sequence[str], sizes: Sequence[str]) -> list[str]:
    """Scambia la dimensione aziendale tra personas finché nessuna combinazione è incoerente."""
    fixed = list(sizes)
    for i, seniority in enumerate(seniorities):
        if _coherent(seniority, fixed[i]):
            continue
        for j, other in enumerate(seniorities):
            if _coherent(seniority, fixed[j]) and _coherent(other, fixed[i]):
                fixed[i], fixed[j] = fixed[j], fixed[i]
                break
        else:
            raise ValueError(_NO_COHERENT_MATCH)
    return fixed


def _with_ai_use(
    people: Sequence[Attributes], rates: AiRates, rng: random.Random
) -> list[Attributes]:
    """Uso dell'IA in azienda estratto dal dato; l'atteggiamento a quota dentro ciascun gruppo."""
    uses = [rng.random() < ai_use_probability(rates, p.company_size, p.industry) for p in people]
    attitudes: dict[bool, list[str]] = {}
    for group in (True, False):
        size = uses.count(group)
        attitudes[group] = rng.sample(quota(AI_ATTITUDE_BY_USE[group], size), size)
    return [
        replace(person, uses_ai=used, ai_attitude=attitudes[used].pop())
        for person, used in zip(people, uses, strict=True)
    ]


def sample_attributes(
    weights: Mapping[str, Mapping[str, float]],
    n: int,
    seed: int,
    ai_rates: AiRates | None = None,
) -> list[Attributes]:
    """n personas con le distribuzioni di ogni attributo rispettate a quota, accoppiate a caso.

    Con ai_rates l'uso dell'IA in azienda segue i dati ISTAT per dimensione e settore, e
    l'atteggiamento verso l'IA dipende da quello invece che dalla sola ipotesi.
    """
    rng = random.Random(seed)
    columns = {dimension: rng.sample(quota(w, n), n) for dimension, w in sorted(weights.items())}
    columns["company_size"] = _repaired_sizes(columns["seniority"], columns["company_size"])
    people = [
        Attributes(**{dimension: column[i] for dimension, column in columns.items()})
        for i in range(n)
    ]
    return people if ai_rates is None else _with_ai_use(people, ai_rates, rng)
