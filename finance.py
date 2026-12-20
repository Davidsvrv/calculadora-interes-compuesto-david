"""Financial calculations for the compound-interest calculator."""

from dataclasses import dataclass
import math


PERIODS_PER_YEAR = {
    "Semanal": 52,
    "Mensual": 12,
    "Trimestral": 4,
    "Semestral": 2,
    "Anual": 1,
}


@dataclass(frozen=True)
class PeriodSnapshot:
    period: int
    balance: float
    contributed: float
    contribution: float


@dataclass(frozen=True)
class CalculationResult:
    final_balance: float
    total_contributed: float
    profit: float
    last_contribution: float
    period_count: int
    history: list[PeriodSnapshot]


def effective_period_rate(annual_rate: float, periods_per_year: int) -> float:
    if not math.isfinite(annual_rate) or annual_rate <= -1:
        raise ValueError("La rentabilidad debe ser finita y superior al -100 %.")
    if periods_per_year <= 0:
        raise ValueError("La periodicidad no es válida.")
    return math.pow(1 + annual_rate, 1 / periods_per_year) - 1


def calculate_geometric_contributions(
    contribution: float,
    periodicity: str,
    prepayable: bool,
    growth_rate: float,
    annual_return: float,
    years: float,
) -> CalculationResult:
    if not math.isfinite(contribution) or contribution < 0:
        raise ValueError("La aportación debe ser finita y no negativa.")
    if not math.isfinite(growth_rate) or growth_rate <= -1:
        raise ValueError("El crecimiento debe ser finito y superior al -100 %.")
    if not math.isfinite(years) or years <= 0:
        raise ValueError("El plazo debe ser finito y mayor que cero.")
    if periodicity not in PERIODS_PER_YEAR:
        raise ValueError("Seleccione una periodicidad válida.")

    periods_per_year = PERIODS_PER_YEAR[periodicity]
    period_count = int(round(years * periods_per_year))
    if period_count <= 0:
        raise ValueError("El plazo no contiene ningún período.")

    periodic_return = effective_period_rate(annual_return, periods_per_year)
    return_factor = 1 + periodic_return
    periodic_growth = effective_period_rate(growth_rate, periods_per_year)
    contribution_factor = 1 + periodic_growth
    balance = 0.0
    total_contributed = 0.0
    last_contribution = 0.0
    history = []

    try:
        for period_index in range(period_count):
            period_contribution = contribution * math.pow(contribution_factor, period_index)
            if prepayable:
                balance += period_contribution
                balance *= return_factor
            else:
                balance *= return_factor
                balance += period_contribution

            total_contributed += period_contribution
            last_contribution = period_contribution

            if not math.isfinite(balance) or not math.isfinite(total_contributed):
                raise ValueError("Los parámetros producen un resultado fuera del rango numérico.")

            history.append(PeriodSnapshot(
                period=period_index + 1,
                balance=balance,
                contributed=total_contributed,
                contribution=period_contribution,
            ))
    except OverflowError as error:
        raise ValueError("Los parámetros producen un resultado fuera del rango numérico.") from error

    return CalculationResult(
        final_balance=balance,
        total_contributed=total_contributed,
        profit=balance - total_contributed,
        last_contribution=last_contribution,
        period_count=period_count,
        history=history,
    )
