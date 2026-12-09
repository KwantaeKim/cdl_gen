# -----------------------------------------------------------------------------
# File          : symgen.py
# Group         : TSirc Group, Aalto University
# README        : Build a symbol template (amplifier triangle or oscillator circle)
#                 and draw it with cdl_gen.drawsym.  Usage from a generator script:
#
#                   from cdl_gen import symgen
#                   symgen.ampsym(cell, left=["VREF", "VINP"], right=["Vout"],
#                                 top=["VDD"], bottom=["VSS", "VBP2"])
#
#                 or pick the shape by letter, "A" = amplifier, "O" = oscillator:
#
#                   symgen.sym("O", cell, left=["VTUNE"], right=["OUTP", "OUTN"],
#                              top=["VDD"], bottom=["VSS"])
# -----------------------------------------------------------------------------
import os, json, math, cdl_gen

G     = 0.0625                                    # symbol grid
PIN   = 0.03125                                   # half-size of a pin square
STUB  = 4 * G                                     # pin stub length
LBL   = dict(justify="centerLeft", orient="R0", font="stick", height=0.0625)

def _pin(name, x, y, d="inputOutput"):
    return {"name": name, "dir": d,
            "bBox": [[x - PIN, y - PIN], [x + PIN, y + PIN]]}

def _snap(v):                                     # keep every pin on the grid
    return round(round(v / G) * G, 6)

def _row(names, span):                            # evenly spaced along a span
    n = len(names)
    return [_snap(span * (1 - 2 * (i + 1) / (n + 1))) for i in range(n)]

def _finish(cell, g, h, w, spec, draw, dstlib):
    """Add the name labels and selection box, write templates/<spec>_sym.json and draw it."""
    at = [tuple(p["bBox"][0]) for p in g["pins"]]
    if len(set(at)) != len(at):                   # pins on one point would be shorted
        raise ValueError(f"[CDL Gen]: {cell} symbol: too many pins on one side, increase h (or w)")

    g["labels"].append(dict(text="[@instanceName]", layer=["annotate", "drawing7"],
                            orig=[0, h + STUB + 3 * G], type="NLPLabel", **LBL))
    g["labels"].append(dict(text=cell, layer=["device", "drawing"],
                            orig=[0, -h - STUB - 5 * G], **LBL))
    g["selbox"] = [[-STUB - PIN, -h - STUB - PIN], [w + STUB + PIN, h + STUB + PIN]]

    tdir = os.path.join(os.path.dirname(cdl_gen.__file__), "templates")
    os.makedirs(tdir, exist_ok=True)
    path = os.path.join(tdir, f"{spec}_sym.json")
    with open(path, "w") as f:
        json.dump(g, f, indent=2)
    print(f"[CDL Gen]: Wrote {path}")
    if draw:
        cdl_gen.drawsym(cell, spec=spec, dstlib=dstlib)
    return path

def ampsym(cell, left=(), right=(), top=(), bottom=(), h=0.5, w=0.875,
           spec=None, draw=True, dstlib=None):
    """Write templates/<spec>_sym.json (spec defaults to the cell name) and draw it."""
    spec  = spec or cell
    lines = [[[0, h], [0, -h], [w, 0], [0, h]]]   # the triangle
    pins, labels = [], []

    for nm, y in zip(left, _row(left, h * 0.7)):
        lines.append([[-STUB, y], [0, y]])
        pins.append(_pin(nm, -STUB, y))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[G, y],
                           **{**LBL, "justify": "centerLeft"}))
    for nm, y in zip(right, _row(right, h * 0.4)):
        lines.append([[w, y], [w + STUB, y]])
        pins.append(_pin(nm, w + STUB, y))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[w - G, y],
                           **{**LBL, "justify": "centerRight"}))
    for nm, x in zip(top, _row(top, w * 0.3)):
        x = _snap(w * 0.35 - x)
        lines.append([[x, _snap(h * 0.45)], [x, h + STUB]])
        pins.append(_pin(nm, x, h + STUB))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[x + G, _snap(h * 0.5)], **LBL))
    for nm, x in zip(bottom, _row(bottom, w * 0.3)):
        x = _snap(w * 0.35 - x)
        lines.append([[x, _snap(-h * 0.45)], [x, -h - STUB]])
        pins.append(_pin(nm, x, -h - STUB))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=[x + G, _snap(-h * 0.5)], **LBL))

    g = {"lines": lines, "pins": pins, "labels": labels}
    return _finish(cell, g, h, w, spec, draw, dstlib)

def oscsym(cell, left=(), right=(), top=(), bottom=(), h=0.5,
           spec=None, draw=True, dstlib=None):
    """Like ampsym, but a circle of radius h with a sine wave inside."""
    h, w  = _snap(h), 2 * _snap(h)
    fine  = lambda v: round(round(v * 160) / 160, 6)      # schematic database resolution
    edge  = lambda d: fine(math.sqrt(h * h - d * d))      # circle outline at offset d
    wave  = [[fine(h + 0.6 * h * i / 12), fine(-0.3 * h * math.sin(math.pi * i / 12))]
             for i in range(-12, 13)]
    lines, pins, labels = [wave], [], []

    def add(nm, pin, body, orig, **lbl):          # pin names sit outside, beside the stub
        lines.append([pin, body])
        pins.append(_pin(nm, *pin))
        labels.append(dict(text=nm, layer=["pin", "label"], orig=orig, **{**LBL, **lbl}))

    for nm, y in zip(left, _row(left, h * 0.7)):
        add(nm, [-STUB, y], [h - edge(y), y], [G - STUB, y + PIN], justify="lowerLeft")
    for nm, y in zip(right, _row(right, h * 0.7)):
        add(nm, [w + STUB, y], [h + edge(y), y], [w + STUB - G, y + PIN], justify="lowerRight")
    for nm, d in zip(top, _row(top, h * 0.7)):
        add(nm, [h - d, h + STUB], [h - d, edge(d)], [h - d - PIN, h + G / 2], justify="lowerLeft", orient="R90")
    for nm, d in zip(bottom, _row(bottom, h * 0.7)):
        add(nm, [h - d, -h - STUB], [h - d, -edge(d)], [h - d - PIN, -h - STUB + G / 2], justify="lowerLeft", orient="R90")

    g = {"lines": lines, "ellipses": [[[0, -h], [w, h]]], "pins": pins, "labels": labels}
    return _finish(cell, g, h, w, spec or cell, draw, dstlib)

SHAPES = {"A": ampsym, "O": oscsym}               # new shape: add a function and its letter

def sym(kind, cell, **kw):
    """Draw the symbol shape named by a letter: "A" amplifier, "O" oscillator."""
    if kind not in SHAPES:
        raise ValueError(f"[CDL Gen]: unknown symbol shape {kind!r}, use one of {', '.join(SHAPES)}")
    return SHAPES[kind](cell, **kw)
