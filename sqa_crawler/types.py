from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Dict, List, Optional


class CabinClass(str, Enum):
    ECONOMY = "ECONOMY"
    PREMIUM_ECONOMY = "PREMIUM_ECONOMY"
    BUSINESS = "BUSINESS"
    FIRST = "FIRST"


@dataclass
class SearchParams:
    origin: str
    destination: str
    depart_date: date
    return_date: Optional[date] = None
    adults: int = 1
    children: int = 0
    infants: int = 0
    cabin: CabinClass = CabinClass.ECONOMY
    one_way: bool = True


@dataclass
class RedemptionOption:
    flight_number: str
    cabin: CabinClass
    miles: int
    cash_component: Optional[float]
    currency: Optional[str]
    availability: str
    raw: Dict


@dataclass
class RedemptionResult:
    params: SearchParams
    options: List[RedemptionOption]

    @property
    def lowest_by_cabin(self) -> Dict[CabinClass, RedemptionOption]:
        lowest: Dict[CabinClass, RedemptionOption] = {}
        for option in self.options:
            existing = lowest.get(option.cabin)
            if existing is None or option.miles < existing.miles:
                lowest[option.cabin] = option
        return lowest
