import os, sys, numpy as np
stage = sys.argv[1]; E = os.environ; RES = E["RES"]; S = f"{RES}/{stage}/sweeps/"
IREF = float(E["IREF_UA"]); VQ0 = float(E["VQ"]); VDD = float(E["VDD"])
TS, RAMP = float(E["TS_NS"]) * 1e-9, float(E["RAMP_NS"]) * 1e-9; TEND = TS + RAMP + 300e-9; nan = float("nan")
def conds():
    s = E.get("CONDS", "tt:27")
    if s == "all": return [(c, t) for c in "tt ss ff sf fs".split() for t in (-20, 27, 85)]
    return [(x.split(":")[0], int(x.split(":")[1])) for x in s.split()]
def ld(f):
    d = np.loadtxt(f); return d if d.ndim == 2 else d.reshape(1, -1)
def win(d, ks):                                    # ramp window of a sweep: after the step to 0, up to the end of the ramp
    t = d[:, 0]; m = (t >= TS + 60e-9) & (t <= TS + 50e-9 + RAMP)
    return [d[m, 2 * k + 1] for k in ks]
def mirror(f):
    d = ld(f); x, vref, io = win(d, (0, 1, 2)); io = -io * 1e6
    o = np.argsort(x); x, vref, io = x[o], vref[o], io[o]
    vr = vref[np.argmin(abs(x - 0.9))]; i09 = np.interp(0.9, x, io); ir = np.interp(vr, x, io)
    ok = np.where(abs(io / ir - 1) <= 0.01)[0] if ir > 0 else []
    return [vr, i09, ir, (ir - IREF) / IREF * 100,
            (0.9 - vr) / ((i09 - ir) * 1e-6) / 1e3 if abs(i09 - ir) > 1e-3 else nan, x[ok[0]] if len(ok) else nan]
def pair(f):
    d = ld(f); x, i1, i2 = win(d, (0, 1, 2)); i1, i2 = -i1 * 1e6, -i2 * 1e6; di = i1 - i2
    gm = np.polyfit(x, di, 1)[0]
    off = np.interp(0, di, x) if (di.min() < 0 < di.max() and gm > 0) else nan
    return [np.interp(off, x, i1 + i2) if off == off else nan, off * 1e3, gm]
def noise(f):
    d = ld(f); t = d[:, 0]; tg = np.arange(TS + 300e-9, TEND - 5e-9, 0.2e-9)
    g = lambda k: np.interp(tg, t, d[:, 2 * k + 1])
    def rip(y): r = y - np.polyval(np.polyfit(tg, y, 1), tg); return (r.max() - r.min()) * 1e3
    isub, idd = g(2) * 1e6, -g(3) * 1e6
    return [g(0).mean(), g(1).mean(), rip(g(0)), rip(g(1)), np.max(abs(isub)), isub.max() - isub.min(), idd.mean()]
def last(d, k, w=200e-9): t = d[:, 0]; m = t >= TEND - w; return d[m, 2 * k + 1].mean()
def heater(f): d = ld(f); return [-last(d, 0) * 1e3]
def idle(f):
    d = ld(f); lk = [abs(last(d, k)) * 1e9 for k in range(1, 7)]
    return [-last(d, 0) * 1e6, max(lk), lk[5]]
def status(tag):                                   # control block status (uo_out) must show the requested mode, no error
    exp = {"mg": (1, 0, 0), "mc": (1, 0, 1), "pg": (0, 1, 0), "pc": (0, 1, 1), "n": (1, 1, 0), "ht": (1, 0, 0)}
    bad = 0
    for nm, (m0, m1, st) in exp.items():
        d = ld(S + f"st_{nm}_{tag}.txt"); b = [int(d[-1, 2 * k + 1] > VDD / 2) for k in range(8)]
        ok = b[0] == 1 and b[7] == 0 and b[2] == m0 and b[3] == m1 and b[4] == st and b[1] == 0
        if nm == "ht": ok = ok and b[5] == 1
        if nm == "n": ok = ok and b[6] == 1
        bad += (not ok)
    d = ld(S + f"st_idle_{tag}.txt"); b = [int(d[-1, 2 * k + 1] > VDD / 2) for k in range(8)]
    bad += (b[0] != 0 or b[1] != 0 or b[7] != 0)
    return [bad]
cols = ["stage", "corner", "temp"]
for m in ("mg", "mc"): cols += [f"{m}_vref_V", f"{m}_iout09_uA", f"{m}_iout_at_vref_uA", f"{m}_err_pct", f"{m}_rout_kohm", f"{m}_v99_V"]
for m in ("pg", "pc"): cols += [f"{m}_itail_uA", f"{m}_offset_mV", f"{m}_gm_uS"]
cols += ["n_vout_a_V", "n_vout_b_V", "n_ripple_a_mV", "n_ripple_b_mV", "n_isub_pk_uA", "n_isub_pp_uA", "n_idd_avg_uA",
         "h_ion_mA", "idle_idd_uA", "idle_pin_leak_max_nA", "h_ioff_nA", "ctl_status_fail"]
rows = [",".join(cols)]; missing = []
for c, t in conds():
    tag = f"{c}_{t}"; need = [S + f"{n}_{tag}.txt" for n in ("mg", "mc", "pg", "pc", "n", "ht", "idle")] + [S + f"st_{n}_{tag}.txt" for n in ("mg", "mc", "pg", "pc", "n", "ht", "idle")]
    if not all(os.path.exists(p) and os.path.getsize(p) > 0 for p in need): missing.append(tag); continue
    v = mirror(need[0]) + mirror(need[1]) + pair(need[2]) + pair(need[3]) + noise(need[4]) + heater(need[5]) + idle(need[6]) + status(tag)
    rows.append(",".join([stage, c, str(t)] + [f"{x:.6g}" for x in v]))
if missing:
    print("NO DATA for:", " ".join(missing), "- see %s/%s/tb_*_<tag>.log" % (RES, stage)); sys.exit(1)
open(f"{RES}/{stage}/dc.csv", "w").write("\n".join(rows) + "\n"); print(stage, len(rows) - 1, "rows")
