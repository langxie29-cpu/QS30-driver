"""NXT-C010-GH8-R2-cost: explicit planning sensitivities for the EVT cost model.

These are planning sensitivities, not quotes. Nothing here alters the model in
../../../../cost/compare_evt_issue7.py; it is imported and read only.
"""
import csv
import sys
from decimal import Decimal

sys.path.insert(0, '../../../../cost')
from compare_evt_issue7 import calculate, Inputs

HEADER = [
    'mode', 'band', 'pwr_paid', 'installed', 'cash',
    'core_gap', 'cash_gap', 'spares', 'pack_remainder',
]

CORE_TARGET = Decimal('350')
CASH_TARGET = Decimal('1000')


def plan_rows():
    rows = []
    # drv_only: base model, driver board only, no power supply MOQ paid.
    for band in ('low', 'high'):
        cases = calculate()['scenarios']['drv_3_5_smt'][band]
        rows.append(_row('drv_only', 1, band, cases))
    # pwr2 / pwr5: power supply MOQ sensitivities (planning cases, not quotes).
    for mode, n in (('pwr2', 2), ('pwr5', 5)):
        for band in ('low', 'high'):
            cases = calculate(Inputs(pwr_moq=n))['scenarios']['pwr_top_smt'][band]
            rows.append(_row(mode, n, band, cases))
    return rows


def _row(mode, pwr_paid, band, cases):
    installed = cases['installed_core_with_shell']
    cash = cases['first_cash_with_shell']
    return {
        'mode': mode,
        'band': band,
        'pwr_paid': str(pwr_paid),
        'installed': str(installed),
        'cash': str(cash),
        'core_gap': str(Decimal(installed) - CORE_TARGET),
        'cash_gap': str(Decimal(cash) - CASH_TARGET),
        'spares': str(cases['spare_parts_cash']),
        'pack_remainder': str(cases['pack_remainder_cash']),
    }


def main():
    rows = plan_rows()
    with open('scenarios.csv', 'w', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(','.join(r[h] for h in HEADER))


if __name__ == '__main__':
    main()
