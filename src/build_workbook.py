"""Build the P28 client workbook: outputs/pipeline_dashboard_SAMPLE.xlsx.

Sheets: Cover | Orders (every loaded order, filterable) | Sales summary
(headline numbers as LIVE formulas over Orders + a daily table) |
Channel | Top products | Method. All numbers come from
src/headlines.py (the warehouse); the Summary sheet proves them a
second way with formulas, and src/checks.py recalculates the
workbook in LibreOffice and compares.

Usage:  python3 src/build_workbook.py
"""
import sqlite3
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from headlines import compute_headlines

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "pipeline.db"
OUT = ROOT / "outputs" / "pipeline_dashboard_SAMPLE.xlsx"

NAVY = "2E5A88"
LIGHT = "DCE6F1"
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color=NAVY)
H_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
HDR_FILL = PatternFill("solid", fgColor=NAVY)
MONEY = '"PKR" #,##0.00'
MONEY0 = '"PKR" #,##0'
PCT = '0.00%'
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = H_FONT
        cell.fill = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)
        cell.border = BOX


def money(cell, fmt=MONEY):
    cell.number_format = fmt


def main():
    if not DB.exists():
        print(f"FAIL: warehouse not found: {DB} — run "
              "python3 src/run_pipeline.py --rebuild first", file=sys.stderr)
        return 1
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        h = compute_headlines(conn)
        rows = conn.execute(
            "SELECT order_id, order_date, customer_id, product_id, "
            "product_name, category, channel, quantity, unit_price_pkr, "
            "discount_pct, line_total_pkr "
            "FROM silver_orders ORDER BY order_date, order_id").fetchall()
    except sqlite3.Error as e:
        print(f"FAIL: cannot read warehouse {DB} ({e}) — run "
              "python3 src/run_pipeline.py --rebuild first", file=sys.stderr)
        return 1
    finally:
        conn.close()
    if not rows:
        print("FAIL: warehouse has no loaded orders", file=sys.stderr)
        return 1
    n = len(rows)
    last = n + 1  # last data row on Orders (header is row 1)

    wb = Workbook()

    # ---------- Cover ----------
    ws = wb.active
    ws.title = "Cover"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToPage = True
    ws["A1"] = "Automated Pipeline + Power BI Dashboard Pack"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "Your daily sales files, loaded themselves — and the dashboard updates itself."
    ws["A2"].font = Font(name="Calibri", size=12, italic=True)
    ws["A3"] = (f"SAMPLE delivery — {h['days_loaded']} daily sales files "
                f"({h['date_min']} to {h['date_max']}), {h['orders']:,} orders, "
                f"{h['categories']} categories, {h['channels']} channels, PKR. "
                "Every morning the pipeline loads the new file into a star "
                "schema that feeds the Power BI dashboard, so the dashboard "
                "updates itself from the shop's own files. "
                f"{h['quarantined']} dirty rows were quarantined, never loaded.")
    ws["A3"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells("A3:F3")
    ws.row_dimensions[3].height = 45
    ws["A5"] = "Headline numbers (live — change the Orders sheet and these move)"
    ws["A5"].font = Font(name="Calibri", size=11, bold=True)
    cover_rows = [
        ("Orders loaded", "='Sales summary'!B3"),
        ("Revenue (PKR)", "='Sales summary'!B4"),
        ("Average order value (PKR)", "='Sales summary'!B5"),
        ("Units sold", "='Sales summary'!B6"),
        ("Days with orders", "='Sales summary'!B7"),
        ("Orders per day", "='Sales summary'!B8"),
        ("Customers", "='Sales summary'!B10"),
        ("Best day revenue (PKR)", "='Sales summary'!B12"),
    ]
    for i, (label, formula) in enumerate(cover_rows):
        r = 6 + i
        ws.cell(row=r, column=1, value=label)
        c = ws.cell(row=r, column=2, value=formula)
        if "Revenue" in label or "value" in label:
            money(c)
        if label == "Orders per day":
            c.number_format = '0.00'
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 20
    ws["A15"] = ("How to use this file: Orders holds every loaded order "
                 "(filter it). Sales summary proves the headline numbers with "
                 "formulas and carries the daily table. Channel / Top products "
                 "hold the analysis. Method explains the pipeline, the "
                 "quarantine and what the pack cannot say.")
    ws["A15"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells("A15:F15")
    ws.row_dimensions[15].height = 45

    # ---------- Orders ----------
    od = wb.create_sheet("Orders")
    headers = ["Order ID", "Order date", "Customer ID", "Product ID",
               "Product", "Category", "Channel", "Quantity",
               "Unit price (PKR)", "Discount (%)", "Line total (PKR)"]
    od.append(headers)
    style_header(od, 1, len(headers))
    for r in rows:
        od.append(list(r))
    for row in od.iter_rows(min_row=2, max_row=last, min_col=9, max_col=9):
        for c in row:
            money(c)
    for row in od.iter_rows(min_row=2, max_row=last, min_col=11, max_col=11):
        for c in row:
            money(c)
    widths = [18, 12, 12, 11, 26, 15, 11, 9, 16, 11, 16]
    for i, w in enumerate(widths, start=1):
        od.column_dimensions[get_column_letter(i)].width = w
    od.freeze_panes = "A2"
    od.auto_filter.ref = f"A1:K{last}"
    od.sheet_properties.pageSetUpPr.fitToPage = True
    od.page_setup.orientation = "landscape"
    od.page_setup.fitToWidth = 1

    # ---------- Sales summary (all formulas over Orders) ----------
    sm = wb.create_sheet("Sales summary")
    sm["A1"] = "Headline numbers — every value below is a formula over the Orders sheet"
    sm["A1"].font = Font(name="Calibri", size=11, bold=True)
    sm.merge_cells("A1:B1")
    OID = f"Orders!A2:A{last}"
    DATE = f"Orders!B2:B{last}"
    CUST = f"Orders!C2:C{last}"
    PROD = f"Orders!D2:D{last}"
    CAT = f"Orders!F2:F{last}"
    CHAN = f"Orders!G2:G{last}"
    QTY = f"Orders!H2:H{last}"
    TOTAL = f"Orders!K2:K{last}"
    distinct = (lambda rng:
                f'=SUMPRODUCT(({rng}<>"")/COUNTIF({rng},{rng}&""))')
    # Daily-table position depends on how many metric rows there are
    # (one share row per channel in the data), so compute it first:
    # best/worst formulas must point at the real daily range, never at
    # the sample's 30 rows.
    n_metrics = 11 + len(h["sales_by_channel"]) + 2
    daily_title = 3 + n_metrics + 1
    daily_header = daily_title + 1
    daily_first = daily_header + 1
    daily_last = daily_first + len(h["sales_by_day"]) - 1
    most_orders_cat = max(h["sales_by_category"], key=lambda c: c["orders"])
    metrics = [
        ("Orders loaded", f"=ROWS({OID})", '0'),
        ("Revenue (PKR)", f"=SUM({TOTAL})", MONEY),
        ("Average order value (PKR)", "=B4/B3", MONEY),
        ("Units sold", f"=SUM({QTY})", '0'),
        ("Days with orders", distinct(DATE), '0'),
        ("Orders per day", "=B3/B7", '0.00'),
        ("Revenue per day (PKR)", "=B4/B7", MONEY),
        ("Customers", distinct(CUST), '0'),
        ("Products", distinct(PROD), '0'),
        ("Best day revenue (PKR)", f"=MAX(D{daily_first}:D{daily_last})", MONEY),
        ("Worst day revenue (PKR)", f"=MIN(D{daily_first}:D{daily_last})", MONEY),
    ]
    for chn in h["sales_by_channel"]:
        name = chn["channel"].replace('"', '""')
        metrics.append((f"{chn['channel']} revenue share",
                        f'=SUMIF({CHAN},"{name}",{TOTAL})/B4', PCT))
    top_cat = h["top_category"]["category"].replace('"', '""')
    metrics.append((f"{h['top_category']['category']} revenue share",
                    f'=SUMIF({CAT},"{top_cat}",{TOTAL})/B4', PCT))
    moc = most_orders_cat["category"].replace('"', '""')
    metrics.append((f"{most_orders_cat['category']} orders",
                    f'=COUNTIF({CAT},"{moc}")', '0'))
    sm.append(["Metric", "Value"])
    style_header(sm, 2, 2)
    for label, formula, fmt in metrics:
        sm.append([label, formula])
        if fmt:
            sm.cell(row=sm.max_row, column=2).number_format = fmt
    # Daily table below the metrics, wherever they end.
    sm.cell(row=daily_title, column=1,
            value="Daily sales (formulas over Orders — one row per day with orders)")
    sm.cell(row=daily_title, column=1).font = Font(name="Calibri", size=11, bold=True)
    sm.merge_cells(start_row=daily_title, start_column=1,
                   end_row=daily_title, end_column=5)
    sm.cell(row=daily_header, column=1, value="Date")
    for col, label in enumerate(
            ["Orders", "Units", "Revenue (PKR)", "Avg order value (PKR)"], start=2):
        sm.cell(row=daily_header, column=col, value=label)
    style_header(sm, daily_header, 5)
    for d in h["sales_by_day"]:
        r = sm.max_row + 1
        sm.cell(row=r, column=1, value=d["order_date"])
        sm.cell(row=r, column=2, value=f'=COUNTIF({DATE},A{r})')
        sm.cell(row=r, column=3, value=f'=SUMIF({DATE},A{r},{QTY})')
        sm.cell(row=r, column=4, value=f'=SUMIF({DATE},A{r},{TOTAL})')
        sm.cell(row=r, column=5, value=f'=IF(B{r}=0,0,D{r}/B{r})')
        sm.cell(row=r, column=4).number_format = MONEY
        sm.cell(row=r, column=5).number_format = MONEY
    total_row = sm.max_row + 1
    sm.cell(row=total_row, column=1, value="TOTAL")
    sm.cell(row=total_row, column=2,
            value=f"=SUM(B{daily_first}:B{total_row - 1})")
    sm.cell(row=total_row, column=3,
            value=f"=SUM(C{daily_first}:C{total_row - 1})")
    sm.cell(row=total_row, column=4,
            value=f"=SUM(D{daily_first}:D{total_row - 1})")
    sm.cell(row=total_row, column=4).number_format = MONEY
    sm.cell(row=total_row, column=5, value=f"=D{total_row}/B{total_row}")
    sm.cell(row=total_row, column=5).number_format = MONEY
    for col in range(1, 6):
        sm.cell(row=total_row, column=col).font = Font(bold=True)
    sm.cell(row=total_row + 2, column=1,
            value="Best day").font = Font(bold=True)
    sm.cell(row=total_row + 2, column=2,
            value=f"=INDEX(A{daily_first}:A{daily_last},"
                  f"MATCH(MAX(D{daily_first}:D{daily_last}),"
                  f"D{daily_first}:D{daily_last},0))")
    sm.cell(row=total_row + 3, column=1,
            value="Worst day").font = Font(bold=True)
    sm.cell(row=total_row + 3, column=2,
            value=f"=INDEX(A{daily_first}:A{daily_last},"
                  f"MATCH(MIN(D{daily_first}:D{daily_last}),"
                  f"D{daily_first}:D{daily_last},0))")
    sm.column_dimensions["A"].width = 34
    sm.column_dimensions["B"].width = 20
    sm.column_dimensions["C"].width = 14
    sm.column_dimensions["D"].width = 20
    sm.column_dimensions["E"].width = 22

    # ---------- Channel ----------
    ch = wb.create_sheet("Channel")
    ch.append(["Channel", "Orders", "Revenue (PKR)", "Share"])
    style_header(ch, 1, 4)
    for c in h["sales_by_channel"]:
        r = ch.max_row + 1
        ch.cell(row=r, column=1, value=c["channel"])
        ch.cell(row=r, column=2, value=f'=COUNTIF({CHAN},A{r})')
        ch.cell(row=r, column=3, value=f'=SUMIF({CHAN},A{r},{TOTAL})')
        ch.cell(row=r, column=4, value=f"=IF('Sales summary'!B4=0,0,"
                                       f"C{r}/'Sales summary'!B4)")
        ch.cell(row=r, column=3).number_format = MONEY
        ch.cell(row=r, column=4).number_format = PCT
    total_row = ch.max_row + 1
    ch.cell(row=total_row, column=1, value="TOTAL")
    ch.cell(row=total_row, column=2, value=f"=SUM(B2:B{total_row - 1})")
    ch.cell(row=total_row, column=3, value=f"=SUM(C2:C{total_row - 1})")
    ch.cell(row=total_row, column=3).number_format = MONEY
    ch.cell(row=total_row, column=4, value=f"=SUM(D2:D{total_row - 1})")
    ch.cell(row=total_row, column=4).number_format = PCT
    for col in range(1, 5):
        ch.cell(row=total_row, column=col).font = Font(bold=True)
    ch.column_dimensions["A"].width = 14
    for col in "BCD":
        ch.column_dimensions[col].width = 18

    # ---------- Top products ----------
    tp = wb.create_sheet("Top products")
    tp.append(["Product ID", "Product", "Category", "Orders", "Units",
               "Revenue (PKR)"])
    style_header(tp, 1, 6)
    for p in h["top_products"]:
        r = tp.max_row + 1
        tp.cell(row=r, column=1, value=p["product_id"])
        tp.cell(row=r, column=2, value=p["product_name"])
        tp.cell(row=r, column=3, value=p["category"])
        tp.cell(row=r, column=4, value=f'=COUNTIF({PROD},A{r})')
        tp.cell(row=r, column=5, value=f'=SUMIF({PROD},A{r},{QTY})')
        tp.cell(row=r, column=6, value=f'=SUMIF({PROD},A{r},{TOTAL})')
        tp.cell(row=r, column=6).number_format = MONEY
    total_row = tp.max_row + 1
    tp.cell(row=total_row, column=1,
            value=f"TOTAL (top {len(h['top_products'])})")
    tp.cell(row=total_row, column=4, value=f"=SUM(D2:D{total_row - 1})")
    tp.cell(row=total_row, column=5, value=f"=SUM(E2:E{total_row - 1})")
    tp.cell(row=total_row, column=6, value=f"=SUM(F2:F{total_row - 1})")
    tp.cell(row=total_row, column=6).number_format = MONEY
    for col in range(1, 7):
        tp.cell(row=total_row, column=col).font = Font(bold=True)
    tp.column_dimensions["A"].width = 12
    tp.column_dimensions["B"].width = 26
    tp.column_dimensions["C"].width = 16
    for col in "DEF":
        tp.column_dimensions[col].width = 16

    # ---------- Method ----------
    md = wb.create_sheet("Method")
    md["A1"] = "Method, definitions and limits"
    md["A1"].font = Font(name="Calibri", size=11, bold=True)
    q_break = ", ".join(f"{r['reason']} {r['rows']}"
                        for r in h["quarantine_by_reason"]) or "none"
    lines = [
        f"Source: {h['days_loaded']} daily sales CSVs "
        "(sales_YYYY-MM-DD.csv), "
        f"{h['date_min']} to {h['date_max']}, one file per day from the "
        f"shop's till export. {h['raw_rows']:,} raw rows; "
        f"{h['orders']:,} loaded, {h['quarantined']} quarantined.",
        "Pipeline: each morning src/run_pipeline.py scans data/raw/daily/, "
        "loads only files it has not seen before (SHA-256 in the control "
        "table pipeline_load_log — a re-run adds 0 rows), validates every "
        "row in SQL, and rebuilds the gold star schema + marts.",
        "Validation: order_id present and first occurrence only (later "
        "copies are duplicates); a real calendar date (any date — "
        "tomorrow's file loads); quantity a whole number > 0; unit price "
        "a number > 0; discount 0–100; category and channel present (a "
        "new category or channel loads). Line totals are recomputed "
        "(quantity x price x (1 - discount)), never trusted from the file.",
        f"Quarantine: {h['quarantined']} rows rejected ({q_break}). They "
        "sit in quarantine_orders with the reason, and never reach the "
        "fact table or the dashboard.",
        f"Star schema: fact_orders (one row per order) + dim_date "
        f"({h['date_min']} to {h['date_max']}, calendar-complete) / "
        f"dim_product ({h['products']}) / dim_channel ({h['channels']}) / "
        f"dim_customer ({h['customers']}). The Power BI model reads the "
        "five marts in outputs/ — see powerbi/.",
        "Revenue is in PKR. Average order value = revenue / orders. "
        "Weekend = Friday–Sunday in this market (the shop's busy days).",
        "Limits: this is SAMPLE data — synthetic orders for a sample "
        f"retailer, not a real shop's sales. The window covers "
        f"{h['date_min']} to {h['date_max']}, so there is no year-ago "
        "comparison in the data itself; the DAX pack includes a "
        "prior-period measure that activates once a second month of "
        "files is loaded.",
        "Reproduce: pip install -r requirements.txt, then "
        "python3 src/generate_data.py, src/run_pipeline.py --rebuild, "
        "src/run_tests.py, src/headlines.py, src/build_previews.py, "
        "src/build_workbook.py, src/build_report.py, src/checks.py. "
        "The .db rebuilds from the scripts and is never committed.",
    ]
    for i, line in enumerate(lines):
        r = 3 + i
        md.cell(row=r, column=1, value=f"•  {line}")
        md.cell(row=r, column=1).alignment = Alignment(wrap_text=True, vertical="top")
        md.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
        md.row_dimensions[r].height = 30
    md.column_dimensions["A"].width = 110

    wb.save(OUT)
    print(f"wrote {OUT} ({n} orders, 6 sheets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
