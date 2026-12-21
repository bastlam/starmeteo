#!/usr/bin/env python3
"""Generate the StarMeteo module carrier using KiCad 9's pcbnew Python API."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import uuid
import xml.etree.ElementTree as ET
import zipfile

import pcbnew as pcb


ROOT = Path(__file__).resolve().parent
NAME = "starmeteo-carrier"
LIB = ROOT / "StarMeteo.pretty"
SYSTEM = Path("/usr/share/kicad/footprints")
ROOT_ID = str(uuid.uuid5(uuid.NAMESPACE_URL, "starmeteo/carrier/rev-a"))


def uid(key):
    return str(uuid.uuid5(uuid.UUID(ROOT_ID), key))


def point(x, y):
    return pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))


def quote(text):
    return json.dumps(str(text), ensure_ascii=True)


# Pin order is the TOP view, antenna end first on both DevKit headers.
LEFT = [
    "3V3", "EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25",
    "IO26", "IO27", "IO14", "IO12", "GND", "IO13", "D2", "D3", "CMD", "5V",
]
RIGHT = [
    "GND", "IO23", "IO22", "TX", "RX", "IO21", "GND", "IO19", "IO18",
    "IO5", "IO17", "IO16", "IO4", "IO0", "IO2", "IO15", "D1", "D0", "CLK",
]
RADIO = [
    "GND", "GND", "3V3", "RESET", "DIO0", "DIO1", "DIO2", "DIO3",
    "GND", "DIO4", "DIO5", "SCK", "MISO", "MOSI", "NSS", "GND",
]


def part(ref, value, footprint, position, schematic, names, nets, types=None):
    return {
        "ref": ref, "value": value, "footprint": footprint,
        "position": position, "schematic": schematic, "names": names,
        "nets": {str(n): net for n, net in nets.items()},
        "types": types or {}, "id": uid(ref),
    }


SOCKET = "Connector_PinSocket_2.54mm:PinSocket_1x19_P2.54mm_Vertical"
RESISTOR = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
CERAMIC = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm"
PARTS = [
    part("J1", "DevKitC_LEFT_19P", SOCKET, (60, 50), (45.72, 50.8), LEFT,
         {1: "+3V3_ESP", 8: "DIO1", 10: "DIO0", 12: "RESET",
          14: "GND", 19: "+5V_USB"},
         {1: "power_out", 14: "power_out", 19: "power_out"}),
    part("J2", "DevKitC_RIGHT_19P", SOCKET, (85.4, 50), (111.76, 50.8), RIGHT,
         {1: "GND", 2: "MOSI", 7: "GND", 8: "MISO", 9: "SCK",
          10: "NSS", 13: "BUTTON", 15: "LED_TX"}),
    part("U1", "Ai-Thinker_Ra-02", "StarMeteo:Ai-Thinker-Ra-02",
         (115, 61), (180.34, 50.8), RADIO,
         {1: "GND", 2: "GND", 3: "+3V3_RF", 4: "RESET", 5: "DIO0",
          6: "DIO1", 9: "GND", 12: "SCK", 13: "MISO", 14: "MOSI",
          15: "NSS", 16: "GND"},
         {1: "power_in", 2: "power_in", 3: "power_in",
          9: "power_in", 16: "power_in"}),
    part("U2", "MCP1700-3302E_TO", "Package_TO_SOT_THT:TO-92_Inline",
         (113, 81), (248.92, 50.8), ["GND", "VIN", "VOUT"],
         {1: "GND", 2: "+5V_USB", 3: "+3V3_RF"},
         {1: "power_in", 2: "power_in", 3: "power_out"}),
    part("C1", "1u_X7R_10V", CERAMIC, (106, 87), (312.42, 50.8),
         ["1", "2"], {1: "+5V_USB", 2: "GND"}),
    part("C2", "1u_X7R_10V", CERAMIC, (121, 81), (312.42, 76.2),
         ["1", "2"], {1: "+3V3_RF", 2: "GND"}),
    part("C3", "100n_X7R_10V", CERAMIC, (101, 58), (312.42, 101.6),
         ["1", "2"], {1: "+3V3_RF", 2: "GND"}),
    part("C4", "47u_10V", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
         (101, 65), (312.42, 127),
         ["+", "-"], {1: "+3V3_RF", 2: "GND"}),
    part("R1", "1k", RESISTOR, (112, 97), (248.92, 109.22),
         ["1", "2"], {1: "LED_TX", 2: "LED_A"}),
    part("R2", "10k", RESISTOR, (126, 56), (248.92, 134.62),
         ["1", "2"], {1: "+3V3_RF", 2: "NSS"}),
    part("R3", "10k", RESISTOR, (98, 73), (248.92, 160.02),
         ["1", "2"], {1: "+3V3_RF", 2: "RESET"}),
    part("R4", "10k", RESISTOR, (118, 92), (248.92, 185.42),
         ["1", "2"], {1: "+3V3_ESP", 2: "BUTTON"}),
    part("D1", "LED_3mm", "LED_THT:LED_D3.0mm", (126, 98),
         (180.34, 109.22), ["K", "A"], {1: "GND", 2: "LED_A"}),
    part("SW1", "TX_NOW", "Button_Switch_THT:SW_PUSH_6mm",
         (98, 100), (180.34, 134.62), ["1", "2"],
         {1: "BUTTON", 2: "GND"}),
]
for index, xy in enumerate([(54, 50), (132, 50), (54, 107), (132, 107)], 1):
    PARTS.append(part(
        f"H{index}", "M3_NPTH", "MountingHole:MountingHole_3.2mm_M3",
        xy, (312.42, 170.18 + (index - 1) * 12.7), [], {},
    ))


def symbol_body(p, name):
    pins = []
    for n, pin_name in enumerate(p["names"], 1):
        y = -(n - 1) * 2.54
        kind = p["types"].get(n, "passive")
        pins.append(
            f'(pin {kind} line (at -5.08 {y:g} 0) (length 5.08)'
            f' (name {quote(pin_name)} (effects (font (size 1 1))))'
            f' (number "{n}" (effects (font (size 1 1)))))'
        )
    height = max(1, len(p["names"])) * 2.54
    return (
        f'(symbol {quote(name)} (pin_names (offset 1.016))'
        f' (in_bom {"yes" if p["names"] else "no"}) (on_board yes)'
        f' (property "Reference" "{p["ref"]}" (at 0 5.08 0)'
        ' (effects (font (size 1.27 1.27)) (justify left)))'
        f' (property "Value" {quote(p["value"])} (at 0 2.54 0)'
        ' (effects (font (size 1.27 1.27)) (justify left)))'
        f' (symbol "{p["ref"]}_0_1" (rectangle (start 0 1.27)'
        f' (end 25.4 {-height + 1.27:g}) (stroke (width 0.254) (type default))'
        ' (fill (type background))))'
        f' (symbol "{p["ref"]}_1_1" {" ".join(pins)}))'
    )


def schematic():
    libraries = []
    instances = []
    for p in PARTS:
        lib_id = f'StarMeteo:{p["ref"]}'
        libraries.append(symbol_body(p, lib_id))
        x, y = p["schematic"]
        pins = " ".join(
            f'(pin "{n}" (uuid "{uid(p["ref"] + "/pin/" + str(n))}"))'
            for n in range(1, len(p["names"]) + 1)
        )
        fp_name = p["footprint"].split(":")[1]
        instances.append(
            f'(symbol (lib_id "{lib_id}") (at {x:g} {y:g} 0) (unit 1)'
            f' (in_bom {"yes" if p["names"] else "no"}) (on_board yes) (dnp no)'
            f' (uuid "{p["id"]}")'
            f' (property "Reference" "{p["ref"]}" (at {x:g} {y - 6.35:g} 0)'
            ' (effects (font (size 1.27 1.27)) (justify left)))'
            f' (property "Value" {quote(p["value"])}'
            f' (at {x:g} {y - 3.81:g} 0)'
            ' (effects (font (size 1.27 1.27)) (justify left)))'
            f' (property "Footprint" "StarMeteo:{fp_name}" (at {x:g} {y:g} 0)'
            ' (effects (font (size 1.27 1.27)) (hide yes)))'
            f' {pins} (instances (project "{NAME}"'
            f' (path "/{ROOT_ID}" (reference "{p["ref"]}") (unit 1)))))'
        )
        for n in range(1, len(p["names"]) + 1):
            px, py = round(x - 5.08, 3), round(y + (n - 1) * 2.54, 3)
            net = p["nets"].get(str(n))
            if net:
                lx = round(px - 5.08, 3)
                instances.extend([
                    f'(wire (pts (xy {px:g} {py:g}) (xy {lx:g} {py:g}))'
                    ' (stroke (width 0) (type default))'
                    f' (uuid "{uid(p["ref"] + "/wire/" + str(n))}"))',
                    f'(label "{net}" (at {lx:g} {py:g} 0)'
                    ' (effects (font (size 1.016 1.016)) (justify right bottom))'
                    f' (uuid "{uid(p["ref"] + "/label/" + str(n))}"))',
                ])
            else:
                instances.append(
                    f'(no_connect (at {px:g} {py:g})'
                    f' (uuid "{uid(p["ref"] + "/nc/" + str(n))}"))'
                )
    notes = [
        (45.72, 25.4, "StarMeteo Rev A - ESP32 DevKitC V4 + Ai-Thinker Ra-02"),
        (45.72, 30.48, "USB supplies DevKitC and the dedicated 3.3 V radio LDO."),
        (45.72, 119.38, "J1/J2: socket rows 25.40 mm apart, 19 pins at 2.54 mm."),
        (45.72, 124.46, "Antenna end at pin 1; USB end at pin 19. Check clone pinout."),
        (45.72, 134.62, "U1: Ra-02 ONLY. Ra-01 and NiceRF are NOT pin compatible."),
        (45.72, 139.7, "RF stays on U1 and its IPEX connector; no carrier RF trace."),
        (45.72, 149.86, "D1: GPIO2 -> 1k -> anode; cathode -> GND."),
        (45.72, 154.94, "SW1: GPIO4 -> GND; external 10k pull-up to ESP 3V3."),
        (45.72, 170.18, "PROTOTYPE: electrical/RF operation not hardware validated."),
        (45.72, 175.26, "466 MHz transmission requires applicable authorization."),
    ]
    for i, (x, y, text) in enumerate(notes):
        instances.append(
            f'(text {quote(text)} (at {x:g} {y:g} 0)'
            ' (effects (font (size 1.27 1.27)) (justify left))'
            f' (uuid "{uid("note/" + str(i))}"))'
        )
    (ROOT / f"{NAME}.kicad_sch").write_text(
        '(kicad_sch (version 20250114) (generator "eeschema")'
        f' (uuid "{ROOT_ID}") (paper "A3")'
        f' (lib_symbols {" ".join(libraries)}) {" ".join(instances)})\n'
    )
    symbols = [symbol_body(p, p["ref"]) for p in PARTS]
    (ROOT / "StarMeteo.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")'
        f' {" ".join(symbols)})\n'
    )
    (ROOT / "sym-lib-table").write_text(
        '(sym_lib_table (version 7) (lib (name "StarMeteo") (type "KiCad")'
        ' (uri "${KIPRJMOD}/StarMeteo.kicad_sym") (options "") (descr "")))\n'
    )
    subprocess.run([
        "kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
        "-o", str(ROOT / f"{NAME}.net"), str(ROOT / f"{NAME}.kicad_sch"),
    ], check=True)


def schematic_nets():
    root = ET.parse(ROOT / f"{NAME}.net").getroot()
    return {
        (node.attrib["ref"], node.attrib["pin"]): net.attrib["name"]
        for net in root.findall("./nets/net") for node in net.findall("node")
    }


def text(board, content, x, y, size=1, layer=pcb.F_SilkS):
    item = pcb.PCB_TEXT(board)
    item.SetText(content)
    item.SetPosition(point(x, y))
    item.SetTextSize(point(size, size))
    item.SetTextThickness(pcb.FromMM(0.15))
    item.SetLayer(layer)
    board.Add(item)


def line(board, start, end, layer, width=0.1):
    item = pcb.PCB_SHAPE(board)
    item.SetShape(pcb.SHAPE_T_SEGMENT)
    item.SetStart(point(*start))
    item.SetEnd(point(*end))
    item.SetLayer(layer)
    item.SetWidth(pcb.FromMM(width))
    board.Add(item)


def copper_keepout(board):
    zone = pcb.ZONE(board)
    zone.SetIsRuleArea(True)
    zone.SetLayerSet(pcb.LSET.AllCuMask())
    zone.SetDoNotAllowCopperPour(True)
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowPads(True)
    poly = zone.Outline()
    poly.NewOutline()
    for x, y in [(62, 45), (83.4, 45), (83.4, 49.4), (62, 49.4)]:
        poly.Append(pcb.FromMM(x), pcb.FromMM(y))
    poly.Outline(0).SetClosed(True)
    board.Add(zone)


def base_board():
    LIB.mkdir(exist_ok=True)
    writer = pcb.PCB_IO_MGR.PluginFind(pcb.PCB_IO_MGR.KICAD_SEXP)
    b = pcb.BOARD()
    b.SetCopperLayerCount(2)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(pcb.FromMM(1.6))
    ds.m_MinClearance = pcb.FromMM(0.2)
    ds.m_TrackMinWidth = pcb.FromMM(0.25)
    ds.m_CopperEdgeClearance = pcb.FromMM(0.5)
    ds.m_HoleClearance = pcb.FromMM(0.25)
    default_class = ds.m_NetSettings.GetDefaultNetclass()
    default_class.SetTrackWidth(pcb.FromMM(0.3))
    default_class.SetClearance(pcb.FromMM(0.2))
    default_class.SetViaDiameter(pcb.FromMM(0.7))
    default_class.SetViaDrill(pcb.FromMM(0.3))
    assignments = schematic_nets()
    nets = {}
    for name in sorted(set(assignments.values())):
        net = pcb.NETINFO_ITEM(b, name)
        b.Add(net)
        nets[name] = net
    for p in PARTS:
        library, name = p["footprint"].split(":")
        if library == "StarMeteo":
            fp = pcb.FootprintLoad(str(SYSTEM / "RF_Module.pretty"),
                                   "Ai-Thinker-Ra-01-LoRa")
        else:
            fp = pcb.FootprintLoad(str(SYSTEM / f"{library}.pretty"), name)
        if fp is None:
            raise RuntimeError(f"Missing footprint: {p['footprint']}")
        fp.Models().clear()
        fp.SetFPID(pcb.LIB_ID("StarMeteo", name))
        fp.SetValue(name)
        if library == "StarMeteo":
            fp.SetLibDescription(
                "Ai-Thinker Ra-02, IPEX antenna; Ra-01 mechanical pad layout, "
                "Ra-02 pin 1 is GND, not ANT"
            )
        writer.FootprintSave(str(LIB), fp)
        fp.SetReference(p["ref"])
        fp.SetValue(p["value"])
        fp.Value().SetVisible(False)
        path = pcb.KIID_PATH()
        path.push_back(pcb.KIID(ROOT_ID))
        path.push_back(pcb.KIID(p["id"]))
        fp.SetPath(path)
        fp.SetPosition(point(*p["position"]))
        fp.Reference().SetTextSize(point(1, 1))
        fp.Reference().SetTextThickness(pcb.FromMM(0.15))
        if p["ref"] == "U2":
            fp.Reference().SetPosition(point(113, 74.5))
        if not p["names"]:
            fp.SetAttributes(fp.GetAttributes() | pcb.FP_EXCLUDE_FROM_BOM
                             | pcb.FP_EXCLUDE_FROM_POS_FILES)
        for pad in fp.Pads():
            net_name = assignments.get((p["ref"], pad.GetNumber()))
            if net_name:
                pad.SetNet(nets[net_name])
        b.Add(fp)
    corners = [(50, 45), (62, 45), (62, 49.4), (83.4, 49.4),
               (83.4, 45), (138, 45), (138, 112), (50, 112)]
    for a, end in zip(corners, corners[1:] + corners[:1]):
        line(b, a, end, pcb.Edge_Cuts)
    copper_keepout(b)
    text(b, "WIFI ANTENNA OUTSIDE PCB", 72.7, 46.5, 0.8, pcb.F_Fab)
    text(b, "ESP32 DevKitC V4 / 38P", 72.7, 102, 0.9)
    text(b, "USB - POWER ONLY HERE", 72.7, 110, 0.8)
    text(b, "Ra-02 / IPEX OUT", 115, 48, 0.9)
    text(b, "TX NOW", 101.25, 108.5, 1)
    text(b, "StarMeteo Rev A", 119, 109, 1)
    text(b, "PROTOTYPE", 119, 106.5, 0.8)
    text(b, "MCP1700-3302E/TO", 116, 77, 0.8)
    text(b, "G IN OUT", 114.27, 85, 0.8)
    text(b, "K  A", 127.27, 101, 0.8)
    b.BuildConnectivity()
    pcb.SaveBoard(str(ROOT / f"{NAME}.kicad_pcb"), b)
    if not pcb.ExportSpecctraDSN(b, str(ROOT / f"{NAME}.dsn")):
        raise RuntimeError("Specctra DSN export failed")
    (ROOT / "fp-lib-table").write_text(
        '(fp_lib_table (version 7) (lib (name "StarMeteo") (type "KiCad")'
        ' (uri "${KIPRJMOD}/StarMeteo.pretty") (options "") (descr "")))\n'
    )


def fill_board():
    filename = ROOT / f"{NAME}.kicad_pcb"
    b = pcb.LoadBoard(str(filename))
    session = ROOT / f"{NAME}.ses"
    if not pcb.ImportSpecctraSES(b, str(session)):
        raise RuntimeError("Specctra routed session import failed")
    ground = b.FindNet("/GND")
    for layer in (pcb.F_Cu, pcb.B_Cu):
        zone = pcb.ZONE(b)
        zone.SetLayer(layer)
        zone.SetNet(ground)
        zone.SetLocalClearance(pcb.FromMM(0.25))
        zone.SetThermalReliefGap(pcb.FromMM(0.25))
        zone.SetThermalReliefSpokeWidth(pcb.FromMM(0.3))
        zone.SetPadConnection(pcb.ZONE_CONNECTION_THERMAL)
        poly = zone.Outline()
        poly.NewOutline()
        for x, y in [(50.5, 45.5), (137.5, 45.5),
                     (137.5, 111.5), (50.5, 111.5)]:
            poly.Append(pcb.FromMM(x), pcb.FromMM(y))
        poly.Outline(0).SetClosed(True)
        b.Add(zone)
    b.BuildConnectivity()
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(filename), b)
    expected = schematic_nets()
    actual = {
        (fp.GetReference(), pad.GetNumber()): pad.GetNetname()
        for fp in b.GetFootprints() for pad in fp.Pads()
        if pad.GetNetname()
    }
    if actual != expected:
        raise RuntimeError("PCB net assignments do not match the design")
    print(f"Verified {len(expected)} pad assignments.")


def support_files():
    rules = {
        "min_clearance": 0.2, "min_track_width": 0.25,
        "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3,
        "min_hole_clearance": 0.25, "min_copper_edge_clearance": 0.5,
    }
    project = {
        "meta": {"filename": f"{NAME}.kicad_pro", "version": 1},
        "board": {"design_settings": {"rules": rules}},
        "net_settings": {
            "classes": [{
                "name": "Default", "clearance": 0.2, "track_width": 0.3,
                "via_diameter": 0.7, "via_drill": 0.3, "pcb_color": "rgba(0, 0, 0, 0)",
                "schematic_color": "rgba(0, 0, 0, 0)", "wire_width": 6,
            }],
            "meta": {"version": 4},
        },
    }
    (ROOT / f"{NAME}.kicad_pro").write_text(json.dumps(project, indent=2) + "\n")
    with (ROOT / "bom.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Reference", "Value", "Footprint", "Quantity"])
        for p in PARTS:
            if not p["names"]:
                continue
            writer.writerow([p["ref"], p["value"],
                             "StarMeteo:" + p["footprint"].split(":")[1], 1])
        writer.writerow(["U0", "ESP32-DevKitC-32E V4 (25.40 mm rows)",
                         "Plug into J1/J2", 1])
    with (ROOT / "connections.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Reference", "Pin", "Pin_name", "Net"])
        for p in PARTS:
            for n, name in enumerate(p["names"], 1):
                writer.writerow([p["ref"], n, name, p["nets"].get(str(n), "NC")])


def export():
    def run(*arguments):
        subprocess.run(["kicad-cli", *arguments], cwd=ROOT, check=True)

    board = f"{NAME}.kicad_pcb"
    sch = f"{NAME}.kicad_sch"
    run("sch", "erc", "--format", "json", "--exit-code-violations",
        "-o", "erc.json", sch)
    run("pcb", "drc", "--schematic-parity", "--format", "json",
        "--exit-code-violations", "-o", "drc.json", board)
    output = ROOT / "gerber"
    output.mkdir(exist_ok=True)
    run("pcb", "export", "gerbers", "--layers",
        "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts",
        "--subtract-soldermask", "-o", str(output) + "/", board)
    run("pcb", "export", "drill", "--excellon-separate-th",
        "-o", str(output) + "/", board)
    run("sch", "export", "pdf", "-o", "schematic.pdf", sch)
    run("pcb", "export", "pdf", "--mode-single", "--layers",
        "F.Fab,F.Silkscreen,Edge.Cuts", "--sketch-pads-on-fab-layers",
        "--black-and-white", "-o", "assembly-1to1.pdf", board)
    run("pcb", "render", "--output", "preview.png", "--width", "1400",
        "--height", "1100", "--side", "top", "--background", "opaque", board)
    manufacturing = sorted(
        p for p in output.iterdir()
        if p.suffix.lower() in {
            ".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo",
            ".gm1", ".gbrjob", ".drl",
        }
    )
    extensions = {p.suffix.lower() for p in manufacturing}
    required = {".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gm1", ".drl"}
    if not required <= extensions or len(list(output.glob("*.drl"))) != 2:
        raise RuntimeError("The manufacturing export is incomplete")
    for path in manufacturing:
        content = path.read_text()
        if path.suffix == ".drl":
            if "M48" not in content or "METRIC" not in content:
                raise RuntimeError(f"Invalid metric Excellon file: {path.name}")
        elif path.suffix != ".gbrjob" and "M02*" not in content:
            raise RuntimeError(f"Incomplete Gerber file: {path.name}")
    archive = ROOT / f"{NAME}-rev-a-gerber.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in manufacturing:
            bundle.write(path, path.name)
    manifest = {
        "board": "StarMeteo carrier Rev A - UNTESTED PROTOTYPE",
        "width_mm": 88, "height_mm": 67, "layers": 2, "thickness_mm": 1.6,
        "copper_oz": 1, "drc_violations": 0, "erc_violations": 0,
        "unconnected_items": 0, "schematic_parity_issues": 0,
        "sha256": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [ROOT / board, ROOT / sch, archive, *manufacturing]
        },
    }
    (ROOT / "fabrication-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    print(f"Exported {archive.name} ({len(manufacturing)} files)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--fill", action="store_true",
                       help="Import the routed .ses and fill the ground planes")
    modes.add_argument("--export", action="store_true",
                       help="Check the final design and export manufacturing files")
    args = parser.parse_args()
    if args.fill:
        fill_board()
    elif args.export:
        export()
    else:
        support_files()
        schematic()
        base_board()
