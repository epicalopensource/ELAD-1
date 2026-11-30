import os, sys, re, numpy as np
E = os.environ; mode = sys.argv[1]; RES = E["RES"]; OUT = RES + "/probe"
VDD = float(E.get("VDD", "1.8")); T = 1000.0; D = 20.0                 # ns per code window, stimulus delay
SIG = "en_mg en_mc en_pg en_pc en_n clr_mg clr_mc clr_pg clr_pc clr_n hen agg_clk".split()
pn = lambda p: re.sub(r"\[(\d+)\]", r"_\1", p)
if mode == "gen":
    net = os.path.abspath(sys.argv[2]); pins = E["PINS"].split(); L = []
    L += ["* control probe", f".lib {E['LIB']} tt", f".include {net}"]
    t = open(E["SCH"]).read()
    inc = re.findall(r'^\.include\s+"?([^"\s]+)"?', t, re.M | re.I)
    if inc:
        s = open(inc[0]).read()
        if "sky130_fd_sc_hd__" in s and ".subckt sky130_fd_sc_hd__" not in s.lower(): L.append(f".include {E['SCLIB']}")
    L += [f"XDUT {' '.join(pn(p) for p in pins)} {E['CELL']}", f"VDD VDPWR 0 {VDD}", "VG0 VGND 0 0", ".option rshunt=1e12", ".temp 27"]
    for k in range(8):
        h = 2 ** k * T
        L.append(f"VUI{k} ui_in_{k} 0 PULSE(0 {VDD} {h + D:g}n 100p 100p {h - 0.1:g}n {2 * h:g}n)")
    tc = float(E.get("TCLK_NS", "100"))
    L += [f"VENA ena 0 DC {VDD}", f"VCLK clk 0 PULSE(0 {VDD} 0 100p 100p {tc / 2 - 0.1:g}n {tc:g}n)",
          f"VRST rst_n 0 PULSE(0 {VDD} {200 + D:g}n 100p 100p {T - 200 - 0.2:g}n {T:g}n)"]
    sigs = " ".join(f"v(xdut.xcore.{s})" for s in SIG)
    L += [".control", "set filetype=ascii", f"tran 2n {256 * T + 50:g}n 0 2n", f"linearize {sigs}", f"wrdata {OUT}/probe.txt {sigs}", "quit", ".endc", ".end"]
    open(OUT + "/tb_probe.spice", "w").write("\n".join(L) + "\n"); sys.exit(0)
d = np.loadtxt(OUT + "/probe.txt"); t = d[:, 0]
rows = {}
for m in range(1, 257):
    k = int(np.argmin(abs(t - m * T * 1e-9)))
    rows[m - 1] = tuple(int(d[k, 2 * i + 1] > VDD / 2) for i in range(len(SIG)))
seen = {}
for c in range(256): seen.setdefault(rows[c], c)
print("distinct control states (lowest ui_in code for each):")
print("code  " + " ".join(s.upper()[:7].rjust(7) for s in SIG))
for pat, c in sorted(seen.items(), key=lambda x: x[1]):
    print(f"{c:4d}  " + " ".join(str(b).rjust(7) for b in pat))
idx = {s: i for i, s in enumerate(SIG)}; sug = {}
for pat, c in sorted(seen.items(), key=lambda x: x[1]):
    ens = [pat[idx[s]] for s in SIG[:5]]; hen = pat[idx["hen"]]
    if sum(ens) == 1 and not hen:
        for nm, s in zip(["MG", "MC", "PG", "PC", "N"], SIG[:5]):
            if pat[idx[s]] and nm not in sug: sug[nm] = c
    if sum(ens) == 0 and hen and "HT" not in sug: sug["HT"] = c
    if sum(ens) == 0 and not hen and "IDLE" not in sug: sug["IDLE"] = c
miss = [k for k in "MG MC PG PC N HT IDLE".split() if k not in sug]
open(E["FLOW"] + "/codes.env", "w").write("".join(f"export CODE_{k}={v}\n" for k, v in sug.items()))
print("\nwritten to codes.env:", sug, "| NOT FOUND:" if miss else "", miss if miss else "")
if len(seen) < 3: print("WARNING: almost no distinct states - control may be stuck, check tb_probe.log")
