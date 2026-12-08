"""Component-level source for the NXT-R10 schematic candidates."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Part:
    ref: str
    kind: str
    value: str
    mpn: str
    footprint: str
    nets: tuple
    group: str
    cost: str
    dnp: bool = False


@dataclass
class Board:
    name: str
    parts: list = field(default_factory=list)
    group: str = ""
    counters: dict = field(default_factory=dict)

    def section(self, name):
        self.group = name

    def add(self, kind, mpn, footprint, nets, cost, *, value=None, ref=None, dnp=False):
        prefix = kind[0]
        if ref is None:
            self.counters[prefix] = self.counters.get(prefix, 0) + 1
            ref = f"{prefix}{self.counters[prefix]}"
        self.parts.append(Part(ref, kind, value or mpn, mpn, footprint, tuple(nets),
                               self.group, cost, dnp))
        return ref

    def r(self, value, a, b, *, suffix=None, case="0603", cost="generic", dnp=False):
        codes = {"0": "0000", "33": "33R0", "100": "1000", "1k": "1001",
                 "2.2k": "2201", "3.3k": "3301", "4.7k": "4701", "10k": "1002", "11k": "1102",
                 "13.7k": "1372", "15k": "1502", "20k": "2002", "22k": "2202", "24.9k": "2492",
                 "33k": "3302", "47k": "4702", "52.3k": "5232", "100k": "1003", "120k": "1203",
                 "138k": "1383", "220k": "2203", "402k": "4023", "443k": "4433",
                 "499k": "4993", "576k": "5763", "0.091": "R091"}
        mpn = suffix or f"RC{case}FR-07{codes[value]}L"
        return self.add("R", mpn, "Resistor_SMD:R_" + {"0603": "0603_1608", "1206": "1206_3216",
                        "2010": "2010_5025", "2512": "2512_6332"}[case] + "Metric",
                        (a, b), cost, value=value, dnp=dnp)

    def cap(self, value, a, b="GND"):
        parts = {
            "100p": ("CC0603JRNPO9BN101", "0603_1608", "generic"),
            "1n": ("CC0603KRX7R9BB102", "0603_1608", "generic"),
            "2.2n": ("CC0603KRX7R9BB222", "0603_1608", "generic"),
            "10n": ("CC0603KRX7R9BB103", "0603_1608", "generic"),
            "22n": ("CC0603KRX7R9BB223", "0603_1608", "generic"),
            "47n": ("CC0603KRX7R9BB473", "0603_1608", "generic"),
            "100n": ("CC0603KRX7R9BB104", "0603_1608", "generic"),
            "100n/630V": ("C3216X7T2J104K160AA", "1206_3216", "hvpassive"),
            "1u": ("GRM188R71H105KAALD", "0603_1608", "generic"),
            "2.2u": ("GRM21BR71H225KA73L", "0805_2012", "lvpassive"),
            "4.7u/50V": ("GRM31CR71H475KA12L", "1206_3216", "lvpassive"),
            "10u": ("CL21A106KPFNNNE", "0805_2012", "lvpassive"),
            "22u": ("GRM31CR71C226KE11L", "1206_3216", "lvpassive"),
        }
        mpn, size, cost = parts[value]
        return self.add("C", mpn, f"Capacitor_SMD:C_{size}Metric", (a, b), cost, value=value)

    def bypass(self, rail):
        self.cap("100n", rail)

    def flag(self, net):
        self.add("P", "PWR_FLAG", "", (net,), "virtual", ref=f"#FLG0{len(self.parts)+1:03d}")

    def xh(self, nets):
        n = len(nets)
        return self.add(f"J{n}", f"B{n}B-XH-A(LF)(SN)",
                        f"Connector_JST:JST_XH_B{n}B-XH-A_1x{n:02d}_P2.50mm_Vertical",
                        nets, "xh")

    def hv(self, hv_net):
        return self.add("J4", "B4P-VH(LF)(SN)",
                        "Connector_JST:JST_VH_B4P-VH_1x04_P3.96mm_Vertical",
                        (hv_net, None, None, "GND"), "vh")

    def ldo(self, rail, supply="+5V"):
        self.add("U_TLV755", "TLV75533PDBVR", "Package_TO_SOT_SMD:SOT-23-5",
                 (supply, "GND", supply, None, rail), "ldo")
        self.cap("2.2u", supply)
        self.cap("2.2u", rail)

    def supervisor(self, rail, reset):
        self.add("U_RST", "TLV803EA29VDBZR", "Package_TO_SOT_SMD:SOT-23",
                 (reset, rail, "GND"), "supervisor")
        self.bypass(rail)


# The pin order is the actual package number order, including exposed pads.
PINS = {
    "R": "1 2", "C": "1 2", "CP": "+ -", "L": "1 2", "F": "1 2",
    "D": "K A", "D_Z": "A NC:n K", "P": "PWR:po",
    "Q_NPN": "B:i E:p C:p", "Q_MOS": "G:i S:p D:p",
    "Q_TO220": "G:i D:p S:p",
    "U_BUCK": "BOOT:o VIN:pi EN:i SS:i RT:i PGOOD:od FB:i COMP:o GND:pi PH:o EP:p",
    "U_EFUSE": "IN:pi IN:p UVLO:i NC:n OVP:i MODE:i SHDN:i RTN:p GND:pi IMON:o ILIM:i DVDT:i NC:n FLT:od OUT:po OUT:p EP:p",
    "U_BOOST": "BIAS:pi VCC:po GATE:o PGND:pi CS:i COMP:o AGND:pi FB:i SS:i RT:i PGOOD:od UVLO:i EP:p",
    "U_TLV755": "IN:pi GND:pi EN:i NC:n OUT:po",
    "U_CTRL_LDO": "IN:pi GND:pi OUT:po",
    "U_BIAS": "OUT:po GND:pi IN:pi",
    "U_COMP": "OUT:od GND:pi IN+:i IN-:i REF:o VCC:pi",
    "U_COMP_PP": "OUT:o GND:pi IN+:i IN-:i REF:o VCC:pi",
    "U_RST": "RESET_N:od VCC:pi GND:pi",
    "U_WDT": "RESET_N:od GND:pi MR_N:i WDI:i VCC:pi",
    "U_OD": "NC:n A:i GND:pi Y:od VCC:pi",
    "U_SCHMITT": "NC:n A:i GND:pi Y:o VCC:pi",
    "U_AND": "A:i B:i GND:pi Y:o VCC:pi",
    "U_DFF": "CLK:i D:i Q_N:o GND:pi Q:o CLR_N:i PRE_N:i VCC:pi",
    "U_BUFFER": "OE1_N:i A1:i Y1:o OE2_N:i A2:i Y2:o GND:pi Y3:o A3:i OE3_N:i Y4:o A4:i OE4_N:i VCC:pi",
    "U_HC": "QB:o QC:o QD:o QE:o QF:o QG:o QH:o GND:pi QH_SER:o SRCLR_N:i SRCLK:i RCLK:i OE_N:i SER:i QA:o VCC:pi",
    "U_ESP": ("GND:pi 3V3:pi EN:i GPIO4:b GPIO5:b GPIO6:b GPIO7:b GPIO15:b GPIO16:b GPIO17:b GPIO18:b "
              "GPIO8:b GPIO19:b GPIO20:b GPIO3:b GPIO46:b GPIO9:b GPIO10:b GPIO11:b GPIO12:b GPIO13:b "
              "GPIO14:b GPIO21:b GPIO47:b GPIO48:b GPIO45:b GPIO0:b GPIO35:b GPIO36:b GPIO37:b GPIO38:b "
              "GPIO39:b GPIO40:b GPIO41:b GPIO42:b RXD0:b TXD0:b GPIO2:b GPIO1:b GND:p EP:p"),
    "J_BARREL": "CENTER:po SLEEVE:po SWITCH:p",
    "J_TUBE": "NC:n A K0 K9 K8 K7 K6 NC:n K5 K4 K3 K2 K1",
    "SW": "1 2",
}

PWR_LINK = ("+5V", "GND", "RUN_EN", "ARM_CLK", "HV_READY", "GND")
DRV_LINK = ("+5V", "GND", "DATA", "CLK", "GND", "LATCH", "SHOW", "GND")
QS30_PINS = (3, 13, 12, 11, 10, 9, 7, 6, 5, 4)
HC_Q_PINS = (15, 1, 2, 3, 4, 5, 6, 7)
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"


def pwr():
    b = Board("PWR")
    b.section("24 V entry and interlock")
    b.add("J2", "1715721", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
          ("VIN_RAW", "GND"), "jack")
    b.flag("VIN_RAW")
    b.flag("GND")
    b.add("F", "0451001.MRL", "R10_Review:Littelfuse_451_2410", ("VIN_RAW", "VIN_FUSED"), "fuse")
    b.add("D", "SS36-E3/57T", "Diode_SMD:D_SMC", ("VIN_DIODE", "VIN_FUSED"), "hvpassive")
    b.add("D", "SMBJ26A-13-F", "Diode_SMD:D_SMB", ("VIN_DIODE", "GND"), "hvpassive")
    b.xh(("VIN_DIODE", "VIN_SW"))
    b.cap("4.7u/50V", "VIN_SW")
    b.cap("4.7u/50V", "VIN_DIODE")
    b.flag("VIN_SW")

    b.section("5 V buck and control rail")
    b.add("U_BUCK", "TPS54260DGQR", "Package_SO:MSOP-10-1EP_3x3mm_P0.5mm_EP1.73x1.98mm",
          ("BUCK_BOOT", "VIN_SW", None, "BUCK_SS", "BUCK_RT", None, "BUCK_FB",
           "BUCK_COMP", "GND", "BUCK_SW", "GND"), "buck")
    b.cap("100n", "BUCK_BOOT", "BUCK_SW")
    b.cap("10n", "BUCK_SS")
    b.r("402k", "BUCK_RT", "GND")
    b.add("D", "SS36-E3/57T", "Diode_SMD:D_SMC", ("BUCK_SW", "GND"), "hvpassive")
    b.add("L", "SRR1260-470M", "Inductor_SMD:L_Bourns_SRR1260",
          ("BUCK_SW", "+5V"), "buck_l")
    b.cap("22u", "+5V")
    b.cap("22u", "+5V")
    b.flag("+5V")
    b.r("52.3k", "+5V", "BUCK_FB")
    b.r("10k", "BUCK_FB", "GND")
    b.r("33k", "BUCK_COMP", "BUCK_Z")
    b.cap("4.7u/50V", "VIN_SW")
    b.cap("2.2n", "BUCK_Z")
    b.cap("100p", "BUCK_COMP")
    b.ldo("PWR_3V3")
    b.xh(PWR_LINK)

    b.section("Boost input cutoff")
    b.add("U_EFUSE", "TPS26600PWPR", "Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.66x2.46mm",
          ("VIN_SW", "VIN_SW", "EF_UV", None, "EF_OV", "EF_MODE", "ARMED", "GND",
           "GND", None, "EF_ILIM", "EF_DVDT", None, None, "BOOST_IN", "BOOST_IN", "GND"), "efuse")
    b.r("138k", "VIN_SW", "EF_UV")
    b.r("10k", "EF_UV", "GND")
    b.r("220k", "VIN_SW", "EF_OV")
    b.r("10k", "EF_OV", "GND")
    b.r("402k", "EF_MODE", "GND")
    b.r("24.9k", "EF_ILIM", "GND")
    b.cap("22n", "EF_DVDT")
    b.r("47k", "ARMED", "GND")
    b.cap("4.7u/50V", "BOOST_IN")

    b.section("Independent shutdown and arm latch")
    b.r("10k", "PWR_3V3", "CLR_N")
    b.r("47k", "RUN_EN", "GND")
    b.r("47k", "ARM_CLK", "GND")
    b.supervisor("PWR_3V3", "CLR_N")
    b.add("U_OD", "SN74LVC1G07DBVR", SOT23_5, (None, "RUN_EN", "GND", "CLR_N", "PWR_3V3"), "gate")
    b.bypass("PWR_3V3")
    b.add("U_SCHMITT", "SN74LVC1G17DBVR", SOT23_5,
          (None, "ARM_CLK", "GND", "ARM_EDGE", "PWR_3V3"), "gate")
    b.bypass("PWR_3V3")
    b.add("U_DFF", "SN74LVC1G74DCTR", "Package_SO:SSOP-8_2.95x2.8mm_P0.65mm",
          ("ARM_EDGE", "PWR_3V3", "DISARMED", "GND", "ARMED", "CLR_N", "PWR_3V3", "PWR_3V3"), "dff")
    b.bypass("PWR_3V3")
    b.xh(("TEMP_SENSE", "GND"))
    b.r("2.2k", "PWR_3V3", "TEMP_SENSE")
    b.cap("10n", "TEMP_SENSE")
    b.r("13.7k", "TEMP_SENSE", "TEMP_OPEN")
    b.r("10k", "TEMP_OPEN", "GND")
    b.add("U_COMP", "TLV3011BIDBVR", "Package_TO_SOT_SMD:SOT-23-6",
          ("CLR_N", "GND", "TEMP_SENSE", "HOT_REF", "HOT_REF", "PWR_3V3"), "comp")
    b.bypass("PWR_3V3")
    b.add("U_COMP", "TLV3011BIDBVR", "Package_TO_SOT_SMD:SOT-23-6",
          ("CLR_N", "GND", "OPEN_REF", "TEMP_OPEN", "OPEN_REF", "PWR_3V3"), "comp")
    b.bypass("PWR_3V3")
    b.add("U_COMP", "TLV3011BIDBVR", "Package_TO_SOT_SMD:SOT-23-6",
          ("CLR_N", "GND", "OV_REF", "OV_SENSE", "OV_REF", "PWR_3V3"), "comp")
    b.bypass("PWR_3V3")

    b.section("173.8 V boost and feedback")
    b.add("U_BIAS", "L78L12ACZ", "Package_TO_SOT_THT:TO-92_Inline",
          ("BIAS_12V", "GND", "BOOST_IN"), "bias_reg")
    b.cap("100n", "BOOST_IN")
    b.cap("100n", "BIAS_12V")
    b.r("10k", "BIAS_12V", "GND")
    b.add("D", "SS16-13-F", "Diode_SMD:D_SMA", ("BOOST_BIAS", "BOOST_IN"), "lvpassive")
    b.add("D", "SS16-13-F", "Diode_SMD:D_SMA", ("GATE_BIAS", "BIAS_12V"), "lvpassive")
    b.flag("BOOST_BIAS")
    b.add("U_BOOST", "LM51551DSST", "Package_SON:WSON-12-1EP_3x3mm_P0.5mm_EP1.5x2.5mm",
          ("BOOST_BIAS", "GATE_BIAS", "GATE_DRV", "GND", "BOOST_CS", "BOOST_COMP", "GND",
           "BOOST_FB", "BOOST_SS", "BOOST_RT", None, "BOOST_UVLO", "GND"), "boost")
    b.cap("100n", "BOOST_BIAS")
    b.cap("2.2u", "GATE_BIAS")
    b.cap("22n", "BOOST_SS")
    b.r("220k", "BOOST_RT", "GND")
    b.r("120k", "BOOST_IN", "BOOST_UVLO")
    b.r("10k", "BOOST_UVLO", "GND")
    b.r("4.7k", "DISARMED", "DISABLE_BASE")
    b.r("22k", "DISABLE_BASE", "GND")
    b.add("Q_NPN", "MMBT3904-7-F", SOT23, ("DISABLE_BASE", "GND", "BOOST_UVLO"), "signal_bjt")
    b.r("33", "GATE_DRV", "GATE")
    b.r("100k", "GATE", "SHUNT_HI")
    b.add("Q_TO220", "STP7NM60N", "Package_TO_SOT_THT:TO-220-3_Vertical",
          ("GATE", "BOOST_SW", "SHUNT_HI"), "mos")
    b.r("0.091", "SHUNT_HI", "GND", suffix="WSL2010R0910FEA", case="2010", cost="shunt")
    b.r("100", "SHUNT_HI", "BOOST_CS")
    b.cap("100p", "BOOST_CS")
    b.add("L", "SRR1260-221K", "Inductor_SMD:L_Bourns_SRR1260",
          ("BOOST_IN", "BOOST_SW"), "boost_l")
    b.add("D", "STTH3R04S", "Diode_SMD:D_SMC", ("HV_BUS", "BOOST_SW"), "rectifier")
    b.r("22k", "BOOST_COMP", "BOOST_Z")
    b.cap("47n", "BOOST_Z")
    b.cap("100p", "BOOST_COMP")

    def hv_divider(root, name, value, accuracy):
        point = root
        for i in range(3):
            target = name if i == 2 else f"{name}_{i+1}"
            suffix = f"RT1206BRD07{value}" if accuracy else None
            display = {"576KL": "576k", "499KL": "499k", "442KL": "442k"}[value]
            b.r(display, point, target, suffix=suffix or "RC1206FR-07442KL",
                case="1206", cost="divider" if accuracy else "hvpassive")
            point = target
        b.r("10k", name, "GND", suffix="RT0603BRD0710KL" if accuracy else None,
            cost="divider" if accuracy else "generic")

    hv_divider("HV_BUS", "BOOST_FB", "576KL", True)
    b.section("HV sense, discharge and branch feeds")
    hv_divider("HV_BUS", "OV_SENSE", "499KL", True)
    hv_divider("HV_BUS", "READY_SENSE", "442KL", False)
    b.add("U_COMP_PP", "TLV3012BIDBVR", "Package_TO_SOT_SMD:SOT-23-6",
          ("BUS_OK", "GND", "READY_SENSE", "READY_REF", "READY_REF", "PWR_3V3"), "comp")
    b.bypass("PWR_3V3")
    b.add("U_AND", "SN74LVC1G08DBVR", SOT23_5, ("BUS_OK", "ARMED", "GND", "HV_READY", "PWR_3V3"), "gate")
    b.bypass("PWR_3V3")
    b.add("CP", "250BXC4R7M8X11.5", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
          ("HV_BUS", "GND"), "electrolytic", value="4.7u/250V")
    b.cap("100n/630V", "HV_BUS")
    for branch in ("A", "B"):
        b.r("220k", "HV_BUS", f"BLEED_{branch}", case="1206", cost="hvpassive")
        b.r("220k", f"BLEED_{branch}", "GND", case="1206", cost="hvpassive")
    for ch in (1, 2, 3):
        b.add("R", "NFR25H0001000JR500", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
              ("HV_BUS", f"HV{ch}"), "fusible", value="100R fusible")
        b.hv(f"HV{ch}")
    return b


def ctrl():
    b = Board("CTRL")
    b.section("Power and watchdog")
    b.xh(PWR_LINK)
    b.flag("+5V")
    b.flag("GND")
    b.add("U_CTRL_LDO", "AP7361C-33E-13", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
          ("+5V", "GND", "CTRL_3V3"), "ctrl_ldo")
    b.cap("22u", "+5V")
    b.cap("22u", "CTRL_3V3")
    b.cap("10u", "CTRL_3V3")
    b.bypass("CTRL_3V3")
    b.r("10k", "CTRL_3V3", "ESP_EN")
    b.r("10k", "CTRL_3V3", "BOOT_N")
    b.cap("1u", "ESP_EN")
    b.add("U_WDT", "TPS3828-33DBVR", SOT23_5,
          ("ESP_EN", "GND", "CTRL_3V3", "WDI", "CTRL_3V3"), "watchdog")
    b.bypass("CTRL_3V3")
    b.r("1k", "HEARTBEAT", "GND")
    b.add("J2", "61300211121", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
          ("HEARTBEAT", "WDI"), "tft_header")
    b.r("47k", "RUN_EN", "GND")
    b.r("47k", "ARM_CLK", "GND")
    b.r("47k", "HV_READY", "GND")
    b.r("47k", "SHOW_REQ", "GND")
    b.r("47k", "SHOW_COMMON", "GND")
    b.add("U_AND", "SN74LVC1G08DBVR", SOT23_5,
          ("HV_READY", "SHOW_REQ", "GND", "SHOW_COMMON", "CTRL_3V3"), "gate")
    b.bypass("CTRL_3V3")
    b.section("ESP32-S3 and programming")
    gpio = {4: "DATA1", 5: "DATA2", 6: "DATA3", 7: "CLK_COMMON", 8: "LATCH_COMMON",
            9: "SHOW_REQ", 10: "RUN_EN", 11: "ARM_CLK", 12: "HV_READY",
            13: "HEARTBEAT", 14: "ARM_BUTTON_N", 15: "TFT_CS", 16: "TFT_RESET",
            17: "TFT_DC", 18: "TFT_MOSI", 21: "TFT_SCK", 0: "BOOT_N"}
    esp = {}
    for index, pin in enumerate(PINS["U_ESP"].split(), 1):
        name = pin.split(":")[0]
        if name.startswith("GPIO"):
            esp[index] = gpio.get(int(name[4:]))
        else:
            esp[index] = {"GND": "GND", "EP": "GND", "3V3": "CTRL_3V3", "EN": "ESP_EN",
                          "RXD0": "UART_RX", "TXD0": "UART_TX"}[name]
    b.add("U_ESP", "ESP32-S3-WROOM-1-N8", "RF_Module:ESP32-S3-WROOM-1",
          tuple(esp.values()), "esp")
    b.xh(("GND", "UART_TX", "UART_RX", "BOOT_N", "ESP_EN"))
    b.r("47k", "CTRL_3V3", "UART_RX")
    b.r("10k", "CTRL_3V3", "ARM_BUTTON_N")
    b.xh(("ARM_BUTTON_N", "GND"))
    b.section("Display and three logic harnesses")
    b.add("J9", "61300911121", "Connector_PinHeader_2.54mm:PinHeader_1x09_P2.54mm_Vertical",
          ("+5V", "GND", "TFT_CS", "TFT_RESET", "TFT_DC", "TFT_MOSI", "TFT_SCK",
           "CTRL_3V3", None), "tft_header")
    b.r("10k", "TFT_CS", "CTRL_3V3")
    b.r("10k", "TFT_RESET", "CTRL_3V3")
    b.cap("100n", "+5V")
    for ch in (1, 2, 3):
        b.r("33", f"DATA{ch}", f"TX_DATA{ch}")
        for signal in ("CLK", "LATCH", "SHOW"):
            b.r("33", f"{signal}_COMMON", f"TX_{signal}{ch}")
        b.xh(tuple(f"TX_{signal}{ch}" if signal in ("DATA", "CLK", "LATCH", "SHOW") else signal
                   for signal in DRV_LINK))
    return b


def drv():
    b = Board("DRV")
    b.section("Logic interface and local blanking")
    b.xh(DRV_LINK)
    b.hv("HV")
    b.flag("+5V")
    b.flag("GND")
    b.add("D", "SS14-13-F", "Diode_SMD:D_SMA", ("DRV_5V_ISO", "+5V"), "lvpassive")
    b.flag("DRV_5V_ISO")
    b.ldo("DRV_3V3", "DRV_5V_ISO")
    b.cap("10u", "DRV_5V_ISO")
    b.add("D_Z", "BZX84C3V9-7-F", SOT23, ("GND", None, "DRV_3V3"), "clamp")
    for signal in ("DATA", "CLK", "LATCH", "SHOW"):
        b.r("47k", signal, "GND")
    b.add("U_BUFFER", "SN74LVC125APWR", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
          ("GND", "DATA", "SER_A", "GND", "CLK", "SRCLK", "GND", "RCLK", "LATCH", "GND",
           "SHOW_LOCAL", "SHOW", "GND", "DRV_3V3"), "buffer")
    b.bypass("DRV_3V3")
    b.supervisor("DRV_3V3", "RESET_N")
    b.r("10k", "DRV_3V3", "RESET_N")
    b.add("U_DFF", "SN74LVC1G74DCTR", "Package_SO:SSOP-8_2.95x2.8mm_P0.65mm",
          ("RCLK", "DRV_3V3", None, "GND", "FRAME_VALID", "RESET_N", "DRV_3V3", "DRV_3V3"), "dff")
    b.bypass("DRV_3V3")
    b.add("U_AND", "SN74LVC1G08DBVR", SOT23_5,
          ("SHOW_LOCAL", "FRAME_VALID", "GND", "OE_GATE", "DRV_3V3"), "gate")
    b.bypass("DRV_3V3")
    b.r("47k", "OE_GATE", "GND")
    b.add("Q_MOS", "2N7002-7-F", SOT23, ("OE_GATE", "GND", "OE_N"), "blank_mos")
    b.r("10k", "DRV_3V3", "OE_N")
    b.section("Four static shift registers")
    for stage in range(4):
        pins = [None] * 16
        for output, pin in enumerate(HC_Q_PINS):
            channel = stage * 8 + output
            if channel < 30:
                pins[pin - 1] = f"BIT{channel:02}"
        pins[7] = "GND"
        pins[8] = f"SER_{chr(66 + stage)}" if stage < 3 else None
        pins[9:14] = ("RESET_N", "SRCLK", "RCLK", "OE_N", f"SER_{chr(65 + stage)}")
        pins[15] = "DRV_3V3"
        b.add("U_HC", "74HC595PW", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
              pins, "hc595")
        b.bypass("DRV_3V3")
    for tube in range(1, 4):
        b.section(f"Tube {tube} static cathodes and anode limiter")
        tube_pins = [None] * 13
        tube_pins[1] = f"A{tube}"
        b.r("11k", "HV", f"A{tube}_MID", case="2512", suffix="CRCW251211K0FKEGHP", cost="anode")
        b.r("11k", f"A{tube}_MID", f"A{tube}", case="2512", suffix="CRCW251211K0FKEGHP", cost="anode")
        for digit, pin in enumerate(QS30_PINS):
            k = f"K{tube}_{digit}"
            base = f"B{tube}_{digit}"
            channel = (tube - 1) * 10 + digit
            tube_pins[pin - 1] = k
            b.r("3.3k", f"BIT{channel:02}", base)
            b.r("22k", base, "GND")
            b.add("Q_NPN", "MMBTA42", SOT23, (base, "GND", k), "mmbta42")
        b.add("J_TUBE", "GZC13-F", "R10_Review:QS30-1_Wire_Terminations",
              tube_pins, "socket", value=f"QS30-1 socket {tube}")
    return b


def boards():
    return pwr(), ctrl(), drv()
