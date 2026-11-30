import os, sys, numpy as np
stage = sys.argv[1]; IREF = float(os.environ.get("IREF_UA", "20")); VQ0 = float(os.environ.get("VQ", "0.7"))
nan = float("nan"); RES = os.environ["RES"]; S = f"{RES}/{stage}/sweeps/"
def ld(f):
    d = np.loadtxt(f); return d if d.ndim == 2 else d.reshape(1, -1)
def mirror(f):
    d = ld(f); x = d[:, 0]; vref = d[:, 1]; io = -d[:, 3] * 1e6
    vr = vref[np.argmin(abs(x - 0.9))]; i09 = np.interp(0.9, x, io); ir = np.interp(vr, x, io)
    ok = np.where(abs(io / ir - 1) <= 0.01)[0]
    return [vr, i09, ir, (ir - IREF) / IREF * 100,
            (0.9 - vr) / ((i09 - ir) * 1e-6) / 1e3 if abs(i09 - ir) > 1e-3 else nan,
            x[ok[0]] if len(ok) else nan]
def pair(f):
    d = ld(f); x = d[:, 0]; i1 = -d[:, 1] * 1e6; i2 = -d[:, 3] * 1e6; di = i1 - i2
    gm = np.polyfit(x, di, 1)[0]
    off = np.interp(0, di, x) if (di.min() < 0 < di.max() and gm > 0) else nan
    return [np.interp(off, x, i1 + i2) if off == off else nan, off * 1e3, gm]
def ndc(f):
    d = ld(f); x = d[:, 0]; k = np.argmin(abs(x - VQ0)); a = d[:, 1]; b = d[:, 3]
    return [a[k], b[k], np.gradient(a, x)[k], np.gradient(b, x)[k]]
def ntr(f):
    d = ld(f); t = d[:, 0]; tg = np.arange(20e-9, 60e-9, 10e-12)
    g = lambda c: np.interp(tg, t, d[:, c])
    def rip(y):
        r = y - np.polyval(np.polyfit(tg, y, 1), tg); return (r.max() - r.min()) * 1e3
    isub = g(5) * 1e6; idd = -g(7) * 1e6
    return [rip(g(1)), rip(g(3)), np.max(abs(isub)), isub.max() - isub.min(), np.mean(idd)]
def ht(on, off): return [-ld(on)[-1, 1] * 1e3, abs(ld(off)[-1, 1]) * 1e9]
def idle(f):
    d = ld(f)[0]; return [-d[1] * 1e9, max(abs(d[3 + 2 * k]) for k in range(6)) * 1e9]
cols = ["stage", "corner", "temp"]
for m in ("mg", "mc"): cols += [f"{m}_vref_V", f"{m}_iout09_uA", f"{m}_iout_at_vref_uA", f"{m}_err_pct", f"{m}_rout_kohm", f"{m}_v99_V"]
for m in ("pg", "pc"): cols += [f"{m}_itail_uA", f"{m}_offset_mV", f"{m}_gm_uS"]
cols += ["n_vout_a_V", "n_vout_b_V", "n_gain_a", "n_gain_b", "n_ripple_a_mV", "n_ripple_b_mV", "n_isub_pk_uA", "n_isub_pp_uA", "n_idd_avg_uA",
         "h_ion_mA", "h_ioff_nA", "idle_idd_nA", "idle_pin_leak_max_nA"]
rows = [",".join(cols)]; missing = []
for c in "tt ss ff sf fs".split():
    for t in (-20, 27, 85):
        tag = f"{c}_{t}"; need = [S + f"{n}_{tag}.txt" for n in ("mg", "mc", "pg", "pc", "ndc", "ntr", "htOn", "htOff", "idle")]
        if not all(os.path.exists(p) and os.path.getsize(p) > 0 for p in need): missing.append(tag); continue
        n = ntr(need[5])
        v = mirror(need[0]) + mirror(need[1]) + pair(need[2]) + pair(need[3]) + ndc(need[4]) + n
        v += ht(need[6], need[7]) + idle(need[8])
        rows.append(",".join([stage, c, str(t)] + [f"{x:.6g}" for x in v]))
if missing:
    print("NO DATA for:", " ".join(missing), "- see %s/%s/tb_*_<tag>.log" % (RES, stage)); sys.exit(1)
open(f"{RES}/{stage}/dc.csv", "w").write("\n".join(rows) + "\n"); print(stage, len(rows) - 1, "rows")
