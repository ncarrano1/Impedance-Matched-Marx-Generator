"""Extract a netlist from img_4stage.asc (what is actually drawn) into sim/from_schematic.cir."""
PINS = {"res": [(16, 16), (16, 96)], "ind": [(16, 16), (16, 96)], "cap": [(16, 0), (16, 64)],
        "tline": [(-48, -16), (-48, 16), (48, -16), (48, 16)]}
ROT = {"R0": lambda x, y: (x, y), "R90": lambda x, y: (-y, x)}
wires, flags, parts, cards = [], {}, [], []
for l in open("img_4stage.asc").read().splitlines():
    t = l.split()
    if t[0] == "WIRE": wires.append(tuple(map(int, t[1:5])))
    elif t[0] == "FLAG": flags.setdefault((int(t[1]), int(t[2])), []).append(t[3])
    elif t[0] == "SYMBOL":
        X, Y = int(t[2]), int(t[3])
        parts.append({"pins": [(X + a, Y + b) for a, b in (ROT[t[4]](*p) for p in PINS[t[1]])]})
    elif t[0] == "SYMATTR": parts[-1][t[1]] = " ".join(t[2:])
    elif t[0] == "TEXT" and "!" in l: cards.append(l.split("!", 1)[1])
par = {}
def f(a):
    par.setdefault(a, a)
    while par[a] != a: a = par[a]
    return a
pts = {p for w in wires for p in (w[:2], w[2:])} | set(flags) | {p for q in parts for p in q["pins"]}
for x1, y1, x2, y2 in wires:
    for p in pts:
        if min(x1, x2) <= p[0] <= max(x1, x2) and min(y1, y2) <= p[1] <= max(y1, y2):
            par[f(p)] = f((x1, y1))
for p, ns in flags.items():
    for n in ns: par[f(p)] = f(n)
name = {}
for n in {n for v in flags.values() for n in v}:
    assert f(n) not in name, f"nets shorted: {n}, {name[f(n)]}"
    name[f(n)] = n
def net(p):
    r = f(p)
    return name.setdefault(r, f"x{len(name)}")
out = ["* extracted from img_4stage.asc"]
for q in parts:
    out.append(" ".join([q["InstName"], *map(net, q["pins"]), q["Value"], q.get("SpiceLine", "")]).strip())
open("sim/from_schematic.cir", "w").write("\n".join(out + cards + [".end"]) + "\n")
count = {}
for q in parts:
    for p in q["pins"]: count[net(p)] = count.get(net(p), 0) + 1
print(len(parts), "parts; dangling nets:", [n for n, c in count.items() if c < 2])
