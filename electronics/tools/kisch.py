"""Minimal KiCad (v9/v10 file format) schematic writer: symbols from the KiCad libraries or generated here,
every pin connected by a net label at its end point. Footprints for the custom parts are generated too.

Used by ../PCB-0*/pcb0*.py. Set the environment variable KICAD_DIR to the KiCad installation
(the folder with bin/ and share/).
"""
import csv
import math
import os
import re
import subprocess
import uuid as _uuid
from pathlib import Path

GRID = 2.54


NS = _uuid.UUID("6f1b7c1e-2d43-4a8e-9c1e-7e5e1a0b7a11")
_COUNT = [0]


def uid(key=None):
    """deterministic uuid: from a key, or from a running counter (same script -> same file)"""
    if key is None:
        _COUNT[0] += 1
        key = f"#{_COUNT[0]}"
    return str(_uuid.uuid5(NS, key))


def kicad_dir():
    d = os.environ.get("KICAD_DIR")
    if not d:
        raise SystemExit("set KICAD_DIR to the KiCad installation (folder with bin/ and share/)")
    return Path(d)


# ---------------------------------------------------------------- s-expression helpers
def find_block(text, head, start=0):
    """return (i0, i1) of the balanced block that starts with `head` (e.g. '(symbol "R"'), or None"""
    i = text.find(head, start)
    if i < 0:
        return None
    depth, j, instr = 0, i, False
    while j < len(text):
        c = text[j]
        if instr:
            if c == "\\":
                j += 2
                continue
            if c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i, j + 1
        j += 1
    raise ValueError("unbalanced " + head)


PIN_RE = re.compile(r'\(pin\s+(\w+)\s+\w+\s*\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)\s*\(length\s+([-\d.]+)\)'
                    r'(?:.|\n)*?\(name\s+"([^"]*)"(?:.|\n)*?\(number\s+"([^"]*)"')


class LibSymbol:
    """a symbol definition: raw s-expression text named '<lib>:<name>' plus its pins"""

    def __init__(self, lib_id, text, footprint=None):
        self.lib_id, self.text = lib_id, text
        self.pins = {}            # number -> (x, y, angle, name, etype)
        for m in PIN_RE.finditer(text):
            etype, x, y, a, _, name, num = m.groups()
            self.pins[num] = (float(x), float(y), float(a), name, etype)
        self.footprint = footprint
        mfp = re.search(r'\(property\s+"Footprint"\s+"([^"]*)"', text)
        if footprint is None and mfp:
            self.footprint = mfp.group(1)
        self.is_power = "(power" in text[:200]

    def pin_by_name(self, name):
        hits = [n for n, p in self.pins.items() if p[3] == name]
        if len(hits) != 1:
            raise KeyError(f"{self.lib_id}: pin name {name!r} -> {hits}")
        return hits[0]


def load_lib_symbol(lib, name):
    path = kicad_dir() / "share/kicad/symbols" / f"{lib}.kicad_sym"
    text = path.read_text(encoding="utf-8")
    blk = find_block(text, f'(symbol "{name}"')
    if not blk:
        raise KeyError(f"{lib}:{name} not found")
    body = text[blk[0]:blk[1]]
    m = re.search(r'\(extends\s+"([^"]+)"\)', body)
    if m:                                   # derived symbol: take the parent's graphics and pins, own properties
        parent = load_lib_symbol(lib, m.group(1)).text
        parent = parent.replace(f'(symbol "{lib}:{m.group(1)}"', f'(symbol "{name}"', 1)
        parent = re.sub(rf'\(symbol\s+"{re.escape(m.group(1))}_(\d+_\d+)"', rf'(symbol "{name}_\1"', parent)
        props = re.findall(r'\(property\s+"[^"]+"(?:.|\n)*?\n\t\t\)', body)
        # keep parent graphics, replace properties by the child's
        p0 = parent.find("(property")
        p1 = parent.find(f'(symbol "{name}_')
        parent = parent[:p0] + "\n".join(props) + "\n" + parent[p1:]
        body = parent
    body = body.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    return LibSymbol(f"{lib}:{name}", body)


def make_symbol(lib_id, ref, value, left, right, top=(), bottom=(), footprint="", width=None, descr=""):
    """box symbol; left/right/top/bottom: lists of (number, name, etype); None = gap"""
    L = GRID
    n = max(len(left), len(right), 1)
    h = (n + 1) * GRID
    w = width or GRID * max(4, math.ceil(max([len(p[1]) for p in left + right if p] + [4]) * 0.9 / 2.54 * 2) )
    w = math.ceil(w / (2 * GRID)) * 2 * GRID
    if top or bottom:
        w = max(w, (max(len(top), len(bottom)) + 1) * GRID)
    x0, y0 = -w / 2, h / 2
    name = lib_id.split(":")[1]
    pins = []

    def pin(num, nm, et, x, y, a):
        pins.append(f'(pin {et} line (at {x:g} {y:g} {a:g}) (length {L:g}) (name "{nm}" (effects (font (size 1.27 1.27)))) '
                    f'(number "{num}" (effects (font (size 1.27 1.27)))))')
    for i, p in enumerate(left):
        if p:
            pin(p[0], p[1], p[2], x0 - L, y0 - (i + 1) * GRID, 0)
    for i, p in enumerate(right):
        if p:
            pin(p[0], p[1], p[2], -x0 + L, y0 - (i + 1) * GRID, 180)
    for i, p in enumerate(top):
        if p:
            pin(p[0], p[1], p[2], x0 + (i + 1) * GRID, y0 + L, 270)
    for i, p in enumerate(bottom):
        if p:
            pin(p[0], p[1], p[2], x0 + (i + 1) * GRID, -y0 - L, 90)
    prop = lambda k, v, y, hide=False: (f'(property "{k}" "{v}" (at 0 {y:g} 0) (effects (font (size 1.27 1.27))'
                                        + (" (hide yes)" if hide else "") + "))")
    text = (f'(symbol "{lib_id}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f'{prop("Reference", ref, y0 + 1.27 + (L if top else 0))}\n{prop("Value", value, -y0 - 1.27 - (L if bottom else 0))}\n'
            f'{prop("Footprint", footprint, 0, True)}\n{prop("Datasheet", "", 0, True)}\n{prop("Description", descr, 0, True)}\n'
            f'(symbol "{name}_0_1" (rectangle (start {x0:g} {y0:g}) (end {-x0:g} {-y0:g}) (stroke (width 0.254) (type default)) '
            f'(fill (type background))))\n(symbol "{name}_1_1"\n' + "\n".join(pins) + "))")
    return LibSymbol(lib_id, text, footprint)


def write_symbol_lib(path, symbols):
    body = "\n".join(s.text.replace(f'(symbol "{s.lib_id}"', f'(symbol "{s.lib_id.split(":")[1]}"', 1) for s in symbols)
    Path(path).write_text(f'(kicad_symbol_lib (version 20241209) (generator "tern_kisch") (generator_version "1")\n{body}\n)\n',
                          encoding="utf-8")


# ---------------------------------------------------------------- schematic
class Schematic:
    def __init__(self, project, title, rev, paper="A3"):
        self.project, self.title, self.rev, self.paper = project, title, rev, paper
        _COUNT[0] = 0
        self.uuid = uid(f"{project}/sheet")
        self.libs = {}
        self.items = []
        self.parts = []          # (ref, value, footprint, lib_id, dnp, fields)
        self.nets = {}           # net -> [(ref, pin)]
        self.pwr_n = 0
        self.not_in_bom = set()

    def _lib(self, sym):
        self.libs.setdefault(sym.lib_id, sym)

    def place(self, sym, ref, value, at, conn, footprint=None, dnp=False, fields=None, nc=(), in_bom=True):
        """conn: {pin number or name: net}; pins not in conn and not in nc raise an error"""
        self._lib(sym)
        X, Y = at
        fp = footprint if footprint is not None else (sym.footprint or "")
        fields = fields or {}
        pin_uuids = []
        bynum = {}
        for k, net in conn.items():
            num = k if k in sym.pins else sym.pin_by_name(k)
            bynum[num] = net
        ncnum = {k if k in sym.pins else sym.pin_by_name(k) for k in nc}
        missing = set(sym.pins) - set(bynum) - ncnum
        if missing:
            raise ValueError(f"{ref}: unconnected pins {sorted(missing)}")
        for num, (px, py, a, name, et) in sym.pins.items():
            pin_uuids.append(f'(pin "{num}" (uuid "{uid()}"))')
            x, y = X + px, Y - py
            if num in ncnum:
                self.items.append(f'(no_connect (at {x:g} {y:g}) (uuid "{uid()}"))')
                continue
            net = bynum[num]
            self.nets.setdefault(net, []).append((ref, num))
            la = {0: 180, 180: 0, 90: 270, 270: 90}[int(a)]
            just = "right" if la in (180, 270) else "left"
            self.items.append(f'(label "{net}" (at {x:g} {y:g} {la}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) '
                              f'(uuid "{uid()}"))')
        props = [("Reference", ref, 0, 1), ("Value", value, 0, -1), ("Footprint", fp, 0, 0), ("Datasheet", "", 0, 0)]
        props += [(k, v, 0, 0) for k, v in fields.items()]
        ys = [p[1] for p in sym.pins.values()] or [0]
        ptxt = []
        for k, v, dx, side in props:
            yy = Y - (max(ys) + 2.54) if side == 1 else (Y - (min(ys) - 2.54) if side == -1 else Y)
            hide = "" if side else " (hide yes)"
            ptxt.append(f'(property "{k}" "{v}" (at {X:g} {yy:g} 0) (effects (font (size 1.27 1.27)){hide}))')
        self.items.append(
            f'(symbol (lib_id "{sym.lib_id}") (at {X:g} {Y:g} 0) (unit 1) (exclude_from_sim no) (in_bom {"yes" if in_bom and not sym.is_power else "no"}) '
            f'(on_board {"no" if sym.is_power else "yes"}) (dnp {"yes" if dnp else "no"}) (uuid "{self.sym_uuid(ref)}")\n'
            + "\n".join(ptxt) + "\n" + "\n".join(pin_uuids)
            + f'\n(instances (project "{self.project}" (path "/{self.uuid}" (reference "{ref}") (unit 1)))))')
        if not sym.is_power:
            self.parts.append((ref, value, fp, sym.lib_id, dnp, fields))
            if not in_bom:
                self.not_in_bom.add(ref)

    def sym_uuid(self, ref):
        return uid(f"{self.project}/{ref}")

    def pwr_flag(self, net, at):
        self.pwr_n += 1
        self.place(load_lib_symbol("power", "PWR_FLAG"), f"#FLG{self.pwr_n:02d}", "PWR_FLAG", at, {"1": net})

    def text(self, s, at, size=1.27):
        s = s.replace('"', "'")
        self.items.append(f'(text "{s}" (exclude_from_sim no) (at {at[0]:g} {at[1]:g} 0) '
                          f'(effects (font (size {size:g} {size:g})) (justify left bottom)) (uuid "{uid()}"))')

    def write(self, path):
        libs = "\n".join(s.text for s in self.libs.values())
        out = (f'(kicad_sch (version 20250114) (generator "tern_kisch") (generator_version "1") (uuid "{self.uuid}") '
               f'(paper "{self.paper}")\n(title_block (title "{self.title}") (rev "{self.rev}") (company "TAKE FIVE wind sensor Tern"))\n'
               f'(lib_symbols\n{libs}\n)\n' + "\n".join(self.items)
               + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
        Path(path).write_text(out, encoding="utf-8")


def write_project(folder, name, extra_sym_libs=(), extra_fp_libs=()):
    folder = Path(folder)
    import json
    pro = {"meta": {"filename": f"{name}.kicad_pro", "version": 3},
           # JLCPCB 2-layer capabilities, with some margin; net class: 0.15 mm tracks and gaps, 0.6/0.3 mm vias
           "board": {"design_settings": {"rules": {
               "min_clearance": 0.127, "min_track_width": 0.127, "min_copper_edge_clearance": 0.2,
               "min_via_diameter": 0.5, "min_via_annular_width": 0.1, "min_through_hole_diameter": 0.3,
               "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25, "min_silk_clearance": 0.0},
               # footprints are adapted by the layout scripts (fields, silkscreen moved to fab)
               "rule_severities": {"lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore"}}},
           "net_settings": {"meta": {"version": 3}, "classes": [
               {"name": "Default", "clearance": 0.15, "track_width": 0.15, "via_diameter": 0.6, "via_drill": 0.3,
                "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
                "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 2147483647}]}}
    (folder / f"{name}.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    sl = "".join(f'  (lib (name "{n}")(type "KiCad")(uri "{u}")(options "")(descr ""))\n' for n, u in extra_sym_libs)
    fl = "".join(f'  (lib (name "{n}")(type "KiCad")(uri "{u}")(options "")(descr ""))\n' for n, u in extra_fp_libs)
    (folder / "sym-lib-table").write_text(f"(sym_lib_table\n  (version 7)\n{sl})\n", encoding="utf-8")
    (folder / "fp-lib-table").write_text(f"(fp_lib_table\n  (version 7)\n{fl})\n", encoding="utf-8")


# ---------------------------------------------------------------- outputs via kicad-cli
def run_cli(cli, *args):
    env = dict(os.environ)
    env.setdefault("KICAD_DOCUMENTS_HOME", str(Path(__file__).resolve().parent / ".kicad_docs"))
    r = subprocess.run([cli, *args], capture_output=True, text=True, env=env)
    out = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "couldn't be created" not in l)
    return r.returncode, out


def outputs(s, folder, NAME, REV, script):
    kd = kicad_dir()
    cli = str(kd / "bin" / ("kicad-cli.exe" if os.name == "nt" else "kicad-cli"))
    sch = folder / f"{NAME}.kicad_sch"
    write_project(folder, NAME, [("tern", "${KIPRJMOD}/../lib/tern.kicad_sym")], [("tern", "${KIPRJMOD}/../lib/tern.pretty")])
    s.write(sch)
    (folder / "out").mkdir(exist_ok=True)
    rc, out = run_cli(cli, "sch", "erc", "--severity-all", "--format", "report", "-o", str(folder / "out" / "erc.rpt"), str(sch))
    print("ERC:", out.strip().splitlines()[-1] if out.strip() else rc)
    run_cli(cli, "sch", "export", "pdf", "-o", str(folder / f"{NAME}.pdf"), str(sch))
    run_cli(cli, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(folder / "out" / f"{NAME}.net"), str(sch))
    # BOM (comma separated), grouped by value + footprint
    groups = {}
    for ref, val, fp, lib_id, dnp, fields in s.parts:
        if ref in s.not_in_bom:
            continue
        key = (val, fp, dnp, fields.get("MPN", ""), fields.get("LCSC", ""))
        groups.setdefault(key, []).append(ref)
    with open(folder / f"{NAME}_bom.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "References", "Value", "Footprint", "MPN", "LCSC", "Fitted"])
        for (val, fp, dnp, mpn, lcsc), refs in sorted(groups.items(), key=lambda x: x[1][0]):
            w.writerow([len(refs), " ".join(sorted(refs, key=lambda r: (r.rstrip("0123456789"), int(r.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ") or 0)))),
                        val, fp, mpn, lcsc, "no" if dnp else "yes"])
    # net list as Markdown for the README
    with open(folder / "nets.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {NAME} rev {REV} - nets (generated by `{script}`)\n\n| Net | Pins |\n|---|---|\n")
        for net in sorted(s.nets, key=lambda n: (n not in ("VBAT", "GND"), n)):
            f.write(f"| {net} | {', '.join(f'{r}.{p}' for r, p in sorted(s.nets[net]))} |\n")
    return rc


