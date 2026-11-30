import os, sys
stage, net = sys.argv[1], os.path.abspath(sys.argv[2])
E = os.environ
cell, lib, pins = E["CELL"], E["LIB"], E["PINS"].split()
VDD = float(E.get("VDD", "1.8")); IREF = float(E.get("IREF_UA", "20")) * 1e-6
IB = float(E.get("IB_UA", "20")) * 1e-6; VQ = E.get("VQ", "0.7"); VCM = E.get("VCM", "1.0")
VDR = E.get("VDRAIN", "1.2"); CPIN = E.get("CPIN", "2p")
RES = E["RES"]; out = f"{RES}/{stage}/sweeps"; os.makedirs(out, exist_ok=True)

def ctl(mode, hen=0.0, agg="0"):
    L = []
    for x in ("MG", "MC", "PG", "PC", "N"):
        on = (x == mode)
        L += [f"VEN_{x} EN_{x} 0 {VDD if on else 0}", f"VCLR_{x} CLR_{x} 0 {0 if on else VDD}"]
    L += [f"VHEN HEN 0 {hen}", f"VAGG AGG_CLK 0 {agg}"]
    return L

def head(title, c, t):
    return [f"* {title}", f".lib {lib} {c}", f".include {net}", f"XDUT {' '.join(pins)} {cell}",
            f"VDD VDPWR 0 {VDD}", "VG0 VGND 0 0", ".option rshunt=1e12", f".temp {t}"]

def write(name, tag, lines):
    open(f"{RES}/{stage}/tb_{name}_{tag}.spice", "w").write("\n".join(lines + [".end"]) + "\n")

for c in "tt ss ff sf fs".split():
    for t in (-20, 27, 85):
        tag = f"{c}_{t}"; w = f"{out}/%s_{tag}.txt"
        for mode in ("MG", "MC"):
            n = mode.lower()
            write(n, tag, head(f"mirror {mode} {tag}", c, t) + ctl(mode) +
                  [f"IREF 0 UA0 DC {IREF:.6g}", "VOUT UA4 0 0.9", ".control", "set filetype=ascii",
                   f"dc VOUT 0 {VDD} 0.01", f"wrdata {w % n} v(UA3) i(VOUT)", "quit", ".endc"])
        for mode in ("PG", "PC"):
            n = mode.lower()
            write(n, tag, head(f"pair {mode} {tag}", c, t) + ctl(mode) +
                  [f"IB 0 UA0 DC {IB:.6g}", "VDF vd 0 0", f"BP UA1 0 V={VCM}+0.5*v(vd)", f"BM UA2 0 V={VCM}-0.5*v(vd)",
                   f"V1 UA3 0 {VDR}", f"V2 UA4 0 {VDR}", ".control", "set filetype=ascii", "dc VDF -10m 10m 0.5m",
                   f"wrdata {w % n} i(V1) i(V2)", "quit", ".endc"])
        write("ndc", tag, head(f"noise dc {tag}", c, t) + ctl("N") +
              [f"VQ UA1 0 DC {VQ}", "VSUB UA0 0 0", ".control", "set filetype=ascii", "dc VQ 0.3 1.0 0.005",
               f"wrdata {w % 'ndc'} v(UA3) v(UA4)", "quit", ".endc"])
        write("ntr", tag, head(f"noise tran {tag}", c, t) + ctl("N", agg=f"PULSE(0 {VDD} 1n 100p 100p 4.9n 10n)") +
              [f"VQ UA1 0 DC {VQ}", "VSUB UA0 0 0", f"CA UA3 0 {CPIN}", f"CB UA4 0 {CPIN}", ".control", "set filetype=ascii",
               "tran 20p 60n", f"wrdata {w % 'ntr'} v(UA3) v(UA4) i(VSUB) i(VDD)", "quit", ".endc"])
        step = VDD / 4
        write("ht", tag, head(f"heater {tag}", c, t) + ctl("IDLE", hen=VDD) +
              ["VH UA5 0 DC 0", ".control", "set filetype=ascii", f"dc VH 0 {VDD} {step}", f"wrdata {w % 'htOn'} i(VH)",
               "alter VHEN dc=0", f"dc VH 0 {VDD} {step}", f"wrdata {w % 'htOff'} i(VH)", "quit", ".endc"])
        write("idle", tag, head(f"idle {tag}", c, t) + ctl("IDLE") + [f"VUA{i} UA{i} 0 DC 0.9" for i in range(6)] +
              [".control", "set filetype=ascii", f"dc VDD {VDD} {VDD + 0.1} 0.1",
               f"wrdata {w % 'idle'} i(VDD) " + " ".join(f"i(VUA{i})" for i in range(6)), "quit", ".endc"])
