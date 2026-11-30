import os, sys, re
stage, net = sys.argv[1], os.path.abspath(sys.argv[2])
E = os.environ; cell, lib, pins = E["CELL"], E["LIB"], E["PINS"].split()
VDD = float(E["VDD"]); IREF = float(E["IREF_UA"]) * 1e-6; IB = float(E["IB_UA"]) * 1e-6
VQ, VCM, VDR, CPIN = E["VQ"], E["VCM"], E["VDRAIN"], E["CPIN"]
TC, TS, RAMP = float(E["TCLK_NS"]), float(E["TS_NS"]), float(E["RAMP_NS"]); TEND = TS + RAMP + 300
RES = E["RES"]; out = f"{RES}/{stage}/sweeps"; os.makedirs(out, exist_ok=True)
CODE = {k: E.get("CODE_" + k, "") for k in ("MG", "MC", "PG", "PC", "N", "HT", "IDLE")}
bad = [k for k, v in CODE.items() if v == ""]
if bad: sys.exit(f"CODE_{' CODE_'.join(bad)} not set - check codes.env")
def conds():
    s = E.get("CONDS", "tt:27")
    if s == "all": return [(c, t) for c in "tt ss ff sf fs".split() for t in (-20, 27, 85)]
    return [(x.split(":")[0], int(x.split(":")[1])) for x in s.split()]
pn = lambda p: re.sub(r"\[(\d+)\]", r"_\1", p)          # ua[3] -> ua_3, plain node names in the testbench
n = lambda x: f"{x:g}n"
need_sc = False
if stage == "pre":                                       # gate-level control needs the std-cell spice if its include does not define them
    for inc in re.findall(r'^\.include\s+"?([^"\s]+)"?', open(net).read(), re.M | re.I):
        try: s = open(inc).read()
        except OSError: continue
        if "sky130_fd_sc_hd__" in s and ".subckt sky130_fd_sc_hd__" not in s.lower(): need_sc = True
def head(title, c, t, code):
    L = [f"* {title}", f".lib {lib} {c}", f".include {net}"]
    if need_sc: L.append(f".include {E['SCLIB']}")
    L += [f"XDUT {' '.join(pn(p) for p in pins)} {cell}", f"VDD VDPWR 0 {VDD}", "VG0 VGND 0 0", ".option rshunt=1e12", f".temp {t}"]
    c = int(code)
    L += [f"VUI{k} ui_in_{k} 0 DC {VDD if (c >> k) & 1 else 0}" for k in range(8)]
    L += [f"VENA ena 0 DC {VDD}", f"VCLK clk 0 PULSE(0 {VDD} 0 100p 100p {n(TC / 2 - 0.1)} {n(TC)})",
          f"VRST rst_n 0 PWL(0 0 {n(3 * TC)} 0 {n(3 * TC + 0.1)} {VDD})"]
    L += [f"CUO{k} uo_out_{k} 0 10f" for k in range(8)]
    return L
def write(name, tag, lines):
    st = f"wrdata {out}/st_{name}_{tag}.txt " + " ".join(f"v(uo_out_{k})" for k in range(8))
    lines = [x for l in lines for x in ([st, l] if l == "quit" else [l])]
    open(f"{RES}/{stage}/tb_{name}_{tag}.spice", "w").write("\n".join(lines + [".end"]) + "\n")
for c, t in conds():
    tag = f"{c}_{t}"; w = f"{out}/%s_{tag}.txt"
    for nm in ("MG", "MC"):
        write(nm.lower(), tag, head(f"mirror {nm} {tag}", c, t, CODE[nm]) +
              [f"IREF 0 ua_0 PWL(0 0 {n(TS)} 0 {n(TS + 20)} {IREF:.6g})",
               f"VOUT ua_4 0 PWL(0 0.9 {n(TS)} 0.9 {n(TS + 50)} 0 {n(TS + 50 + RAMP)} {VDD})",
               ".control", "set filetype=ascii", f"tran 0.5n {n(TEND)}", f"wrdata {w % nm.lower()} v(ua_4) v(ua_3) i(VOUT)", "quit", ".endc"])
    for nm in ("PG", "PC"):
        write(nm.lower(), tag, head(f"pair {nm} {tag}", c, t, CODE[nm]) +
              [f"IB 0 ua_0 PWL(0 0 {n(TS)} 0 {n(TS + 20)} {IB:.6g})",
               f"VDF vd 0 PWL(0 0 {n(TS)} 0 {n(TS + 50)} -10m {n(TS + 50 + RAMP)} 10m)",
               f"BP ua_1 0 V={VCM}+0.5*v(vd)", f"BM ua_2 0 V={VCM}-0.5*v(vd)",
               f"V1 ua_3 0 {VDR}", f"V2 ua_4 0 {VDR}",
               ".control", "set filetype=ascii", f"tran 0.5n {n(TEND)}", f"wrdata {w % nm.lower()} v(vd) i(V1) i(V2)", "quit", ".endc"])
    write("n", tag, head(f"noise {tag}", c, t, CODE["N"]) +
          [f"VQ ua_1 0 DC {VQ}", "VSUB ua_0 0 0", f"CA ua_3 0 {CPIN}", f"CB ua_4 0 {CPIN}",
           ".control", "set filetype=ascii", f"tran 0.2n {n(TEND)}", f"wrdata {w % 'n'} v(ua_3) v(ua_4) i(VSUB) i(VDD)", "quit", ".endc"])
    write("ht", tag, head(f"heater {tag}", c, t, CODE["HT"]) +
          [f"VH ua_5 0 PWL(0 0 {n(TS)} 0 {n(TS + 20)} {VDD})", ".control", "set filetype=ascii",
           f"tran 0.5n {n(TEND)}", f"wrdata {w % 'ht'} i(VH)", "quit", ".endc"])
    write("idle", tag, head(f"idle {tag}", c, t, CODE["IDLE"]) + [f"VUA{k} ua_{k} 0 DC 0.9" for k in range(6)] +
          [".control", "set filetype=ascii", f"tran 0.5n {n(TEND)}",
           f"wrdata {w % 'idle'} i(VDD) " + " ".join(f"i(VUA{k})" for k in range(6)), "quit", ".endc"])
