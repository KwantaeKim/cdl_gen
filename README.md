<p align="center">
  <img src="./logo--cdl_gen.png" width="100" alt="cdl_gen logo">
</p>

# cdl_gen

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![Cadence Virtuoso](https://img.shields.io/badge/Cadence-Virtuoso-lightgrey.svg)

<p align="center">
  <img src="docs/cdl_gen_overview.png" width="100%" alt="cdl_gen overview: a Python script and a PDK map give a CDL netlist, which is imported into Cadence Virtuoso and drawn from a JSON placement">
</p>

`cdl_gen` takes a circuit from a Python script to a CDL netlist to a Cadence Virtuoso schematic.

Describe a circuit in Python. `cdl_gen` writes the CDL (Circuit Description Language) netlist, imports it into a Cadence Virtuoso library with `spiceIn`, redraws the schematic from a JSON placement, and generates the symbol.

- 📐 **Tidy schematics**: the schematic is redrawn from a JSON placement, and your hand edits can be read back into it
- 🔁 **PDK-agnostic**: `techmap.json` holds every PDK-specific name

<p align="center">
  <a href="https://www.youtube.com/playlist?list=PLGGVNEXMLFps" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/Demo%20Videos%20on%20YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white"
    alt="Demo Videos Available on YouTube">
  </a>
</p>

The 5-transistor OTA template shows the idea. A few lines of Python describe the devices:

```python
# nmos is the PDK cell and pdk() translates the sizes, both taken from techmap.json
nin = dict(l="1u", w_f="2u", n_f=2)               # input pair: length, finger width, fingers

ckt = cdl_gen.subckt(name="ota_5t", pins=["VDD", "VSS", "VINP", "VINN", "VBIAS", "VOUT"])
ckt.add_device(cdl_gen.device(name="M1", model=nmos,
                              terminals=["DIODE", "VINP", "TAIL", "TAIL"], **pdk(nin)))
ckt.add_device(cdl_gen.device(name="M2", model=nmos,
                              terminals=["VOUT", "VINN", "TAIL", "TAIL"], **pdk(nin)))
# ... M3 and M4 (PMOS mirror load), M5 (NMOS tail source)
```

`cdl_gen` turns them into the netlist on the left and imports it into Virtuoso as the circuit on the right:

<table>
<tr>
<td>

```
.SUBCKT ota_5t VDD VSS VINP VINN VBIAS VOUT
M1 DIODE VINP TAIL TAIL nmos1v l=1u fw=2u fingers=2 w=4u
M2 VOUT VINN TAIL TAIL nmos1v l=1u fw=2u fingers=2 w=4u
M3 DIODE DIODE VDD VDD pmos1v l=1u fw=4u fingers=2 w=8u
M4 VOUT DIODE VDD VDD pmos1v l=1u fw=4u fingers=2 w=8u
M5 TAIL VBIAS VSS VSS nmos1v l=1u fw=4u fingers=4 w=16u
.ENDS
```

</td>
<td align="center"><img src="docs/ota_5t.png" width="330" alt="Five-transistor OTA: NMOS input pair M1 and M2, PMOS mirror load M3 and M4, NMOS tail source M5"></td>
</tr>
<tr>
<td align="center"><sub><code>ota_5t.cdl</code> as written with the shipped <code>techmap.json</code> (gpdk045)</sub></td>
<td align="center"><sub>The same circuit, drawn with <a href="https://github.com/KwantaeKim/cirfig_gen">cirfig_gen</a>. <code>VSS</code> is drawn as ground</sub></td>
</tr>
</table>

## Contributors

<table>
<tr>
<td align="center" valign="top" width="50%">
<a href="https://github.com/KwantaeKim"><img src="docs/kwantae_kim.png" width="110" alt="Kwantae Kim"></a><br>
<b>Kwantae Kim</b><br>
<a href="https://github.com/KwantaeKim">KwantaeKim</a><br>
Author and maintainer
</td>
<td align="center" valign="top" width="50%">
<a href="https://github.com/otsojlappalainen"><img src="docs/otso_lappalainen.png" width="110" alt="Otso Lappalainen"></a><br>
<b>Otso Lappalainen</b><br>
<a href="https://github.com/otsojlappalainen">otsojlappalainen</a><br>
Net labels, <code>symgen</code> symbols, <code>techmap.json</code> callbacks
</td>
</tr>
</table>

Both are with the [Tiny Systems and Circuits (TSirc) Group](https://kwantaekim.github.io) at Aalto University.

## Contents

- [How It Works](#how-it-works)
- [Prerequisites](#prerequisites)
- [Install](#install)
- [Step 1: Set Up the Process](#step-1-set-up-the-process-techmapjson)
- [Step 2: Generate a Circuit](#step-2-generate-a-circuit)
- [Writing a Script](#writing-a-script)
- [Tidy Schematic Placement](#tidy-schematic-placement)
- [Custom Symbols](#custom-symbols)
- [Command-Line Options](#command-line-options)
- [CIW Helpers](#ciw-helpers)
- [Core API](#core-api)
- [Device Mapping](#device-mapping)
- [Templates](#templates)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## How It Works

A generator script runs these steps in order:

| Step | What happens | Call |
|---|---|---|
| 1 | The script builds the circuit from `subckt` and `device` objects | `cdl_gen.subckt`, `cdl_gen.device` |
| 2 | Every subcircuit is written to a `.cdl` file in the library folder | `cdl_gen.write_cdl` |
| 3 | `spiceIn` imports the netlist as one cell with a schematic view per `.SUBCKT` | `cdl_gen.spicein` |
| 4 | With `--topsym`, a symbol view is generated from the pins of the top cell | `cdl_gen.topsymgen` |
| 5 | With a placement, the imported schematic is replaced by one drawn from `<cell>.json` | `cdl_gen.placesch` |

Step 5 redraws the whole schematic. Its instances, sizes, wires and pins come from the placement and the script, not from the netlist, so keep the placement in step with the netlist. `cdlgenDumpNets` prints the nets of the result (see [CIW Helpers](#ciw-helpers)).

Files that `cdl_gen` writes:

| File | Where | Written by |
|---|---|---|
| `<cell>.cdl` | Your library folder | `write_cdl` |
| `c2s_*.log` | `cdl_gen/logs/` | `spiceIn`. The log is moved there after each import |
| `_cdlgen_place.il`, `_cdlgen_sym.il` | Your `virtuoso` directory | `placesch` and `drawsym`. These are the SKILL scripts handed to Virtuoso |
| `templates/<cell>_sym.json` | `cdl_gen/templates/` | `symgen` (see [Custom Symbols](#custom-symbols)) |

## Prerequisites

- **Python 3.9+**
- **Cadence Virtuoso**, with `virtuoso` and `spiceIn` on your `PATH`
- A `cds.lib` in your `virtuoso` directory that defines `analogLib`, `basic` and your PDK library

Verify your environment before running:

```bash
which python3    # should return a Python 3.9+ path
which spiceIn    # should return the Cadence spiceIn path
which virtuoso   # must come from the same Cadence installation as spiceIn
```

If `spiceIn` reports `sysname returned an error status: unknown`, the shell's Cadence environment is not set up for this platform. Source the correct one before running.

## Install

Clone `cdl_gen` into your `virtuoso` directory. That is the directory where you start `virtuoso` and keep `cds.lib`:

```bash
cd /path/to/virtuoso
git clone https://github.com/KwantaeKim/cdl_gen.git
```

```
virtuoso/
├── cds.lib
├── cdl_gen/              # this repo
└── lib/                  # your library (created in Step 2)
    ├── my_ota.py         # your generator script
    └── my_ota.json       # its placement
```

Three things follow from this layout:

- Keep the folder name `cdl_gen`. Scripts import it by that name from the parent folder, and the CIW helpers read `./cdl_gen/techmap.json`.
- A script generates into the library folder it sits in. `lib/my_ota.py` writes `lib/my_ota.cdl` and imports into the library `lib`.
- Run every command in this README from the `virtuoso` directory.

## Step 1: Set Up the Process (`techmap.json`)

`techmap.json` holds every PDK-specific name. Nothing else in the repo does.

| Key | Meaning | Shipped value (gpdk045) |
|---|---|---|
| `lib` | PDK library holding the primitives. New libraries are bound to its technology | `"gpdk045"` |
| `cells` | General device name to PDK cell | `{"nmos": "nmos1v", "pmos": "pmos1v", ...}` |
| `params` | General size name to PDK CDF parameter name | `{"l": "l", "w_f": "fw", "n_f": "fingers", "w_tot": "w"}` |
| `defaults` | Default sizes of the `cdlgenPrim` wrapper cells. Only `config.py` reads it | `{"l": "1u", "w_f": "1u", "n_f": 1}` |
| `callbacks` | Optional. Sizes whose PDK callbacks `placesch` runs, e.g. `["l", "w_f", "n_f", "w_tot"]` | `[]` |

The shipped `cells` also map `nmos_lvt`, `pmos_lvt`, `nmos_hvt` and `pmos_hvt`.

You size devices with general names, and `params` translates them:

| Name | Meaning |
|---|---|
| `l` | Length |
| `w_f` | Width of one finger |
| `n_f` | Number of fingers |
| `w_tot` | Total width. Optional, computed as `w_f` × `n_f` |

Add `w_tot` only if your PDK has a total-width parameter. `cdl_gen` writes CDF values directly, so the PDK never computes it for you. With `w_tot` mapped, `pdkparams` adds it by itself: `w_f="2u"` and `n_f=2` give `4u`. It leaves `w_tot` out when `w_f` or `n_f` is a design variable instead of a number. A size name that `params` does not map is dropped with a warning.

If your PDK must recompute other parameters from the sizes, list the sizes whose callbacks must run in `callbacks`.

### Find Your PDK's Names

Dump the CDF of one typical device in the CIW. A typical NMOS is enough. This example uses `gpdk045` and `nmos1v`. Library and cell names differ from process to process (e.g., TSMC 65 nm), so you set them by hand.

```scheme
load("./cdl_gen/cdl_gen.il")
cdlgenDumpCDF("gpdk045" "nmos1v")       ; one line per parameter
cdlgenDumpCDF("gpdk045" "nmos1v" t)     ; every slot of every parameter
```

Each line reads `name  type=  value=  prompt=`. **Match each parameter by its prompt, not by how its name reads.** `w` could be the finger width in one PDK and the total width in another.

## Step 2: Generate a Circuit

1. **Create a library** to generate into. `newlib.py` binds it to the PDK technology named in `techmap.json`, so Step 1 must be done first:

   ```bash
   python3 cdl_gen/newlib.py lib
   ```

   `lib` is the example name used throughout this README. Creating the library by hand in *Library Manager* works too. Attach the PDK as its technology library, or CDF parameters will not display.

2. **Copy a template** into the library folder, both the script and its placement. `ota_5t` is a good starting point:

   ```bash
   cp cdl_gen/templates/ota_5t/ota_5t.py   lib/my_ota.py
   cp cdl_gen/templates/ota_5t/ota_5t.json lib/my_ota.json
   ```

3. **Set the cell name** inside the script: `cell = "my_ota"`. It is the only line to edit. The netlist (`f"{cell}.cdl"`) and the placement lookup (`f"{cell}.json"`) both derive from it.

4. **Run it:**

   ```bash
   python3 lib/my_ota.py
   ```

5. **Refresh** *Library Manager* (**View** → **Refresh**, or `cdlgenRefresh()` in the CIW, see [CIW Helpers](#ciw-helpers)). The generated cell `my_ota` now appears under `lib`.

> **Naming rule:** use one name for the script, the placement and `cell`: `my_ota.py`, `my_ota.json`, `cell = "my_ota"`. The placement is looked up as `<cell>.json` in the library folder. If no file has that name, placement is skipped with a message and the schematic stays as `spiceIn` drew it.

## Writing a Script

Every script has numbered sections:

| Section | What it holds | Edit? |
|---|---|---|
| 1. Initialize | Imports `cdl_gen` from the parent folder and resolves the paths | No |
| 2. Write a Netlist | The cell name, the device sizes, the `subckt` and its devices | Yes |
| 3. Tidy schematic placement | `tidy = True` reads `<cell>.json` | When necessary |
| 4. Generate | Writes the netlist, runs `spiceIn`, then redraws the schematic | No |

The OTA template, shortened:

```python
"""
1. Initialize (do not edit)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cdl_gen
cdl_gen.pathsetup()

"""
2. Write a Netlist (edit this section)
"""
cell = "my_ota"
cdl_filename = f"{cell}.cdl"

tm    = cdl_gen.techmap()                         # process map (techmap.json)
nmos  = tm["cells"]["nmos"]                       # PDK cell for nmos
pdk   = cdl_gen.pdkparams                         # general sizing -> PDK params (adds w_tot)
cdl_gen.reflib_list = [tm["lib"]]                 # import the PDK cells from the PDK lib

nin   = dict(l="1u", w_f="2u", n_f=2)             # input pair sizing
sizes = {"M1": pdk(nin), "M2": pdk(nin)}          # per-instance sizing, M3 to M5 likewise

ckt = cdl_gen.subckt(name=cell, pins=["VDD", "VSS", "VINP", "VINN", "VBIAS", "VOUT"])
ckt.add_device(cdl_gen.device(name="M1", model=nmos,
                              terminals=["DIODE", "VINP", "TAIL", "TAIL"], **pdk(nin)))
# ... M2 to M5

"""
3. Tidy schematic placement (edit when necessary)
"""
tidy = True                                       # reads my_ota.json, False skips placement
placement = os.path.join(cdl_gen.lib_dir, f"{cell}.json") if tidy else None

"""
4. Generate (do not edit)
"""
cdl_filename = cdl_gen.write_cdl(cdl_filename)
cdl_gen.scratchstart(cdl_gen.lib_dir)
cdl_gen.spicein(cdl_filename, cdl_gen.work_dir, cdl_gen.lib_dir)
cdl_gen.topsymgen(cdl_gen.subckt.all_subckts[-1].name)
cdl_gen.del_pycache(cdl_gen.script_dir)
cdl_gen.placesch(cell, placement, params=sizes)
```

- MOSFET terminals are `[D, G, S, B]`.
- The first letter of a device `name` sets its SPICE type: `M` for a MOSFET, `C` for a capacitor, `X` for an instance of another subcircuit.
- Sizing lives in the script, never in the `.json`. It reaches the netlist through `**pdk(...)` and the redrawn schematic through `placesch(..., params=sizes)`.
- The last `subckt` a script defines is its top cell. `--topsym` generates the symbol of that one.
- A script without a placement, such as `templates/cap.py`, has three sections. *Generate* is its Section 3, and it makes no `placesch` call.

## Tidy Schematic Placement

`spiceIn` imports connectivity but not placement, so schematics come out tangled. `<cell>.json` describes a clean one, and `placesch` draws it in place of the imported schematic. An excerpt of `templates/ota_5t/ota_5t.json`:

```json
{
  "place": {
    "instances": [
      {"name": "M1", "device": "nmos", "x": 1.0, "y": 2.0, "orient": "R0"},
      {"name": "M3", "device": "pmos", "x": 1.5, "y": 4.0, "orient": "MY"}
    ]
  },
  "wire": {
    "diodes": ["M3"],
    "ports":  [{"net": "VINP", "term": "M1.G", "dir": "left"}],
    "wires":  [["M1.D", "M3.D"], ["M1.S", [1.25, 1.25]]]
  }
}
```

`place` says where things sit and `wire` says how they connect. Positions are in schematic units and are snapped to a 0.03125 grid.

### `place`

| Key | Holds |
|---|---|
| `instances` | One entry per device: `name`, `x`, `y`, `orient` (default `R0`) and its master |
| `master` | The master of every instance that names none: `{"lib": ..., "cell": ..., "view": ...}` |
| `row_y` | The `y` of every instance that gives none (default `0.0`) |
| `pins` | Pins placed by coordinate: `name`, `x`, `y`, and optionally `dir` and `orient` |

An instance names its master as `{"device": "nmos"}` (resolved via `techmap.json`) or `{"lib": ..., "cell": ...}`.

### `wire`

| Key | Draws | Example entry |
|---|---|---|
| `ports` | A short stub off a terminal with a pin at its end | `{"net": "VINP", "term": "M1.G", "dir": "left"}` |
| `labels` | The same stub with a net label instead of a pin | `{"net": "VSS", "term": "C1.MINUS", "dir": "down"}` |
| `diodes` | A gate-to-drain short on a diode-connected device | `"M3"` |
| `wires` | One wire through the listed points. A point is `"Inst.TERM"` or `[x, y]` | `["M1.S", [1.25, 1.25]]` |
| `rails` | One shared wire and pin for a row of devices (see below) | `{"net": "VOUT", "edge": "top", "clearance": 1.0, "pin_x": 6.0}` |

`dir` is `left` (default), `right`, `up` or `down`. A stub is 0.5 long unless the entry sets `len`.

**A net is named by the pin or label on it.** Give every net that needs a name a `ports`, `rails` or `labels` entry. The rest become `net1`, `net2`, ... In the OTA template the internal nets `DIODE` and `TAIL` of the netlist are such unnamed nets in the redrawn schematic.

**A `labels` entry replaces a long wire.** `{"net": "VSS", "term": "C1.MINUS", "dir": "down"}` draws a short labelled stub, connected by name to the rest of `VSS`.

Set `tidy = False` in the script to skip placement.

### Rails

A rail wires a row of devices to a shared net. In `templates/cap_dac/cap_dac_3b.json`, every capacitor names the net on its top and bottom terminal, and each rail collects the instances that name its net:

```json
{
  "place": {
    "master": {"lib": "analogLib", "cell": "cap", "view": "symbol"},
    "row_y": 0.0,
    "instances": [
      {"name": "C0", "x": 0.0, "top": "VOUT", "bot": "B0"},
      {"name": "C1", "x": 1.0, "top": "VOUT", "bot": "B1"},
      {"name": "C2", "x": 1.5, "top": "VOUT", "bot": "B1"}
    ]
  },
  "wire": {
    "rails": [
      {"net": "VOUT", "edge": "top",    "clearance": 1.0, "pin_x": 6.0},
      {"net": "B0",   "edge": "bottom", "clearance": 1.0, "pin_x": 0.5},
      {"net": "B1",   "edge": "bottom", "clearance": 1.0, "pin_x": 2.0}
    ]
  }
}
```

<p align="center">
  <img src="docs/cap_dac_3b.png" width="620" alt="3-bit capacitor DAC: seven unit capacitors with their top plates on VOUT and their bottom plates on B0, B1 and B2">
  <br>
  <sub>The circuit of <code>cap_dac_3b</code>: 1, 2 and 4 unit capacitors on <code>B0</code>, <code>B1</code> and <code>B2</code>, all sharing <code>VOUT</code></sub>
</p>

A `top` rail runs `clearance` above the top terminals and a `bottom` rail runs `clearance` below the bottom ones. Each rail ends in a pin at `pin_x`. Two rails on the same edge whose spans overlap need different `clearance` values, or they are shorted. `placesch` prints a warning when that happens.

### Keep Your Hand Edits

Edit the schematic in Virtuoso, save it, then:

```bash
python3 cdl_gen/extract.py <lib> <cell>
```

This writes a `wire_ext` block into `<cell>.json`, leaving `place` and `wire` untouched. `wire_ext` holds every wire and pin of the schematic as you drew it. When it is present, it is used in place of `wires`, `rails`, `diodes` and `ports`. `labels` are still drawn. Delete the block to go back.

Instance positions are not extracted. If you move a device by hand, set its new `x` and `y` in `place` yourself.

## Custom Symbols

`--topsym` generates Virtuoso's default box symbol for the top cell. `symgen` draws an amplifier or an oscillator shape instead:

```python
from cdl_gen import symgen

symgen.sym("A", cell, left=["VINP", "VINN"], right=["VOUT"],
           top=["VDD"], bottom=["VSS", "VBIAS"])
```

| Shape | Draws |
|---|---|
| `"A"` | Amplifier: a triangle |
| `"O"` | Oscillator: a circle with a sine wave inside |

Add the call at the end of Section 4, after `spicein` has created the cell. Each list names the pins on one side, spread evenly along it. `symgen` writes the shape to `templates/<cell>_sym.json` and draws it into the cell's symbol view, replacing the symbol that is there. If a side holds more pins than fit, it raises an error that asks for a larger `h` (or `w`).

## Command-Line Options

| Flag | Description |
|---|---|
| `--scratch` | Delete the script's cells before importing |
| `--topsym` | Generate a Virtuoso symbol view for the top-level cell |

```bash
python3 lib/my_ota.py                    # import into existing library
python3 lib/my_ota.py --scratch          # delete the script's cells first, then import
python3 lib/my_ota.py --topsym           # also generate top cell symbol
python3 lib/my_ota.py --scratch --topsym # both
```

## CIW Helpers

`cdl_gen.il` adds SKILL helpers for the Virtuoso CIW. An already-open session only sees external `cdl_gen` changes (`newlib.py`, `spiceIn`) after a refresh. Load the helper in the CIW:

```scheme
load("./cdl_gen/cdl_gen.il")
```

To automate this, add that `load(...)` line at the end of `./.cdsinit` so the helper is available in every session without loading it by hand.

Then, after running a generator script:

```scheme
cdlgenRefresh()
```

| Function | Description |
|---|---|
| `cdlgenRefresh()` | Full *Library Manager* refresh from disk (same as **View** → **Refresh**) |
| `cdlgenDumpSym(lib cell)` | Print a symbol's shapes, labels, and pins |
| `cdlgenDumpCDF(lib cell [full])` | Print a cell's CDF parameters (name/type/value/prompt). `full` prints every slot |
| `cdlgenCheckTech(lib)` | Report the technology library bound to `lib`, compared with `techmap.json` |
| `cdlgenDumpNets(lib cell)` | Print each net, its terminals, and whether it is a pin |
| `cdlgenSetFingers(lib cell)` | Toggle each device's finger count (from `techmap.json`) so PDK total width recomputes. Needs a GUI session |

The remaining helpers (`cdlgenDrawSym`, `cdlgenPlaceSch`, `cdlgenDumpSch`, `cdlgenTermXY`, `cdlgenTermPts`, `cdlgenDiode`, `cdlgenPortStub`, `cdlgenSetParams`, `cdlgenTechParam`) are invoked in batch by `drawsym` / `placesch` / `extractsch`. You don't call them by hand.

## Core API

**Netlist**

| Class / Function | Description |
|---|---|
| `cdl_gen.subckt(name, pins, params=None)` | A `.SUBCKT` block containing devices (`params` adds `name=default` to the header) |
| `subckt.add_device(device)` | Add a device to a subcircuit |
| `cdl_gen.device(name, model, terminals, **params)` | A single SPICE device instance (e.g., MOSFET, cap, res, ind) |
| `cdl_gen.write_cdl(filename)` | Serialize all subcircuits to a `.cdl` file in the library folder and return its path |

**Process**

| Function / Variable | Description |
|---|---|
| `cdl_gen.techmap()` | Load `techmap.json` (the process map) |
| `cdl_gen.pdkparams(sizing)` | Map general sizing (`l`, `w_f`, `n_f`) to PDK param names, deriving `w_tot` when mapped |
| `cdl_gen.reflib_list` | Libraries passed to `spiceIn -reflibList` after `analogLib` and `basic` (set it to the PDK lib to instantiate its cells) |

**Library and import**

| Function | Description |
|---|---|
| `cdl_gen.pathsetup()` | Resolve the library name and working directories from the calling script |
| `cdl_gen.createlib(lib_name, tech=None)` | Create a Virtuoso library, register it in `cds.lib` and bind it to the technology of `tech` (idempotent) |
| `cdl_gen.scratchstart(lib_dir)` | If `--scratch` is set, delete the cells this script generates |
| `cdl_gen.spicein(cdl, work_dir, lib_dir)` | Run Cadence `spiceIn` to import the netlist |
| `cdl_gen.del_pycache(script_dir)` | Remove `__pycache__` left by the generator script |

**Schematic and symbol**

| Function | Description |
|---|---|
| `cdl_gen.placesch(cell, placement, params=None)` | Rebuild a schematic cleanly from a placement (dict, JSON path, or `None`). `params` sets per-instance CDF values |
| `cdl_gen.extractsch(cell)` | Snapshot a hand-edited schematic into the `wire_ext` block of `<cell>.json` |
| `cdl_gen.topsymgen(cell_name)` | If `--topsym` is set, generate a Virtuoso symbol view |
| `cdl_gen.drawsym(cell, spec)` | Draw a custom symbol from `templates/<spec>_sym.json` |
| `symgen.sym(shape, cell, left, right, top, bottom)` | Draw an amplifier (`"A"`) or oscillator (`"O"`) symbol with these pins. Import it with `from cdl_gen import symgen` |

## Device Mapping

`devmap.txt` is passed to `spiceIn -devmapFile`. It maps the SPICE primitives to the `analogLib` cells that represent them:

```
devselect := resistor res
devselect := capacitor cap
devselect := inductor ind
```

## Templates

| File | Description |
|---|---|
| `templates/cap.py` | Simple single capacitor. The smallest script: three sections, no placement |
| `templates/cap_dac/` | 3-bit binary-weighted capacitor DAC with Gaussian mismatch and clean placement (figure under [Rails](#rails)) |
| `templates/ota_5t/` | 5-transistor OTA built from PDK devices (figure at the [top](#cdl_gen), details below) |
| `templates/nmos_sym.json`, `templates/pmos_sym.json` | Transistor symbol shapes for `drawsym` |

The two circuit figures in this README show the circuits that these templates build. They are drawn with [cirfig_gen](https://github.com/KwantaeKim/cirfig_gen) and are not Virtuoso screenshots.

### Capacitor DAC Example (`templates/cap_dac/`)

`cap_dac_3b.py` builds its seven capacitors in a loop. Each one gets its own value from a Gaussian distribution around 1 fF with a 1 % standard deviation, so every run gives a different mismatch. `cap_dac_3b.json` is the reference for a [rail](#rails) placement.

### OTA Example (`templates/ota_5t/`)

`ota_5t.py` + `ota_5t.json` build a 5-transistor OTA straight from the PDK cells named in `techmap.json`. See [Step 2](#step-2-generate-a-circuit) to run it.

It is the reference for a full placement: `ports` for every pin, a `diodes` entry for the mirror, terminal-anchored `wires`, and per-instance sizing passed as `params`. Device sizes live in the script (`w_f`, `n_f`), never in the `.json`.

`ota_5t_beta.py` is the same circuit built from `cdlgenPrim` wrapper cells instead of PDK cells. `config.py` creates the `cdlgenPrim` library and writes the script that generates those wrappers. This path is unverified and kept for reference.

## Troubleshooting

| Message or symptom | Cause | Fix |
|---|---|---|
| `'spiceIn' not found` | The Cadence environment is not sourced in this shell | Source it, then check `which spiceIn` |
| `sysname returned an error status: unknown` | The Cadence environment is not set up for this platform | Source the correct one |
| `'<lib>' has NO technology bound`, or CDF parameters do not display | The library was created without the PDK technology | Delete the library and recreate it with `python3 cdl_gen/newlib.py <lib>` |
| `techmap.json names PDK library '<name>', which does not exist` | `lib` in `techmap.json` is not a library of your `cds.lib` | Fix `lib` in `techmap.json`, then recreate your library |
| `no placement at <path> (skipping ...)` | No `<cell>.json` in the library folder | Follow the naming rule in [Step 2](#step-2-generate-a-circuit) |
| `'<name>' is not in techmap.json params, ignored` | A size name that `params` does not map | Use `l`, `w_f`, `n_f`, or add the name to `params` |
| `<inst> has no parameter '<name>'` | The PDK cell has no CDF parameter of that name | Check `params` against `cdlgenDumpCDF` |
| `<inst> has no terminal <name>` | A placement entry names a terminal the symbol does not have | Check the terminal names with `cdlgenDumpSym` |
| The new cell does not show in an open session | *Library Manager* has not read the disk again | `cdlgenRefresh()` |

## License

MIT. See [LICENSE](LICENSE).
