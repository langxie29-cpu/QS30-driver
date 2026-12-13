"""Cross-check native netlists, interfaces, digit mapping and logical default states."""
from collections import Counter
import csv
from itertools import product
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from design import AUX_LEDS, HC_Q_PINS, PANEL_LEDS, PANEL_LINK, QS30_PINS, boards

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"


def audit_board(board):
    xml = ET.parse(EVIDENCE / f"{board.name}.xml")
    parts = {p.ref: p for p in board.parts}
    xml_parts = {c.attrib["ref"]: c for c in xml.findall("components/comp")}
    assert set(xml_parts) == {p.ref for p in board.parts if p.kind != "P"}
    connectivity = {}
    for net in xml.findall("nets/net"):
        name = net.get("name").removeprefix("/")
        for node in net:
            pair = node.get("ref"), int(node.get("pin"))
            assert pair not in connectivity
            connectivity[pair] = None if name.startswith("unconnected-") else name
    for ref, part in parts.items():
        if part.kind != "P":
            comp = xml_parts[ref]
            assert comp.findtext("fields/field[@name='MPN']") == part.mpn, ref
            assert comp.findtext("footprint") == part.footprint, ref
        for number, expected in enumerate(part.nets, 1):
            actual = connectivity.get((ref, number))
            assert actual == expected or part.kind == "P", (board.name, ref, number, actual, expected)
    erc = json.loads((EVIDENCE / f"{board.name}.erc.json").read_text())
    violations = Counter((v["severity"], v["type"]) for sheet in erc["sheets"] for v in sheet["violations"])
    return {"components": len(xml_parts), "pin_connections": len(connectivity),
            "erc": {"/".join(key): value for key, value in violations.items()}}, connectivity


def audit_bom(boards_to_check):
    with (ROOT / "PCB_BOM.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    actual = {(row["board"], row["ref"]): (row["value"], row["mpn"], row["footprint"],
                                          int(row["system_qty"]), row["dnp"])
              for row in rows}
    expected = {(board.name, part.ref): (part.value, part.mpn, part.footprint,
                                         3 if board.name == "DRV" else 1, str(part.dnp))
                for board in boards_to_check for part in board.parts if part.kind != "P"}
    assert len(actual) == len(rows) and actual == expected


def frame(digits):
    if len(digits) != 3 or any(x is not None and (type(x) is not int or not 0 <= x <= 9) for x in digits):
        raise ValueError("each field must be a digit 0–9 or blank")
    mask = sum(1 << (10 * pos + x) for pos, x in enumerate(digits) if x is not None)
    return tuple((mask >> bit) & 1 for bit in reversed(range(32)))


def shift(bits):
    outputs = [0] * 32
    for bit in bits:
        outputs = [bit] + outputs[:-1]
    return outputs


def audit_display(drv, parts):
    registers = [p for p in parts if p.kind == "U_HC"]
    tubes = [p for p in parts if p.kind == "J_TUBE"]
    transistors = [p for p in parts if p.kind == "Q_MPS"]
    resistors = [p for p in parts if p.kind == "R"]
    assert len(registers) == 4 and len(transistors) == 30 and len(tubes) == 3
    for stage, ic in enumerate(registers):
        assert [drv[ic.ref, pin] for pin in (8, 10, 11, 12, 13, 16)] == [
            "GND", "RESET_N", "SRCLK", "RCLK", "OE_N", "DRV_3V3"]
        if stage:
            assert drv[registers[stage-1].ref, 9] == drv[ic.ref, 14]
    reference_map = []
    for channel, transistor in enumerate(transistors):
        stage, bit = divmod(channel, 8)
        position, digit = divmod(channel, 10)
        sr_pin = HC_Q_PINS[bit]
        sr_net = drv[registers[stage].ref, sr_pin]
        base = drv[transistor.ref, 2]
        k = drv[transistor.ref, 3]
        tube_pin = QS30_PINS[digit]
        assert drv[transistor.ref, 1] == "GND"
        assert drv[tubes[position].ref, tube_pin] == k
        assert any(p.value == "3.3k" and p.nets == (sr_net, base) for p in resistors)
        assert any(p.value == "22k" and p.nets == (base, "GND") for p in resistors)
        reference_map.append((position+1, digit, tubes[position].ref, tube_pin,
                              transistor.ref, registers[stage].ref, sr_pin, 31-channel, sr_net))
    for tube in tubes:
        assert drv[tube.ref, 1] is None and drv[tube.ref, 8] is None
    assert drv[registers[-1].ref, 6] is None and drv[registers[-1].ref, 7] is None

    for digits in product((*range(10), None), repeat=3):
        outputs = shift(frame(digits))
        assert outputs[30:] == [0, 0]
        expected = {10 * pos + x for pos, x in enumerate(digits) if x is not None}
        assert {i for i, enabled in enumerate(outputs) if enabled} == expected
    with (EVIDENCE / "DRV_DIGIT_MAP.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("tube", "digit", "tube_ref", "tube_pin", "collector_ref",
                         "register_ref", "register_pin", "clock_index_0", "bit_net"))
        writer.writerows(reference_map)


def verify_control_model():
    """Boolean model of CLR, latch, READY and local frame gate."""
    cases = 0
    for armed, power, run, overvoltage, tempok, edge, voltage_ok, show, local_power, frame_ok in product((False, True), repeat=10):
        clear_released = power and run and not overvoltage and tempok
        next_armed = clear_released and (edge or armed)
        ready = next_armed and voltage_ok
        show_on = ready and show and local_power and frame_ok
        if not clear_released or (not armed and not edge):
            assert not next_armed and not show_on
        if not local_power or not frame_ok or not ready or not show:
            assert not show_on
        cases += 1
    return cases


def interface_audit(connectivity, ctrl_parts):
    pwr, ctrl, drv = (connectivity[name] for name in ("PWR", "CTRL", "DRV"))
    for pin in range(1, 7):
        assert pwr["J3", pin] == ctrl["J1", pin]
    esp, = (part for part in ctrl_parts if part.kind == "U_ESP")
    for signal, gpio_pad in (("HV_READY", 20), ("KEY_DATA", 32)):
        buffer, = (part for part in ctrl_parts
                   if part.mpn == "SN74LVC1G17DBVR" and ctrl[part.ref, 2] == signal)
        assert ctrl[buffer.ref, 4] == ctrl[esp.ref, gpio_pad] == f"{signal}_LOCAL"
    for ch in range(1, 4):
        assert pwr[f"J{ch+4}", 1] == f"HV{ch}"
        assert [pwr[f"J{ch+4}", pin] for pin in (2, 3, 4)] == [None, None, "GND"]
        assert [drv["J2", pin] for pin in (1, 2, 3, 4)] == ["HV", None, None, "GND"]
        for pin in range(1, 9):
            signal = drv["J1", pin]
            expected = f"TX_{signal}{ch}" if signal in ("DATA", "CLK", "LATCH", "SHOW") else signal
            assert ctrl[f"J{ch+5}", pin] == expected


def audit_panel(ctrl, panel, parts):
    for pin, net in enumerate(PANEL_LINK, 1):
        assert panel["J1", pin] == net
        assert ctrl["J5", pin] == (net if net in {"+5V", "GND", "KEY_DATA"} else f"TX_{net}")
    led_nets = [f"L{row}_{name}" for row in range(1, 4) for name in PANEL_LEDS] + list(AUX_LEDS)
    sinks = [p for p in parts if p.kind == "U_TLC"]
    for i, sink in enumerate(sinks):
        assert panel[sink.ref, 2] == ("SIN" if i == 0 else f"LED_SER{i}")
        assert panel[sink.ref, 22] == (f"LED_SER{i+1}" if i < 4 else None)
        assert panel[sink.ref, 21] == "BLANK"
    outputs = [panel[sink.ref, pin] for sink in sinks for pin in range(5, 21)]
    assert outputs == led_nets + [None]*8
    leds = [p for p in parts if p.kind == "D_LED"]
    assert len(leds) == 72 and {p.nets for p in leds} == {(led, "LED_5V") for led in led_nets}
    keys = [p for p in parts if p.kind == "U_HCS165"]
    assert keys[0].nets[8] == keys[1].nets[9] == "KEY_SER"
    assert keys[1].nets[8] == "Q_KEYS"
    key_pins = (11, 12, 13, 14, 3, 4, 5, 6)
    assert [p.nets[pin-1] for p in keys for pin in key_pins] == [
        *(f"KEY{i}" for i in range(9)), *(["PANEL_3V3"]*7)]
    with (EVIDENCE / "PANEL_LED_MAP.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("bit_0_nearest", "clock_index_0", "net"))
        writer.writerows((i, 79-i, net) for i, net in enumerate(led_nets))


def main():
    results = {}
    nets = {}
    bs = boards()
    for board in bs:
        results[board.name], nets[board.name] = audit_board(board)
    audit_bom(bs)
    interface_audit(nets, bs[1].parts)
    audit_display(nets["DRV"], bs[2].parts)
    audit_panel(nets["CTRL"], nets["PANEL"], bs[3].parts)
    output = {"kicad": results, "bom_native_netlist_comparison": "PASS",
              "interface_pin_comparison": "PASS", "candidate_board_types": 4,
              "candidate_installed_boards": 6, "panel_outputs": 72, "mode_inputs": 9, "installed_static_cathodes": 90,
              "shift_registers": 12, "digit_patterns_per_board": 1331,
              "boolean_state_cases": verify_control_model(),
              "scope": "native net topology and abstract digital state; no PCB routing or physical claims"}
    (EVIDENCE / "DIGITAL.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
