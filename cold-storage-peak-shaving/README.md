# Kältelager mit strategischer Unterkühlung — Peak-Shaving-Optimierung

Kleines LP-Optimierungsmodell (Pyomo + HiGHS) für ein Kältelager. Das Lager kühlt
in stromarmen Zeiten voraus (strategische Unterkühlung unter den Sollwert), um in
Stunden mit hoher Last die Kältemaschine zu drosseln oder ganz abzustellen und so
die **maximale elektrische Leistungsaufnahme (Spitzenlast)** über den Horizont zu
minimieren.

## Modellformulierung

Index `t = 0 … T−1` (Stunden), Zeitschritt `Δt` (h).

**Entscheidungsvariablen**

| Variable | Bedeutung | Einheit |
|---|---|---|
| `T[t]` | Lagertemperatur | °C |
| `Q[t]` | abgegebene Kälteleistung | kW |
| `P[t]` | elektrische Leistung | kW |
| `Peak` | maximale elektrische Leistung über den Horizont | kW |

**Zielfunktion**

```
min Peak
```

**Nebenbedingungen**

Wärmebilanz des Lagers (Euler vorwärts):

```
C_th · (T[t] − T[t−1]) / Δt = UA · (T_amb[t] − T[t]) − Q[t]
```

mit `T[−1] = T_start` (Anfangstemperatur).

Leistung und Peak:

```
P[t] = Q[t] / COP + P_aux + P_sonst[t]
Peak ≥ P[t]  ∀ t
```

Temperaturband (Unterkühlungsgrenze bis Obergrenze) und Kältekapazität:

```
T_min ≤ T[t] ≤ T_max
0 ≤ Q[t] ≤ Q_max
```

Optional: geforderte Endtemperatur `T[T−1] ≥ T_ende` (Ware zum Horizontende
wieder auf Sollwert).

Das Modell ist ein LP (keine Binärvariablen) und löst daher in Sekundenbruchteilen.

## Szenario-Demo

`run_demo.py` vergleicht über 24 h mit einem zusätzlichen Lastgang (z. B.
Gabelstapler-Ladegeräte mit Spitzen nachmittags):

| Szenario | Unterkühlungsgrenze | Spitzenlast |
|---|---|---|
| Ohne Unterkühlung (starrer Sollwert ± 0,5 K) | −18,5 °C | 42,6 kW |
| Mit Unterkühlung | −24 °C | 39,7 kW |

→ **Peak-Reduktion um 2,8 kW (6,7 %)**; die Kältemaschine steht in den
Lastspitzen Stunden komplett still, das Lager kühlt zuvor aktiv vor.

## Verwendung

```bash
pip install -r requirements.txt
python3 run_demo.py
```

Eigene Szenarien:

```python
from src.cold_storage_model import LagerParameter, löse

p = LagerParameter(
    horizont_h=48,
    t_umgebung=[...],        # °C pro Stunde
    p_sonst_kw=[...],        # kW Zusatzlast pro Stunde
    t_min=-24.0,             # Unterkühlungsgrenze
    t_max=-15.0,             # zulässige Obergrenze
    t_start=-18.0,
    t_ende_min=-18.0,
    q_max_kw=80.0,
    cop=2.5,
)
ergebnis = löse(p)
print(ergebnis.attrs["peak_kw"])
```

## Erweiterungsideen

- Temperaturabhängiges COP (besserer Wirkungsgrad bei kalter Umgebung)
- Zeitvariable Strompreise (Spotmarkt) als alternative oder gewichtete Zielfunktion
- Leistungspreis-Komponente (€/kW Spitzenlast) statt reiner kW-Minimierung
- Binärvariable für Ein/Aus-Verhalten und Mindestlaufzeiten der Kältemaschine
- Mehrere Lagerzonen mit gekoppelter Kälteerzeugung
