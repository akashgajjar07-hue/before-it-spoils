"""Revision 03 workbook builder (formulas only), wrapped as a function. Generated from the validated rev03 build script."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment


def build_base():

    wb = Workbook()
    F = "Arial"
    H = Font(name=F, bold=True, color="FAFBF5"); HF = PatternFill("solid", fgColor="173F2B")
    INP = Font(name=F, color="0000FF"); YEL = PatternFill("solid", fgColor="FFF4C9")
    B = Font(name=F, bold=True); N = Font(name=F); T = Font(name=F, bold=True, size=14, color="173F2B")
    NOTE = Font(name=F, italic=True, color="52615B", size=9)
    thin = Border(bottom=Side(style="thin", color="D8DCCF"))

    def hdr(ws, r, cols):
        for i, c in enumerate(cols, 1):
            x = ws.cell(r, i, c); x.font = H; x.fill = HF; x.alignment = Alignment(wrap_text=True, vertical="center")

    def inp(cell, v, note=None):
        cell.value = v; cell.font = INP; cell.fill = YEL
        if note: cell.comment = Comment(note, "Before It Spoils")

    # ------------------------------------------------------------------ README
    ws = wb.active; ws.title = "README"
    rows = [
     ("Before It Spoils — worked examples workbook (Revision 03 — validation package)", T),
     ("Every number here is HYPOTHETICAL teaching data. Nothing describes a real retailer, the UAE market or FreshRetailNet.", B),
     ("", N),
     ("Purpose: independent, formula-driven reproduction of the report's worked cases, with the corrections from the independent review applied.", N),
     ("Sheets", B),
     ("Inputs — lot table, demand, price and cost (edit the blue cells on yellow).", N),
     ("FEFO_Ledger / FIFO_Ledger — lot-by-day inventory ledgers. No circular references: each day is a fixed block of rows sorted by a unique priority key, and each formula reads only rows above it or the previous day's block.", N),
     ("Accounting — unified contribution (each dirham of cost counted once) and a demonstration of the double-count the review found in the report's Section 16 cost function.", N),
     ("Newsvendor — critical-ratio order for a one-day product, including the cost of an optimistic salvage assumption.", N),
     ("Order_Decision — P0 vs P2a vs P2b orders, then the frozen R-CP rule that reconciles case packs and MOQ with the freshness cap.", N),
     ("Checks — every conservation and identity check; all must read TRUE.", N),
     ("", N),
     ("Legend", B),
     ("Blue text on yellow = input you may change. Black = formula. Do not overwrite formulas.", N),
     ("Priority keys: FEFO = last sellable day, then receipt day, then receipt sequence, then lot ID. FIFO = receipt day, then receipt sequence, then lot ID. Keys are unique by construction, so equal expiry dates never allocate the same demand twice.", N),
     ("Event order within a day: receipt → issue (demand) → expiry → close. Lost demand is not deferred.", N),
     ("Expected results with the default inputs: FIFO sells 50, wastes 20, loses 10; FEFO sells 60, wastes 0, closes with 10. This is acceptance test AT-01 for the simulator.", N),
    ]
    for i, (t, f) in enumerate(rows, 1):
        c = ws.cell(i, 1, t); c.font = f; c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 120

    # ------------------------------------------------------------------ Inputs
    ws = wb.create_sheet("Inputs")
    ws["A1"] = "Inputs (HYPOTHETICAL)"; ws["A1"].font = T
    ws["A3"] = "Commercial"; ws["A3"].font = B
    for r, (lab, v, note) in enumerate([
        ("Retail price (AED/unit)", 10, "Hypothetical, from report Section 18."),
        ("Unit purchase cost (AED/unit)", 6, "Hypothetical, from report Section 18."),
        ("Disposal cost (AED/wasted unit)", 0, "Report Section 18 used none; set >0 to test."),
    ], start=4):
        ws.cell(r, 1, lab).font = N; inp(ws.cell(r, 2), v, note)
    ws["A8"] = "Daily demand (units) — demand is known here; the simulator draws it"; ws["A8"].font = B
    for d in range(1, 5):
        ws.cell(9, d, f"Day {d}").font = B; inp(ws.cell(10, d), 15)
    ws["A12"] = "Lots"; ws["A12"].font = B
    hdr(ws, 13, ["Lot index", "Lot ID", "Receipt day (0 = opening stock)", "Receipt sequence (same-day tie-break)", "Units", "Last sellable day", "FEFO key", "FEFO rank", "FIFO key", "FIFO rank"])
    lots = [(1, "A", 0, 1, 20, 4), (2, "B", 1, 1, 30, 2), (3, "C", 3, 1, 20, 6)]
    for i, (ix, lid, rd, seq, u, ls) in enumerate(lots):
        r = 14 + i
        ws.cell(r, 1, ix).font = N; inp(ws.cell(r, 2), lid); inp(ws.cell(r, 3), rd); inp(ws.cell(r, 4), seq)
        inp(ws.cell(r, 5), u); inp(ws.cell(r, 6), ls)
        ws.cell(r, 7, f"=F{r}*1000000+C{r}*10000+D{r}*100+A{r}")
        ws.cell(r, 8, f"=COUNTIF($G$14:$G$16,\"<\"&G{r})+1")
        ws.cell(r, 9, f"=C{r}*10000+D{r}*100+A{r}")
        ws.cell(r, 10, f"=COUNTIF($I$14:$I$16,\"<\"&I{r})+1")
    ws["A18"] = ("Keys concatenate the tie-break fields into one number, so ranks are always unique "
                 "(review §4.4: expiry date, then receipt timestamp, then lot ID).")
    ws["A18"].font = NOTE
    for col, w in zip("ABCDEFGHIJ", [30, 10, 16, 18, 10, 14, 14, 10, 12, 10]):
        ws.column_dimensions[col].width = w

    # ------------------------------------------------------------------ Ledgers
    def ledger(name, rankcol):
        ws = wb.create_sheet(name)
        ws["A1"] = f"{name.replace('_', ' ')} — lot-by-day ledger (HYPOTHETICAL)"; ws["A1"].font = T
        ws["A2"] = ("Each day is a block of 3 rows in priority order. 'Demand remaining' reads only rows above "
                    "in the same block; 'Opening' reads only the previous day's block. No circular references.")
        ws["A2"].font = NOTE
        cols = ["Day", "Priority position", "Lot ID", "Receipt day", "Last sellable day", "Opening", "Receipt",
                "Available", "Day demand", "Demand remaining before this lot", "Issued (sold)", "Expired (waste)", "Closing"]
        hdr(ws, 4, cols)
        r = 5; blocks = {}
        for d in range(1, 5):
            start = r; blocks[d] = (start, start + 2)
            for pos in range(1, 4):
                ws.cell(r, 1, d); ws.cell(r, 2, pos)
                ws.cell(r, 3, f"=INDEX(Inputs!$B$14:$B$16,MATCH(B{r},Inputs!${rankcol}$14:${rankcol}$16,0))")
                ws.cell(r, 4, f"=INDEX(Inputs!$C$14:$C$16,MATCH(C{r},Inputs!$B$14:$B$16,0))")
                ws.cell(r, 5, f"=INDEX(Inputs!$F$14:$F$16,MATCH(C{r},Inputs!$B$14:$B$16,0))")
                units = f"INDEX(Inputs!$E$14:$E$16,MATCH(C{r},Inputs!$B$14:$B$16,0))"
                if d == 1:
                    ws.cell(r, 6, f"=IF(D{r}<1,{units},0)")
                else:
                    ps, pe = blocks[d - 1]
                    ws.cell(r, 6, f"=SUMIFS($M${ps}:$M${pe},$C${ps}:$C${pe},C{r})")
                ws.cell(r, 7, f"=IF(D{r}=A{r},{units},0)")
                ws.cell(r, 8, f"=IF(E{r}>=A{r},F{r}+G{r},0)")
                ws.cell(r, 9, f"=INDEX(Inputs!$A$10:$D$10,1,A{r})")
                if pos == 1:
                    ws.cell(r, 10, f"=I{r}")
                else:
                    ws.cell(r, 10, f"=MAX(0,I{r}-SUM(K${start}:K{r-1}))")
                ws.cell(r, 11, f"=MIN(H{r},J{r})")
                ws.cell(r, 12, f"=IF(E{r}=A{r},H{r}-K{r},0)")
                ws.cell(r, 13, f"=H{r}-K{r}-L{r}")
                for c in range(1, 14):
                    ws.cell(r, c).border = thin; ws.cell(r, c).font = N
                r += 1
        # daily summary
        r += 1; ws.cell(r, 1, "Daily summary").font = B; r += 1
        hdr(ws, r, ["Day", "Demand", "Sold", "Lost (unmet demand)", "Expired", "Closing stock"]); r += 1
        s0 = r
        for d in range(1, 5):
            a, b = blocks[d]
            ws.cell(r, 1, d)
            ws.cell(r, 2, f"=INDEX(Inputs!$A$10:$D$10,1,A{r})")
            ws.cell(r, 3, f"=SUM(K{a}:K{b})"); ws.cell(r, 4, f"=B{r}-C{r}")
            ws.cell(r, 5, f"=SUM(L{a}:L{b})"); ws.cell(r, 6, f"=SUM(M{a}:M{b})")
            r += 1
        ws.cell(r, 1, "Total").font = B
        for c, L in zip(range(2, 6), "BCDE"):
            ws.cell(r, c, f"=SUM({L}{s0}:{L}{r-1})").font = B
        ws.cell(r, 6, f"=F{r-1}").font = B
        tot = r
        r += 2
        ws.cell(r, 1, "Units into the period (opening stock + receipts)").font = N
        ws.cell(r, 6, f"=SUM(F{blocks[1][0]}:F{blocks[1][1]})+SUM(G5:G{blocks[4][1]})"); uin = r
        for col, w in zip("ABCDEFGHIJKLM", [8, 10, 8, 10, 12, 10, 10, 10, 10, 16, 12, 12, 10]):
            ws.column_dimensions[col].width = w
        ws.column_dimensions["A"].width = 14
        return {"sold": f"'{name}'!C{tot}", "lost": f"'{name}'!D{tot}", "waste": f"'{name}'!E{tot}",
                "closing": f"'{name}'!F{tot}", "demand": f"'{name}'!B{tot}", "uin": f"'{name}'!F{uin}",
                "receipts": f"SUM('{name}'!G5:G{blocks[4][1]})", "opening": f"SUM('{name}'!F{blocks[1][0]}:F{blocks[1][1]})"}

    fefo = ledger("FEFO_Ledger", "H"); fifo = ledger("FIFO_Ledger", "J")

    # ------------------------------------------------------------------ Accounting
    ws = wb.create_sheet("Accounting")
    ws["A1"] = "Unified commercial accounting (HYPOTHETICAL)"; ws["A1"].font = T
    ws["A2"] = ("Contribution = Revenue − COGS − Waste write-off − Disposal − Holding − Relevant logistics. "
                "Lost-sales margin and markdown revenue reduction are memo items, never deducted again.")
    ws["A2"].font = NOTE
    hdr(ws, 4, ["Line (AED unless stated)", "FIFO", "FEFO", "Definition"])
    P, C, D = "Inputs!$B$4", "Inputs!$B$5", "Inputs!$B$6"
    lines = [
     ("Units sold", fifo["sold"], fefo["sold"], "From ledger"),
     ("Units wasted", fifo["waste"], fefo["waste"], "From ledger"),
     ("Units in closing stock", fifo["closing"], fefo["closing"], "From ledger"),
     ("Unmet demand (units)", fifo["lost"], fefo["lost"], "Demand − sold; not inventory"),
     ("Opening stock at cost", f"{fifo['opening']}*{C}", f"{fefo['opening']}*{C}", "Opening units × unit cost"),
     ("Receipts at cost (purchases received)", f"{fifo['receipts']}*{C}", f"{fefo['receipts']}*{C}", "Received units × unit cost (not ordered, not paid)"),
     ("Revenue", f"B5*{P}", f"C5*{P}", "Units sold × price paid"),
     ("COGS", f"B5*{C}", f"C5*{C}", "Units sold × unit cost — expensed at sale"),
     ("Waste write-off", f"B6*{C}", f"C6*{C}", "Units wasted × unit cost — expensed at expiry, once"),
     ("Disposal cost", f"B6*{D}", f"C6*{D}", "Units wasted × disposal cost"),
     ("Closing stock at cost", f"B7*{C}", f"C7*{C}", "Balance sheet; carried forward, not a cost"),
     ("Contribution after waste", "B11-B12-B13-B14", "C11-C12-C13-C14", "Holding and logistics are zero in this example"),
     ("Memo: lost-sales margin (opportunity)", f"B8*({P}-{C})", f"C8*({P}-{C})", "Reported separately; never booked"),
     ("Identity check: opening + receipts = COGS + write-off + closing", "ROUND(B9+B10-(B12+B13+B15),6)=0", "ROUND(C9+C10-(C12+C13+C15),6)=0", "Must be TRUE"),
    ]
    for i, (lab, f1, f2, dfn) in enumerate(lines, 5):
        ws.cell(i, 1, lab).font = N; ws.cell(i, 2, "=" + f1); ws.cell(i, 3, "=" + f2); ws.cell(i, 4, dfn).font = NOTE
        for c in (2, 3):
            ws.cell(i, c).number_format = "General" if i == 18 else ('#,##0.00;(#,##0.00);"-"' if i >= 9 else '#,##0')
    ws["A21"] = "Double-count demonstration (report Section 16 cost function, as originally written)"; ws["A21"].font = B
    ws["A22"] = "Cost = c·q (purchases) + w·W with w = purchase cost + disposal. The purchase cost of wasted units is charged twice."
    ws["A22"].font = NOTE
    hdr(ws, 23, ["Line", "FIFO", "FEFO", "Note"])
    ws["A24"] = "Original: c·(opening + receipts) + w·W (holding and lost-sales terms set to 0)"
    ws["B24"] = f"=B9+B10+B6*({C}+{D})"; ws["C24"] = f"=C9+C10+C6*({C}+{D})"
    ws["A25"] = "Corrected: cost of goods used = COGS + write-off + disposal"
    ws["B25"] = "=B12+B13+B14"; ws["C25"] = "=C12+C13+C14"
    ws["A26"] = "Over-statement (original − corrected − closing stock at cost)"
    ws["B26"] = "=B24-B25-B15"; ws["C26"] = "=C24-C25-C15"
    ws["D26"] = "Equals waste units × unit cost: the double-counted amount"
    for r in (24, 25, 26):
        for c in (2, 3):
            ws.cell(r, c).number_format = '#,##0.00;(#,##0.00);"-"'
    ws.column_dimensions["A"].width = 62; ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 12; ws.column_dimensions["D"].width = 60

    # ------------------------------------------------------------------ Newsvendor
    ws = wb.create_sheet("Newsvendor")
    ws["A1"] = "Newsvendor / critical ratio for a one-day product (HYPOTHETICAL)"; ws["A1"].font = T
    ws["A2"] = "Demand ~ Normal(μ, σ). Expected values use the standard normal loss function. Report Section 18, Case 2."
    ws["A2"].font = NOTE
    hdr(ws, 4, ["Item", "(a) No salvage", "(b) Evening markdown clears leftovers", "(c) Order from (b), markdown actually clears nothing"])
    spec = [
     ("Price p (AED)", [12, 12, 12]), ("Unit cost c (AED)", [5, 5, 5]),
     ("Salvage value of a leftover (AED)", [0, 3, 0]), ("Disposal cost of a leftover (AED)", [0.5, 0, 0.5]),
     ("Mean demand μ", [100, 100, 100]), ("Std dev σ", [20, 20, 20]),
    ]
    for i, (lab, vals) in enumerate(spec, 5):
        ws.cell(i, 1, lab).font = N
        for j, v in enumerate(vals):
            inp(ws.cell(i, 2 + j), v)
    ws["D3"] = "Column (c) evaluates the quantity chosen in (b) under (a)'s economics."; ws["D3"].font = NOTE
    calc = [
     ("Underage cost cu = p − c", "={c}5-{c}6"),
     ("Overage cost co = c − salvage + disposal", "={c}6-{c}7+{c}8"),
     ("Critical ratio cu/(cu+co)", "={c}11/({c}11+{c}12)"),
     ("z = NORMSINV(CR)", "=NORMSINV({c}13)"),
     ("Optimal order Q* (rounded)", "=ROUND({c}9+{c}14*{c}10,0)"),
    ]
    for i, (lab, f) in enumerate(calc, 11):
        ws.cell(i, 1, lab).font = N
        for j, c in enumerate("BCD"):
            ws.cell(i, 2 + j, f.format(c=c))
    ws["D15"] = "=C15"  # (c) uses the order from (b)
    ws["A16"] = "z at Q"; ws["A17"] = "Expected leftover"; ws["A18"] = "Expected sales"; ws["A19"] = "Expected shortfall"
    ws["A20"] = "Fill rate (expected sales / μ)"; ws["A21"] = "Expected profit (AED/day)"
    for c in "BCD":
        ws[f"{c}16"] = f"=({c}15-{c}9)/{c}10"
        ws[f"{c}17"] = f"=({c}15-{c}9)*NORMSDIST({c}16)+{c}10*NORMDIST({c}16,0,1,FALSE)"
        ws[f"{c}18"] = f"={c}15-{c}17"; ws[f"{c}19"] = f"={c}9-{c}18"; ws[f"{c}20"] = f"={c}18/{c}9"
        ws[f"{c}21"] = f"={c}5*{c}18-{c}6*{c}15+{c}7*{c}17-{c}8*{c}17"
    ws["A23"] = "Cost of the optimistic salvage assumption (AED/day): (a) profit − (c) profit"; ws["B23"] = "=B21-D21"
    for r in range(11, 24):
        for c in "BCD":
            ws[f"{c}{r}"].number_format = "0.000" if r in (13, 14, 16) else ("0.0%" if r == 20 else "#,##0.00")
    ws.column_dimensions["A"].width = 46
    for c in "BCD": ws.column_dimensions[c].width = 26

    # ------------------------------------------------------------------ Order decision
    ws = wb.create_sheet("Order_Decision")
    ws["A1"] = "Replenishment decision: baseline vs two perishable challengers (HYPOTHETICAL)"; ws["A1"].font = T
    ws["A2"] = ("End of day t. Daily review (R=1), lead time L=2 (order arrives start of day t+2). Demand ~ Normal(μ, σ), i.i.d. "
                "Service parameter is a CYCLE-SERVICE quantile, not a fill-rate target; the simulator calibrates it to achieved fill rate.")
    ws["A2"].font = NOTE
    spec = [
     ("Mean daily demand μ", 40), ("Daily demand std dev σ", 12), ("Review period R (days)", 1), ("Lead time L (days)", 2),
     ("Cycle-service quantile target", 0.95), ("On hand: units whose last sellable day is t+1", 60),
     ("On hand: units with 4 days of life left", 30), ("Pipeline arriving start of t+1", 40),
     ("Case pack (units)", 12), ("Remaining shelf life of the NEW lot at receipt (days)", 3),
    ]
    for i, (lab, v) in enumerate(spec, 4):
        ws.cell(i, 1, lab).font = N; inp(ws.cell(i, 2), v)
    ws["C13"] = "Try 2: the freshness cap then binds."; ws["C13"].font = NOTE
    rows = [
     ("Order-up-to level S = μ(R+L) + z·σ·√(R+L), rounded up", "=ROUNDUP(B4*(B6+B7)+NORMSINV(B8)*B5*SQRT(B6+B7),0)"),
     ("Inventory position IP = on hand + pipeline", "=B9+B10+B11"),
     ("P0 baseline order q = max(0, S − IP)", "=MAX(0,B15-B16)"),
     ("Expected outdating tomorrow E[(old − D)+] (FEFO issues old units first)", "=(B9-B4)*NORMSDIST((B9-B4)/B5)+B5*NORMDIST((B9-B4)/B5,0,1,FALSE)"),
     ("P2a outdating-adjusted order q = max(0, S − IP + Ŵ)", "=MAX(0,B15-B16+B18)"),
     ("Expected stock ahead of the new lot at its arrival (deterministic approx.)", "=MAX(0,B10+B11+MAX(0,B9-B4)-B18-MAX(0,B4-B9))"),
     ("Expected demand during the new lot's sellable life", "=B4*B13"),
     ("Freshness cap = demand in new lot's life − stock ahead of it", "=MAX(0,B21-B20)"),
     ("P2b freshness-constrained order q = min(P2a, cap)", "=MIN(B19,B22)"),
     ("P0 order after case-pack rounding (up)", "=CEILING(B17,B12)"),
     ("P2a order after case-pack rounding (up)", "=CEILING(B19,B12)"),
     ("Rev02 naive P2b round-up (SUPERSEDED by R-CP below; kept for comparison)", "=CEILING(B23,B12)"),
     ("Naive round-up breaches cap?", "=B26>B22"),
    ]
    for i, (lab, f) in enumerate(rows, 15):
        ws.cell(i, 1, lab).font = N; ws.cell(i, 2, f); ws.cell(i, 2).number_format = "#,##0.00"
    ws["B27"].number_format = "General"
    # ---- R-CP rule (frozen in the validation package, section 3)
    for r_, (lab, v, note) in zip((31, 32, 33), [
        ("Minimum order quantity (units)", 0, "ASSUMED. Try 24 with shelf life 2: MOQ then conflicts with the cap."),
        ("Cap tolerance tau (fraction of one case pack)", 0.5, "Frozen 0.5: equivalent to round-to-nearest pack when the cap binds."),
        ("Cover floor (multiple of mean daily demand)", 1.0, "ASSUMED. Override the cap only if projected stock at arrival is below this cover."),
    ]):
        ws.cell(r_, 1, lab).font = N; inp(ws.cell(r_, 2), v, note)
    rcp = [
     (34, "Minimum packs m = max(1, ceil(MOQ / case pack)) if MOQ > 0", "=IF(B31>0,MAX(1,CEILING(B31/B12,1)),1)"),
     (35, "P2b q_hi: smallest feasible quantity >= q_raw", "=IF(B23<=0,0,MAX(B34,CEILING(B23/B12,1))*B12)"),
     (36, "P2b q_lo: largest feasible quantity <= q_raw (0 if below MOQ)", "=IF(FLOOR(B23/B12,1)>=B34,FLOOR(B23/B12,1)*B12,0)"),
     (37, "Cover gap at arrival?", "=B20<B33*B4"),
     (38, "P2b final order (R-CP)", "=IF(B23<=0,0,IF(B35<=B22+B32*B12,B35,IF(B36>0,B36,IF(B37,B35,0))))"),
     (39, "R-CP reason code", '=IF(B23<=0,"NO_NEED",IF(B35<=B22,"WITHIN_CAP",IF(B35<=B22+B32*B12,"WITHIN_CAP_TOLERANCE",IF(B36>0,"ROUNDED_DOWN_BY_CAP",IF(B37,"CAP_OVERRIDE_FOR_AVAILABILITY","DEFERRED_BY_CAP")))))'),
     (40, "P0 final order (R-CP, uncapped: round up to feasible)", "=IF(B17<=0,0,MAX(B34,CEILING(B17/B12,1))*B12)"),
     (41, "P2a final order (R-CP, uncapped: round up to feasible)", "=IF(B19<=0,0,MAX(B34,CEILING(B19/B12,1))*B12)"),
    ]
    for r_, lab, f in rcp:
        ws.cell(r_, 1, lab).font = B if "final" in lab else N
        ws.cell(r_, 2, f); ws.cell(r_, 2).number_format = "General" if r_ in (37, 39) else "#,##0.00"
    ws["A30"] = "Frozen order-rounding rule R-CP (case pack, MOQ and freshness cap)"; ws["A30"].font = B
    ws["A43"] = ("R-CP: uncapped policies (P0, P1, P2a) round up to the smallest feasible quantity. Capped policies (P2b, P3) take "
                 "q_hi if it overshoots the cap by at most tau case packs; otherwise q_lo if positive; otherwise order nothing, "
                 "unless projected stock at arrival is below the cover floor, in which case q_hi is ordered and logged as "
                 "CAP_OVERRIDE_FOR_AVAILABILITY. Override units are attributed to 'MOQ / case-pack' in Waste Anatomy.")
    ws["A43"].font = NOTE; ws["A43"].alignment = Alignment(wrap_text=True)
    ws["A29"] = ("Reading: P2a can order MORE than P0 (doomed units are not real availability). P2b stops P2a buying stock that "
                 "would itself expire unsold when the new lot's life is short. Neither is claimed optimal. The stock-ahead line "
                 "is a deterministic approximation (fresh 30 + pipeline 40, with old stock assumed to cover tomorrow's demand); "
                 "the simulator replaces it with a full cohort projection.")
    ws["A29"].font = NOTE; ws["A29"].alignment = Alignment(wrap_text=True)
    ws.column_dimensions["A"].width = 78; ws.column_dimensions["B"].width = 14

    # ------------------------------------------------------------------ Checks
    ws = wb.create_sheet("Checks")
    ws["A1"] = "Checks — all must be TRUE"; ws["A1"].font = T
    hdr(ws, 3, ["Check", "FIFO", "FEFO"])
    checks = [
     ("Unit conservation: units in = sold + wasted + closing", f"{fifo['uin']}={fifo['sold']}+{fifo['waste']}+{fifo['closing']}",
      f"{fefo['uin']}={fefo['sold']}+{fefo['waste']}+{fefo['closing']}"),
     ("Demand identity: demand = sold + unmet", f"{fifo['demand']}={fifo['sold']}+{fifo['lost']}",
      f"{fefo['demand']}={fefo['sold']}+{fefo['lost']}"),
     ("Cost identity holds", "AND(Accounting!B18)", "AND(Accounting!C18)"),
     ("No negative closing stock", "MIN('FIFO_Ledger'!M5:M16)>=0", "MIN('FEFO_Ledger'!M5:M16)>=0"),
     ("Priority ranks unique", "SUMPRODUCT((COUNTIF(Inputs!J14:J16,Inputs!J14:J16)>1)*1)=0",
      "SUMPRODUCT((COUNTIF(Inputs!H14:H16,Inputs!H14:H16)>1)*1)=0"),
     ("AT-01 expected result (FIFO 50/20/10; FEFO 60/0/0 with 10 closing)",
      f"AND({fifo['sold']}=50,{fifo['waste']}=20,{fifo['lost']}=10)",
      f"AND({fefo['sold']}=60,{fefo['waste']}=0,{fefo['lost']}=0,{fefo['closing']}=10)"),
    ]
    for i, (lab, a, b) in enumerate(checks, 4):
        ws.cell(i, 1, lab).font = N; ws.cell(i, 2, "=" + a); ws.cell(i, 3, "=" + b)
    ws["A11"] = "AT-01 is expected to fail if you change the inputs; the other checks must hold for any inputs."; ws["A11"].font = NOTE
    ws.column_dimensions["A"].width = 70; ws.column_dimensions["B"].width = 10; ws.column_dimensions["C"].width = 10

    for s in wb.worksheets:
        for row in s.iter_rows():
            for c in row:
                if c.font is None or c.font.name != F:
                    c.font = Font(name=F, bold=c.font.bold if c.font else False, italic=c.font.italic if c.font else False,
                                  color=c.font.color if c.font else None, size=c.font.size if c.font else 11)

    return wb
