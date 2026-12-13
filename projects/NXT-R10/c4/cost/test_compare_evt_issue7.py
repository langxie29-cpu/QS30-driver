from dataclasses import replace
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare_evt_issue7 import Inputs, calculate, write


class FirstPurchase(unittest.TestCase):
    def setUp(self):
        self.data=calculate()

    def test_historical_control(self):
        self.assertEqual(self.data["historical_scenario_delta_low"],D("99.93"))
        self.assertEqual(self.data["scenarios"]["historical_3_3"]["low"]["installed_core_with_shell"], D("423.2623"))

    def test_socket_replacement_and_harness(self):
        self.assertEqual(self.data["historical_socket_replacement"]["installed_low_removed"],54)
        row=self.data["scenarios"]["drv_3_5_smt"]["low"]
        self.assertEqual((row["sockets_first_cash"],row["sockets_installed_parts"],
                          row["sockets_spare_part"],row["sockets_installed_freight_allocation"]),(35,27,3,D("4.5")))
        self.assertEqual(row["harness_conductors"],99)
        self.assertEqual(row["harness_first_cash"],D("15"))

    def test_population_packs_and_fees(self):
        row=self.data["scenarios"]["pwr_top_smt"]["low"]
        order=next(line for line in row["parts_order"] if line["mpn"]==Inputs.cathode_mpn)
        self.assertEqual((order["installed"],order["populated"],order["paid"]),(90,150,150))
        self.assertEqual((row["drv_placements_per_board"],row["drv_paste_pads_per_board"],row["drv_smts_unique_mpns"]),(126,365,18))
        self.assertEqual((row["pwr_active"],row["pwr_paid"],row["pwr_placements_per_board"],row["pwr_paste_pads_per_board"]),(1,2,126,347))
        self.assertEqual(row["first_cash_with_shell"],sum(row["first_cash_itemization"].values()))
        packed=calculate(replace(Inputs(),cathode_pack=100))["scenarios"]["pwr_top_smt"]["low"]
        self.assertEqual(packed["first_cash_with_shell"]-row["first_cash_with_shell"],50*Inputs.cathode_low)

    def test_price_and_extra_board_sensitivities(self):
        index="pwr_top_smt"
        row=self.data["scenarios"][index]["low"]
        raised=calculate(replace(Inputs(),cathode_low=D("0.28")))["scenarios"][index]["low"]
        self.assertEqual(raised["first_cash_with_shell"]-row["first_cash_with_shell"],15)
        self.assertEqual(raised["installed_core_with_shell"]-row["installed_core_with_shell"],9)
        extra=calculate(replace(Inputs(),drv_paid=6,pwr_moq=3))["scenarios"][index]["low"]
        self.assertGreater(extra["first_cash_with_shell"],row["first_cash_with_shell"])
        self.assertEqual(extra["installed_core_with_shell"],row["installed_core_with_shell"])

    def test_repeatability(self):
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            write(Path(a),Inputs())
            write(Path(b),Inputs())
            for ext in ("csv","json"):
                filename=f"evt_cost_issue7.{ext}"
                self.assertEqual((Path(a)/filename).read_bytes(),(Path(b)/filename).read_bytes())


if __name__=="__main__":
    unittest.main()
