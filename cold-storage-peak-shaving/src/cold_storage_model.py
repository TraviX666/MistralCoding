"""Optimierungsmodell: Kältelager mit strategischer Unterkühlung (Peak-Shaving).

Minimiert die maximale elektrische Leistungsaufnahme über den Zeithorizont,
indem das Lager in stromarmen Zeiten unterkühlt wird und in Spitzenlastzeiten
die Kältemaschine gedrosselt bzw. abgeschaltet wird.
"""

from dataclasses import dataclass, field

import pandas as pd
from pyomo.environ import (
    ConcreteModel,
    Constraint,
    NonNegativeReals,
    Objective,
    Param,
    RangeSet,
    Reals,
    Var,
    minimize,
    value,
)

from pyomo.contrib.appsi.base import TerminationCondition
from pyomo.contrib.appsi.solvers import Highs


@dataclass
class LagerParameter:
    horizont_h: int = 24
    zeitschritt_h: float = 1.0
    waermekapazitaet_kwh_k: float = 3000.0
    u_wert_kw_k: float = 0.35
    t_umgebung: list[float] = field(default_factory=list)
    t_min: float = -24.0
    t_max: float = -18.0
    t_start: float = -18.0
    t_ende_min: float | None = None
    q_max_kw: float = 80.0
    cop: float = 2.5
    p_hilfs_kw: float = 5.0
    p_sonst_kw: list[float] = field(default_factory=list)


def baue_modell(p: LagerParameter) -> ConcreteModel:
    n = p.horizont_h
    assert len(p.t_umgebung) == n, "t_umgebung braucht genau horizont_h Werte"
    assert len(p.p_sonst_kw) == n, "p_sonst_kw braucht genau horizont_h Werte"

    m = ConcreteModel()
    m.T = RangeSet(0, n - 1)
    m.p = Param(m.T, initialize=lambda mm, t: p.p_sonst_kw[t])
    m.t_amb = Param(m.T, initialize=lambda mm, t: p.t_umgebung[t])

    m.t_lager = Var(m.T, domain=Reals, bounds=(p.t_min, p.t_max))
    m.q_kalte = Var(m.T, domain=NonNegativeReals, bounds=(0, p.q_max_kw))
    m.p_el = Var(m.T, domain=NonNegativeReals)
    m.peak = Var(domain=NonNegativeReals)

    def bilanz(mm, t):
        if t == 0:
            vorher = p.t_start
        else:
            vorher = mm.t_lager[t - 1]
        wärmeeintrag = p.u_wert_kw_k * (mm.t_amb[t] - mm.t_lager[t])
        speicheränderung = (
            p.waermekapazitaet_kwh_k
            * (mm.t_lager[t] - vorher)
            / p.zeitschritt_h
        )
        return speicheränderung == wärmeeintrag - mm.q_kalte[t]

    def leistung(mm, t):
        return mm.p_el[t] == mm.q_kalte[t] / p.cop + p.p_hilfs_kw + mm.p[t]

    def peak_grenze(mm, t):
        return mm.peak >= mm.p_el[t]

    m.bilanz = Constraint(m.T, rule=bilanz)
    m.leistung = Constraint(m.T, rule=leistung)
    m.peak_grenze = Constraint(m.T, rule=peak_grenze)

    if p.t_ende_min is not None:
        m.ende_temperatur = Constraint(
            expr=m.t_lager[n - 1] >= p.t_ende_min
        )

    m.ziel = Objective(expr=m.peak, sense=minimize)
    return m


def löse(p: LagerParameter) -> pd.DataFrame:
    modell = baue_modell(p)
    solver = Highs()
    ergebnis = solver.solve(modell)
    if ergebnis.termination_condition != TerminationCondition.optimal:
        raise RuntimeError(f"Keine optimale Lösung: {ergebnis.termination_condition}")

    df = pd.DataFrame(
        {
            "stunde": list(range(p.horizont_h)),
            "t_lager_c": [value(modell.t_lager[t]) for t in modell.T],
            "q_kaelte_kw": [value(modell.q_kalte[t]) for t in modell.T],
            "p_el_kw": [value(modell.p_el[t]) for t in modell.T],
            "p_sonst_kw": list(p.p_sonst_kw),
            "t_umgebung_c": list(p.t_umgebung),
        }
    )
    df.attrs["peak_kw"] = value(modell.peak)
    return df
