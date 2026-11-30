import sys, re
src, dst, cell = sys.argv[1:4]
L = open(src).read().split("\n"); out = []; i = 0; done = False
while i < len(L):
    if not done and re.match(r"\s*\.subckt\s+" + re.escape(cell) + r"(\s|$)", L[i], re.I):
        j = i
        while j + 1 < len(L) and L[j + 1].startswith("+"): j += 1
        toks = " ".join(x.lstrip("+") for x in L[i:j + 1]).upper().split()
        if "VDPWR" not in toks:
            L[j] += " VDPWR"; print("patched copy: VDPWR added to the .subckt port list (original untouched)")
        out += L[i:j + 1]; i = j + 1; done = True; continue
    out.append(L[i]); i += 1
if not done: sys.exit(f"no .subckt {cell} in {src}")
open(dst, "w").write("\n".join(out))
