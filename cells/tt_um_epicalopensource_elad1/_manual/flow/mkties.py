import os, sys, collections, re
E = os.environ; f = sys.argv[1]
tok = collections.Counter(t for l in open(f) if not l.startswith("*") for t in l.split())
CT, AC = "ELAD1_CONTROL_0.", "ELAD1_ANALOG_CORE_0."
want = []
for k in range(6): want.append((f"ua[{k}]", [f"{AC}UA{k}", f"{AC}ELAD1_ANALOG_SELECTOR_0.UA{k}"]))
for k in range(8): want.append((f"ui_in[{k}]", [f"{CT}ui_in[{k}]"]))
for k in range(8): want.append((f"uo_out[{k}]", [f"{CT}status[{k}]", f"{CT}uo_out[{k}]"]))
for n in ("clk", "rst_n", "ena"): want.append((n, [CT + n]))
want.append(("VDPWR", [CT + "VDPWR", AC + "VDPWR"]))
g = sorted([(c, t) for t, c in tok.items() if re.search(r"\.(VNB|VGND)$", t)], reverse=True)
want.append(("VGND", [t for c, t in g[:3]]))
pairs, miss = [], []
for pin, cands in want:
    hit = [c for c in cands if tok.get(c)]
    if hit: pairs.append(f"{hit[0]}={pin}"); print(f"{pin:12s} <- {hit[0]}  ({tok[hit[0]]} uses)")
    else: miss.append(pin); print(f"{pin:12s} NOT FOUND (tried {cands})")
open(E["FLOW"] + "/ties.env", "w").write('export TIES="' + " ".join(pairs) + '"\n')
print("\nwrote ties.env with", len(pairs), "ties; missing:", miss)
