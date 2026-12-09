# -----------------------------------------------------------------------------
# File          : symgen.py
# Group         : TSirc Group, Aalto University
# README        : Build an amplifier-triangle symbol template and draw it with
#                 cdl_gen.drawsym.  Usage from a generator script:
#
#                   import symgen
#                   symgen.ampsym(cell, left=["VREF", "VINP"], right=["Vout"],
#                                 top=["VDD"], bottom=["VSS", "VBP2"])
# -----------------------------------------------------------------------------
import os, json, cdl_gen

G     = 0.0625                                    # symbol grid
PIN   = 0.03125                                   # half-size of a pin square
STUB  = 4 * G                                     # pin stub length
LBL   = dict(justify="centerLeft", orient="R0", font="stick", height=0.0625)

def _pin(name, x, y, d="inputOutput"):
    return {"name": name, "dir": d,
            "bBox": [[x - PIN, y - PIN], [x + PIN, y + PIN]]}

def ampsym(cell, left=(), right=(), top=(), bottom=(), h=0.5, w=0.875,
           spec=None, draw=True, dstlib=None):
    """Write templates/<spec>_sym.json (spec defaults to the cell name) and draw it."""
    spec  = spec or cell
    lines = [[[0, h], [0, -h], [w, 0], [0, h]]]   # the triangle
    pins, labels = [], []
    snap = lambda v: round(round(v / G) * G, 6)   # keep every point on the grid

    def row(names, span):                         # evenly spaced along a span
        n = len(names)
        return [snap(span * (1 - 2 * (i + 1) / (n + 1))) for i in range(n)]

    for nm, y in zip(left, row(left, h * 0.7)):
        lines.append([[-STUB, y], [0, y]])
        pins.append(_pin(nm, -STUB, y))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[G, y],
                           **{**LBL, "justify": "centerLeft"}))
    for nm, y in zip(right, row(right, h * 0.4)):
        lines.append([[w, y], [w + STUB, y]])
        pins.append(_pin(nm, w + STUB, y))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[w - G, y],
                           **{**LBL, "justify": "centerRight"}))
    for nm, x in zip(top, row(top, w * 0.3)):
        x = snap(w * 0.35 - x)
        lines.append([[x, snap(h * 0.45)], [x, h + STUB]])
        pins.append(_pin(nm, x, h + STUB))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[x + G, snap(h * 0.5)], **LBL))
    for nm, x in zip(bottom, row(bottom, w * 0.3)):
        x = snap(w * 0.35 - x)
        lines.append([[x, snap(-h * 0.45)], [x, -h - STUB]])
        pins.append(_pin(nm, x, -h - STUB))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[x + G, snap(-h * 0.5)], **LBL))

    labels.append(dict(text="[@instanceName]", layer=["annotate", "drawing7"],
                       orig=[0, h + STUB + 3 * G], type="NLPLabel", **LBL))
    labels.append(dict(text=cell, layer=["device", "drawing"],
                       orig=[0, -h - STUB - 5 * G], **LBL))

    g = {"lines": lines, "pins": pins, "labels": labels,
         "selbox": [[-STUB - PIN, -h - STUB - PIN], [w + STUB + PIN, h + STUB + PIN]]}

    tdir = os.path.join(os.path.dirname(cdl_gen.__file__), "templates")
    os.makedirs(tdir, exist_ok=True)
    path = os.path.join(tdir, f"{spec}_sym.json")
    with open(path, "w") as f:
        json.dump(g, f, indent=2)
    print(f"[CDL Gen]: Wrote {path}")
    if draw:
        cdl_gen.drawsym(cell, spec=spec, dstlib=dstlib)
    return path