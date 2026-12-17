import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from cold_storage_model import LagerParameter, löse


def test_peak_shaving_unterszene():
    h = 24
    t_amb = [12.0 + 8.0 * __import__("math").sin(__import__("math").pi * (t - 6) / 14) for t in range(h)]
    p_sonst = [2.0] * h
    for t in range(11, 18):
        p_sonst[t] = 25.0 + 10.0 * __import__("math").sin(__import__("math").pi * (t - 11) / 7)

    basis = dict(
        horizont_h=h,
        t_umgebung=t_amb,
        p_sonst_kw=p_sonst,
        waermekapazitaet_kwh_k=200.0,
        u_wert_kw_k=1.2,
        q_max_kw=80.0,
        t_max=-17.5,
        t_start=-18.0,
        t_ende_min=-18.0,
        p_hilfs_kw=5.0,
    )
    ohne = löse(LagerParameter(t_min=-18.5, **basis))
    mit = löse(LagerParameter(t_min=-24.0, **basis))

    peak_ohne = ohne.attrs["peak_kw"]
    peak_mit = mit.attrs["peak_kw"]

    assert peak_mit <= peak_ohne
    assert peak_mit >= 5.0 + max(p_sonst) - 1e-6
    assert (ohne["t_lager_c"] >= -18.5 - 1e-6).all()
    assert (mit["t_lager_c"] >= -24.0 - 1e-6).all()
    assert (mit["t_lager_c"] <= -17.5 + 1e-6).all()
    assert (mit["q_kaelte_kw"] <= 80.0 + 1e-6).all()
    assert abs(ohne["p_el_kw"].max() - peak_ohne) < 1e-6
