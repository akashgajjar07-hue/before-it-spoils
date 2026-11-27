"""Professional planning workbook: Rev-03 reference cases (live formulas, no circular references) + Lot register,
case-pack/MOQ calculator, metrics, policy and scenario sheets (values from analysis outputs when they exist,
otherwise an explicit PENDING note), validation checks and a data dictionary. Inputs carry data validation."""
from __future__ import annotations

import json

from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from .. import paths
from ._rev03_builder import build_base

F = "Arial"
H = Font(name=F, bold=True, color="FAFBF5")
HF = PatternFill("solid", fgColor="173F2B")
INP = Font(name=F, color="0000FF")
YEL = PatternFill("solid", fgColor="FFF4C9")
N = Font(name=F)
B = Font(name=F, bold=True)
T = Font(name=F, bold=True, size=14, color="173F2B")
NOTE = Font(name=F, italic=True, color="52615B", size=9)


def _hdr(ws, r, cols):
    for i, c in enumerate(cols, 1):
        x = ws.cell(r, i, c); x.font = H; x.fill = HF; x.alignment = Alignment(wrap_text=True)


def build(out_path=None, analysis: dict | None = None, mode: str = "research"):
    wb = build_base()
    wb["README"]["A1"] = "Before It Spoils — planning workbook (generated; Rev-03 reference cases preserved)"
    # data validation on existing inputs
    dv_int = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0", showErrorMessage=True,
                            error="Enter a whole number >= 0")
    dv_dec = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", showErrorMessage=True)
    dv_q = DataValidation(type="decimal", operator="between", formula1="0.5", formula2="0.999", showErrorMessage=True)
    inp = wb["Inputs"]
    inp.add_data_validation(dv_int); inp.add_data_validation(dv_dec)
    for ref in ("A10:D10", "C14:F16"):
        dv_int.add(ref)
    dv_dec.add("B4:B6")
    od = wb["Order_Decision"]
    od.add_data_validation(dv_q); dv_q.add("B8")
    dv2 = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0"); od.add_data_validation(dv2)
    dv2.add("B4:B7"); dv2.add("B9:B13"); dv2.add("B31:B33")

    # ---- Lot register (live links to Inputs)
    ws = wb.create_sheet("Lot_Register", 2)
    ws["A1"] = "Lot register (HYPOTHETICAL worked case — links to Inputs)"; ws["A1"].font = T
    _hdr(ws, 3, ["Lot ID", "Receipt day", "Units", "Last sellable day", "Life at receipt (days)", "Unit cost (AED)", "Value at cost (AED)", "Expiry verified?"])
    for i, r in enumerate(range(14, 17), 4):
        ws.cell(i, 1, f"=Inputs!B{r}"); ws.cell(i, 2, f"=Inputs!C{r}"); ws.cell(i, 3, f"=Inputs!E{r}")
        ws.cell(i, 4, f"=Inputs!F{r}"); ws.cell(i, 5, f"=Inputs!F{r}-MAX(Inputs!C{r},1)+1")
        ws.cell(i, 6, "=Inputs!$B$5"); ws.cell(i, 7, f"=C{i}*F{i}"); ws.cell(i, 8, "Yes (printed/receipt record)")
    ws["A8"] = "Found stock (count corrections) would enter Hold with an UNVERIFIED copied expiry and cannot be released until identity is resolved by a named person."
    ws["A8"].font = NOTE
    for c, w in zip("ABCDEFGH", [10, 12, 10, 16, 18, 14, 16, 26]):
        ws.column_dimensions[c].width = w

    # ---- Case pack / MOQ calculator: six Rev-03 cases with live R-CP formulas
    ws = wb.create_sheet("CasePack_MOQ")
    ws["A1"] = "R-CP order rounding — six Revision 03 cases (live formulas)"; ws["A1"].font = T
    ws["A2"] = "Uncapped policies round up to the smallest feasible quantity; capped policies use tolerance tau, then round down, then the availability override."; ws["A2"].font = NOTE
    cols = ["Case", "q_raw", "Freshness cap", "Case pack", "MOQ", "Tau (packs)", "Stock ahead at arrival", "Mean demand on arrival day",
            "Min packs m", "q_hi", "q_lo", "Cover gap?", "Final order", "Reason code", "Excess over cap"]
    _hdr(ws, 4, cols)
    cases = [(45.24, 50.24, 12, 0, 69.76), (10.24, 10.24, 12, 0, 69.76), (10.24, 10.24, 12, 24, 69.76),
             (10.24, 10.24, 12, 96, 69.76), (80.0, 80.0, 12, 96, 0.0), (80.0, 80.0, 12, 24, 0.0)]
    for i, (q, cap, cp, moq, ahead) in enumerate(cases, 5):
        ws.cell(i, 1, i - 4)
        for j, v in enumerate((q, cap, cp, moq, 0.5, ahead, 40), 2):
            c = ws.cell(i, j, v); c.font = INP; c.fill = YEL
        ws.cell(i, 9, f"=IF(E{i}>0,MAX(1,CEILING(E{i}/D{i},1)),1)")
        ws.cell(i, 10, f"=IF(B{i}<=0,0,MAX(I{i},CEILING(B{i}/D{i},1))*D{i})")
        ws.cell(i, 11, f"=IF(FLOOR(B{i}/D{i},1)>=I{i},FLOOR(B{i}/D{i},1)*D{i},0)")
        ws.cell(i, 12, f"=G{i}<H{i}")
        ws.cell(i, 13, f"=IF(B{i}<=0,0,IF(J{i}<=C{i}+F{i}*D{i},J{i},IF(K{i}>0,K{i},IF(L{i},J{i},0))))")
        ws.cell(i, 14, f'=IF(B{i}<=0,"NO_NEED",IF(J{i}<=C{i},"WITHIN_CAP",IF(J{i}<=C{i}+F{i}*D{i},"WITHIN_CAP_TOLERANCE",IF(K{i}>0,"ROUNDED_DOWN_BY_CAP",IF(L{i},"CAP_OVERRIDE_FOR_AVAILABILITY","DEFERRED_BY_CAP")))))')
        ws.cell(i, 15, f"=MAX(0,M{i}-C{i})")
    ws["A12"] = "Expected (Revision 03): 48 WITHIN_CAP · 12 WITHIN_CAP_TOLERANCE · 0 DEFERRED · 0 DEFERRED · 96 CAP_OVERRIDE · 84 WITHIN_CAP_TOLERANCE"
    ws["A12"].font = NOTE
    dvc = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0"); ws.add_data_validation(dvc); dvc.add("B5:H10")
    ws.column_dimensions["N"].width = 32

    # ---- Metrics (from ledgers, numerator / denominator explicit)
    ws = wb.create_sheet("Metrics")
    ws["A1"] = "Waste and availability metrics (worked case; numerator / denominator explicit)"; ws["A1"].font = T
    _hdr(ws, 3, ["Metric", "FIFO numerator", "FIFO denominator", "FIFO value", "FEFO numerator", "FEFO denominator", "FEFO value"])
    rows = [("Unit fill rate", "Accounting!B5", "'FIFO_Ledger'!B24", "Accounting!C5", "'FEFO_Ledger'!B24"),
            ("Waste rate (wasted / (opening + received))", "Accounting!B6", "'FIFO_Ledger'!F26", "Accounting!C6", "'FEFO_Ledger'!F26")]
    for i, (lab, n1, d1, n2, d2) in enumerate(rows, 4):
        ws.cell(i, 1, lab).font = N
        ws.cell(i, 2, f"={n1}"); ws.cell(i, 3, f"={d1}"); ws.cell(i, 4, f"=IF(C{i}=0,\"n/a\",B{i}/C{i})")
        ws.cell(i, 5, f"={n2}"); ws.cell(i, 6, f"={d2}"); ws.cell(i, 7, f"=IF(F{i}=0,\"n/a\",E{i}/F{i})")
        ws.cell(i, 4).number_format = ws.cell(i, 7).number_format = "0.0%"
    ws["A7"] = "Zero denominators display n/a (never 0% or 100%)."; ws["A7"].font = NOTE
    ws.column_dimensions["A"].width = 44

    # ---- Policy comparison & scenario analysis (values from simulation outputs, labelled)
    for name, key in (("Policy_Comparison", "policy"), ("Scenario_Analysis", "stress")):
        ws = wb.create_sheet(name)
        ws["A1"] = f"{name.replace('_', ' ')} — {'SIMULATED (fictional network)' if mode == 'research' else mode.upper()}"; ws["A1"].font = T
        if not analysis:
            ws["A3"] = "PENDING — no analysis outputs. Run the authorised research pipeline, then `./bis export`. No values are invented."
            ws["A3"].font = B
            continue
        if key == "policy":
            _hdr(ws, 3, ["Policy", "Fill numerator (sold)", "Fill denominator (demand)", "Fill", "Waste numerator", "Waste denominator", "Waste rate", "Contribution (AED, all holdout seeds)", "Contribution vs P0"])
            pols = analysis["holdout_summaries"]["policy"]
            for i, (p, s) in enumerate(sorted(pols.items()), 4):
                ws.cell(i, 1, p)
                ws.cell(i, 2, s["unit_fill_rate"]["numerator"]); ws.cell(i, 3, s["unit_fill_rate"]["denominator"])
                ws.cell(i, 4, f"=IF(C{i}=0,\"n/a\",B{i}/C{i})"); ws.cell(i, 4).number_format = "0.0%"
                ws.cell(i, 5, s["waste_rate"]["numerator"]); ws.cell(i, 6, s["waste_rate"]["denominator"])
                ws.cell(i, 7, f"=IF(F{i}=0,\"n/a\",E{i}/F{i})"); ws.cell(i, 7).number_format = "0.0%"
                ws.cell(i, 8, round(s["aed"]["contribution"], 2)); ws.cell(i, 9, f"=H{i}-$H$4")
        else:
            _hdr(ws, 3, ["Scenario", "Policy", "Fill", "Waste rate", "Contribution per seed (AED)", "Cap overrides", "Deferred orders"])
            for i, r in enumerate(analysis["stress"], 4):
                for j, v in enumerate((r["scenario"], r["policy"], r["fill"]["value"], r["waste_rate"]["value"],
                                       round(r["contribution_per_seed"], 2), r["cap_overrides"], r["deferred"]), 1):
                    ws.cell(i, j, v)
            for k, v in enumerate(analysis.get("stress_skipped", {}).items(), len(analysis["stress"]) + 6):
                ws.cell(k, 1, v[0]); ws.cell(k, 2, v[1])

    # ---- Data dictionary
    ws = wb.create_sheet("Data_Dictionary")
    ws["A1"] = "Data dictionary"; ws["A1"].font = T
    _hdr(ws, 3, ["Field", "Definition", "Unit", "Provenance"])
    dd = [("Lot", "A quantity of one SKU received together with one last sellable day", "-", "SIMULATED/HYPOTHETICAL"),
          ("Last sellable day", "Final day a unit may be sold under the conservative demonstration constraint", "day", "ASSUMED"),
          ("FEFO", "Issue the lot with the earliest last sellable day first; ties by receipt day, sequence, lot ID", "-", "-"),
          ("Unit fill rate", "Units sold immediately / units demanded", "%", "DERIVED"),
          ("Waste rate", "Units expired (incl. expired in Hold) / (opening sellable + received) in the window", "%", "DERIVED"),
          ("Contribution", "Revenue - COGS - write-off - reject@cost - disposal - holding - logistics (± count adjustments per DEC-002)", "AED", "DERIVED"),
          ("Lost-sales margin", "Unmet demand x (price - cost); memo only, never deducted", "AED", "DERIVED"),
          ("q_raw", "Continuous policy order before pack/MOQ rounding", "units", "DERIVED"),
          ("Freshness cap", "Expected demand during the new lot's life minus expected stock issued ahead of it", "units", "DERIVED"),
          ("R-CP reason", "NO_NEED, PACK_ROUND_UP, MOQ_ROUND_UP, WITHIN_CAP, WITHIN_CAP_TOLERANCE, ROUNDED_DOWN_BY_CAP, CAP_OVERRIDE_FOR_AVAILABILITY, DEFERRED_BY_CAP", "-", "-")]
    for i, row in enumerate(dd, 4):
        for j, v in enumerate(row, 1):
            ws.cell(i, j, v).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 20; ws.column_dimensions["B"].width = 80

    # ---- extra checks on Checks sheet
    ck = wb["Checks"]
    ck["A12"] = "R-CP case 1-6 match Revision 03 expected quantities"
    ck["B12"] = "=AND(CasePack_MOQ!M5=48,CasePack_MOQ!M6=12,CasePack_MOQ!M7=0,CasePack_MOQ!M8=0,CasePack_MOQ!M9=96,CasePack_MOQ!M10=84)"
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if c.font is None or c.font.name != F:
                    c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=c.font.size)
    out_path = out_path or paths.DELIVERABLES / "before_it_spoils_planning_workbook.xlsx"
    wb.save(out_path)
    return out_path
