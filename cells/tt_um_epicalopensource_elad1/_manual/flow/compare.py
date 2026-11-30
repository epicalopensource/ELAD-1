import csv, math, os
RES = os.environ["RES"]
def load(s): return {(r["corner"], r["temp"]): r for r in csv.DictReader(open(f"{RES}/{s}/dc.csv"))}
P, C, R = load("pre"), load("postC"), load("postRC")
keys = [k for k in next(iter(P.values())) if k not in ("stage", "corner", "temp")]
f = float; ref = ("tt", "27") if ("tt", "27") in P else next(iter(P))
print("%s / %s C" % ref)
print(f"{'metric':24s}{'pre':>12s}{'postC':>12s}{'postRC':>12s}{'RC-pre':>12s}{'RC vs pre %':>13s}")
for k in keys:
    a, b, c = (f(X[ref][k]) for X in (P, C, R))
    print(f"{k:24s}{a:12.4g}{b:12.4g}{c:12.4g}{c-a:12.4g}{(c-a)/abs(a)*100 if a else float('nan'):13.1f}")
com = [x for x in P if x in R]
print(f"\nworst case over {len(com)} conditions (post RC vs pre)")
print(f"{'metric':24s}{'worst abs delta':>16s}{'worst %':>10s}  corner/temp of worst abs")
for k in keys:
    d = {x: f(R[x][k]) - f(P[x][k]) for x in com if not (math.isnan(f(R[x][k])) or math.isnan(f(P[x][k])))}
    if not d: print(f"{k:24s}{'nan':>16s}"); continue
    wx = max(d, key=lambda x: abs(d[x])); pc = [abs(d[x] / f(P[x][k])) * 100 for x in d if f(P[x][k])]
    print(f"{k:24s}{d[wx]:16.4g}{max(pc) if pc else float('nan'):10.1f}  {wx[0]}/{wx[1]}")
