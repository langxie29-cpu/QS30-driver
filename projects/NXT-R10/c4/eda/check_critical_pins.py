"""Check selected supplier pin functions and cross-board nets against native KiCad XML."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
MAPPING = {
    "TPS26600PWPR": (None, {7: "ARMED", 8: "GND", 9: "GND", 15: "BOOST_IN", 16: "BOOST_IN", 17: "GND"}),
    "TPS54260DGQR": (None, {1: "BUCK_BOOT", 2: "VIN_SW", 4: "BUCK_SS", 5: "BUCK_RT",
                          7: "BUCK_FB", 8: "BUCK_COMP", 9: "GND", 10: "BUCK_SW", 11: "GND"}),
    "ESP32-S3-WROOM-1-N8": (None, {1: "GND", 2: "CTRL_3V3", 3: "ESP_EN", 20: "HV_READY_LOCAL",
                                  27: "BOOT_N", 32: "KEY_DATA_LOCAL", 36: "UART_RX",
                                  37: "UART_TX", 40: "GND", 41: "GND"}),
    "TPS3828-33DBVR": (None, {1: "ESP_EN", 2: "GND", 3: "CTRL_3V3", 4: "WDI", 5: "CTRL_3V3"}),
    "AP7361C-33E-13": (None, {1: "+5V", 2: "GND", 3: "CTRL_3V3"}),
    "TPS22918DBVR": (None, {1: "+5V", 2: "GND", 3: "LED_ON", 4: "LED_CT", 5: "LED_5V", 6: "LED_5V"}),
    "TLV3011BIDBVR": ("START_TIMER", {1: "CLR_N", 2: "GND", 3: "TIMER_REF", 4: "START_TIMER",
                                   5: "TIMER_REF", 6: "PWR_3V3"}),
    "SN74LVC1G07DBVR": ("TIMER_CLAMP", {2: "ARMED", 3: "GND", 4: "TIMER_CLAMP", 5: "PWR_3V3"}),
}


def by_ref(board):
    root = ET.parse(ROOT / "evidence" / f"{board}.xml")
    all_nets = {cmp_node.get("ref"): {} for cmp_node in root.findall("components/comp")}
    for net in root.findall("nets/net"):
        for node in net.findall("node"):
            if node.get("ref") in all_nets:
                all_nets[node.get("ref")][int(node.get("pin"))] = net.get("name").removeprefix("/")
    return [(node.get("ref"), node.findtext("fields/field[@name='MPN']"),
             node.findtext("value"), all_nets[node.get("ref")]) for node in root.findall("components/comp")]


def run():
    boards = {board: by_ref(board) for board in ("PWR", "CTRL", "PANEL")}
    audited = {}
    for mpn, (selector, expected) in MAPPING.items():
        part, = ((board, ref, pads) for board, elements in boards.items() for ref, name, _, pads in elements
                 if mpn == name and (selector is None or selector in pads.values()))
        board, ref, pads = part
        assert all(pads[pad] == net for pad, net in expected.items()), (mpn, ref, pads)
        audited[mpn] = {"board": board, "ref": ref, "checked_pads": expected}

    # Keep the independently measured simulation component values tied to the native sheet.
    for value, nets in (
        ("330k", {"PWR_3V3", "START_TIMER"}),
        ("330", {"START_TIMER", "TIMER_CLAMP"}),
        ("1u/63V film 5%", {"START_TIMER", "GND"}),
        ("10k", {"BUCK_COMP", "BUCK_Z"}),
        ("22n", {"BUCK_Z", "GND"}),
        ("100p", {"BUCK_COMP", "GND"}),
    ):
        refs = [ref for ref, _, actual, pads in boards["PWR"]
                if actual == value and set(pads.values()) == nets]
        assert len(refs) == 1, (value, nets, refs)

    # These lamp nets are tied to physically separate sink pins on the five TLC59283 devices.
    lamps = ("L1_A", "L1_V", "L2_A", "L2_V", "L3_A", "L3_V", "STATUS_GAMMA")
    owners = {}
    for net in lamps:
        owners[net], = ((ref, pad) for ref, mpn, _, pads in boards["PANEL"] if mpn == "TLC59283PW"
                        for pad, signal in pads.items() if signal == net)
    assert len(set(owners.values())) == len(lamps)
    return {"scope": "Selected independent pad/net expectations. Other pin and mechanical qualification open.",
            "parts": audited, "lighting_sinks": owners}

if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
