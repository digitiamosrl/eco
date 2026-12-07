"""Quanto è probabile che l'azienda di una persona usi già l'IA, dai dati ISTAT/Eurostat.

I dati danno la quota per dimensione e per settore, non incrociate: le due si combinano sulla
scala dei logit rispetto al totale, così un'informatica grande non supera il 100%.
Misurano le imprese che usano l'IA, non l'atteggiamento della persona.
"""

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from app.config import REPO_ROOT

AI_RATES_PATH = REPO_ROOT / "data" / "processed" / "istat" / "ai_imprese.json"
TOTAL_SECTOR = "C10-S951_X_K"  # tutte le attività rilevate

# Settori LinkedIn del nostro pubblico → codici NACE della rilevazione. Finanza, istruzione,
# sanità e pubblica amministrazione non sono rilevati: restano sul totale.
INDUSTRY_NACE = {
    "IT Services and IT Consulting": "J62_J63",
    "Software Development": "J62_J63",
    "IT System Custom Software Development": "J62_J63",
    "Computer and Network Security": "J62_J63",
    "Information Services": "J62_J63",
    "Data Infrastructure and Analytics": "J62_J63",
    "Technology, Information and Internet": "J",
    "Technology, Information and Media": "J",
    "Internet Publishing": "J",
    "Telecommunications": "J61",
    "Business Consulting and Services": "M",
    "Strategic Management Services": "M",
    "Advertising Services": "M",
    "Marketing Services": "M",
    "Design Services": "M",
    "Graphic Design": "M",
    "Research Services": "M",
    "Engineering Services": "M",
    "Legal Services": "M",
    "Accounting": "M",
    "Human Resources Services": "N",
    "Staffing and Recruiting": "N",
    "Pharmaceutical Manufacturing": "C19-C23",
    "Industrial Machinery Manufacturing": "C26-C33",
    "Automation Machinery Manufacturing": "C26-C33",
    "Appliances, Electrical, and Electronics Manufacturing": "C26-C33",
    "Manufacturing": "C",
    "Retail": "G47",
    "Transportation, Logistics, Supply Chain and Storage": "H",
    "Real Estate": "L",
}


@dataclass(frozen=True)
class AiRates:
    """Percentuali da ai_imprese.json: per dimensione (con «totale») e per codice NACE."""

    by_size: Mapping[str, float]
    by_sector: Mapping[str, float]


def load_ai_rates(path: Path = AI_RATES_PATH) -> AiRates:
    data = json.loads(path.read_text("utf-8"))
    return AiRates(by_size=data["by_size"], by_sector=data["by_sector"])


def _logit(percent: float) -> float:
    p = min(max(percent / 100, 0.001), 0.999)
    return math.log(p / (1 - p))


def ai_use_probability(rates: AiRates, company_size: str, industry: str) -> float:
    """Probabilità che l'azienda usi l'IA, per dimensione e settore LinkedIn."""
    # shortcut: le micro (<10 addetti) non sono rilevate e prendono il dato delle piccole,
    # che probabilmente le sovrastima; da rivedere se ISTAT pubblica il dato sotto i 10.
    size = rates.by_size["piccola" if company_size == "micro" else company_size]
    total = rates.by_sector[TOTAL_SECTOR]
    sector = rates.by_sector.get(INDUSTRY_NACE.get(industry, TOTAL_SECTOR), total)
    score = _logit(size) + _logit(sector) - _logit(total)
    return 1 / (1 + math.exp(-score))
