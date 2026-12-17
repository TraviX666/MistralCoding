"""Demo: Peak-Shaving durch strategische Unterkühlung eines Kältelagers.

Vergleicht zwei Szenarien über 24 h:
  1. Ohne Unterkühlung: Lagertemperatur darf nur bis zum Sollwert sinken.
  2. Mit Unterkühlung: Lagertemperatur darf bis zur Unterkühlungsgrenze sinken.

Ein zusätzlicher Lastgang (z. B. Gabelstapler-Ladegeräte, Türen) erzeugt in den
Nachmittagsstunden eine Spitzenlast, die das Lager durch Vorkühlen abfedert.
"""

import math
import sys

sys.path.insert(0, "src")

from cold_storage_model import LagerParameter, löse


def umgebung_profil(h: int) -> list[float]:
    return [12.0 + 8.0 * math.sin(math.pi * (t - 6) / 14) for t in range(h)]


def lastgang_profil(h: int) -> list[float]:
    sonst = [2.0] * h
    for t in range(11, 18):
        sonst[t] = 25.0 + 10.0 * math.sin(math.pi * (t - 11) / 7)
    return sonst


def main() -> None:
    h = 24
    basis = dict(
        horizont_h=h,
        t_umgebung=umgebung_profil(h),
        p_sonst_kw=lastgang_profil(h),
        waermekapazitaet_kwh_k=200.0,
        u_wert_kw_k=1.2,
        q_max_kw=80.0,
        t_max=-17.5,
        t_start=-18.0,
        t_ende_min=-18.0,
    )

    szenarien = {
        "Ohne Unterkühlung (t_min = -18.5 °C)": LagerParameter(t_min=-18.5, **basis),
        "Mit Unterkühlung  (t_min = -24 °C)": LagerParameter(t_min=-24.0, **basis),
    }

    ergebnisse = {name: löse(p) for name, p in szenarien.items()}

    name_ohne = "Ohne Unterkühlung (t_min = -18.5 °C)"
    name_mit = "Mit Unterkühlung  (t_min = -24 °C)"

    peaks = {name: df.attrs["peak_kw"] for name, df in ergebnisse.items()}
    referenz = peaks[name_ohne]

    print("Szenario-Vergleich (Spitzenlast):")
    for name, peak in peaks.items():
        print(f"  {name}: {peak:6.1f} kW")

    einsparung = referenz - peaks[name_mit]
    print(f"\nPeak-Reduktion durch Unterkühlung: {einsparung:.1f} kW "
          f"({100 * einsparung / referenz:.1f} %)")

    df = ergebnisse[name_mit]
    print("\nStundenwerte (mit Unterkühlung):")
    print(df.round(2).to_string(index=False))

    for name, df in ergebnisse.items():
        dateiname = f"ergebnis_{name.split()[0].lower()}.csv"
        df.to_csv(dateiname, index=False)
        print(f"\nGeschrieben: {dateiname}")


if __name__ == "__main__":
    main()
