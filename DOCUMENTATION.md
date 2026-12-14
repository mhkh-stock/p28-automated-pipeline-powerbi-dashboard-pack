# P28 — Automated Pipeline + Power BI Dashboard Pack: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer small retailers: take the daily sales files that land in a folder every morning, load them into a warehouse by themselves, check every row, and feed a dashboard that updates itself.

This document explains the whole project in order. It covers the problem, the data, the pipeline, the warehouse, the calculations, the checks, and the limits. Every number in this document comes from the code or the data in this repo. I checked each number before writing it.

One warning first, because it matters. This is SAMPLE data. The shop ("NoorMart"), the customers, the products, and the 2,094 orders are synthetic. I generated them in this repo with a fixed seed. They are not a real shop's sales. What is real is the method. The same daily file scan, control log, SQL validation, quarantine, star schema, and Power BI model run on a client's real daily exports. The deliverable files carry the `_SAMPLE` label for that reason.

## 1. Overview

This project turns a folder of daily sales CSV files into a checked warehouse, a Power BI dashboard model, a live Excel workbook, and a short report.

The input is one CSV file per day from the shop's till export. In this sample there are 30 files, one for each day from 25 October to 23 November 2026, holding 2,111 raw rows. The outputs are:

- A SQLite warehouse with a bronze, silver, and gold layout. Bronze holds every row exactly as exported. Silver holds the 2,094 valid orders. A quarantine table holds the 17 rejected rows with their reasons. Gold holds a star schema: one fact table and four dimension tables, plus five summary tables (marts).
- A Power BI model in `powerbi/`: the star schema, 12 DAX measures, a 4-page layout, a step-by-step build guide for the `.pbix` file, and 4 preview renders of the pages.
- An Excel workbook with 6 sheets. One sheet holds every loaded order, filterable. The headline numbers are live formulas over that sheet.
- A 2-page PDF report with the headline numbers, the channel and category findings, the top products, the quarantine, and 3 recommendations.
- Five mart CSV files, a machine-readable JSON summary, a data-quality report, and 14 data-quality tests.

The sample month holds 2,094 orders, 4,848 units, and revenue of PKR 38,573,539.50. The average order value is PKR 18,420.98. There are 240 customers, 24 products, 4 categories, and 3 channels.

The key design choice is that each daily file loads exactly once. The pipeline records the SHA-256 hash of every file it has loaded in a control table. A re-run skips files it has seen before, so a second run adds 0 rows. The owner can run it every morning without fear of double-counting yesterday.

The second design choice is that dirty rows never reach the dashboard, and they are never silently dropped either. Every row is validated in SQL. The 17 rows that fail sit in a quarantine table with the reason written next to them. The shop fixes the till export. Nobody argues about the dashboard.

The third design choice is that the headline numbers exist four ways, and the four must agree. The raw daily CSVs, the SQL warehouse, the workbook's formulas, and the report PDF all carry the same totals. `src/checks.py` recomputes the numbers from the raw files on its own, without the warehouse code, and compares all four. A mistake in any one path shows up as a failure. Section 9 explains the checks.

The tools are plain on purpose:

- Python 3.12. `openpyxl` for the workbook, `reportlab` for the PDF, and `matplotlib` for the preview renders. The versions are pinned in `requirements.txt`.
- SQL on SQLite through Python's built-in `sqlite3` module. No database server.
- Power BI Desktop on Windows builds the `.pbix` from the model, DAX, and build guide in `powerbi/`. A `.pbix` cannot be built on Linux, so the model pack is the shippable form here.

There is no server, no cloud refresh, and no paid service in this project. The pipeline is a local command the owner runs each morning. Section 12 states that limit plainly.

## 2. Business problem

A retailer who re-keys yesterday's sales into a spreadsheet every morning pays for yesterday twice. Once in staff time. Once in the mistakes that creep in while typing.

The till already exports the truth. The file lands in a folder every morning. What is missing is the part between the folder and the owner's eyes: load the new file once, check it, and put the numbers where the owner already looks.

The business question behind this project is:

> "Every morning my sales files land in a folder — can the dashboard > just update itself?"

That gave me five requirements for the build:

1. **Load each file once, and only once.** The pipeline scans the folder, loads only files it has not seen before, and records each file in a control log. Running it twice must add 0 rows the second time.
2. **Validate every row, quarantine the dirty ones.** Duplicates, impossible dates, negative quantities, and missing prices must never reach the dashboard. They must also not vanish. Each rejected row keeps its reason, so the cause can be fixed at the till.
3. **One star schema behind every visual.** A fact table at one row per order, with date, product, channel, and customer dimensions, so the Power BI pages, the workbook, and the report cannot disagree with each other.
4. **Answer the owner's morning questions.** How much did we sell, through which channels, in which categories, which products carry the month, and was yesterday a good day or a quiet one.
5. **Proof the numbers agree.** Data-quality tests and a reconciliation from the raw files to the warehouse to the workbook, so the owner can trust the dashboard without checking it by hand.

One more requirement sits under all five: tomorrow's file must load. A new date, a new category, or a new channel is normal business, not an error. The validation rules accept any real date and any non-empty category or channel. Only broken rows are quarantined.

## 3. What it delivers

The deliverables are the pipeline itself, the Power BI model pack, a live Excel workbook, and a 2-page PDF report, backed by the warehouse, five mart CSV files, a JSON summary, and a data-quality report.

An honest note on where the files live. The workbook, the PDF, the preview renders, the raw daily files, the mart CSV files, and every script are in this GitHub repo. The one file that stays out of the repo is the warehouse database, `data/processed/pipeline.db`. The `.gitignore` excludes `*.db`, because the database rebuilds from the scripts. Section 13 lists exactly what is in the repo and what is local-only.

**The pipeline** (`src/run_pipeline.py`) scans `data/raw/daily/`, loads each new daily file once, validates every row in SQL, and rebuilds the gold star schema and marts. It also exports the fact table to `data/processed/fact_orders.csv` and the five marts to CSV files in `outputs/`. With `--rebuild` it wipes the warehouse and loads every file fresh.

**The Power BI pack** (`powerbi/`) carries:

- `model.md` — the tables, the four relationships, and the star schema as a Mermaid diagram plus a rendered PNG.
- `dax_measures.md` — 12 DAX measures: Total Revenue, Total Orders, Total Units, Average Order Value, Orders Per Day, Revenue Per Day, Revenue Prior Period, Revenue Growth vs Prior Period %, Top Category Revenue, Top Product Revenue, Channel Share %, and Online + WhatsApp Share %.
- `build_guide.md` — exact steps to rebuild the `.pbix` in Power BI Desktop on Windows in about 20 minutes: import, relationships, measures, and the 4-page layout.
- `previews/` — 4 page preview renders (overview, sales by channel, top products, daily trend). These are matplotlib renders of the same data, labelled as renders. They are not Power BI screenshots.
- `model_star_schema.png` — the rendered star-schema diagram.

The 4 dashboard pages are Overview (KPI cards plus daily revenue), Sales by channel (revenue-share donut plus orders by channel), Top products (top 10 by revenue plus category mix), and Daily trend (daily orders and revenue, weekends shaded).

**The Excel workbook** (`outputs/pipeline_dashboard_SAMPLE.xlsx`, 6 sheets) carries:

- **Cover.** The title, the SAMPLE note, and 8 headline numbers. Each one is a formula pointing at the Sales summary sheet, so the cover moves when the data moves.
- **Orders.** All 2,094 loaded orders, one row each, sorted by date and order id. Columns: order id, order date, customer id, product id, product, category, channel, quantity, unit price, discount, and line total. The header row has filters and stays frozen.
- **Sales summary.** 16 headline numbers, every one a live formula over the Orders sheet, plus a daily table with one row per day (30 rows) and best-day and worst-day labels picked by formula.
- **Channel.** Orders, revenue, and share per channel, all formulas over Orders, with a TOTAL row.
- **Top products.** The top 10 products with orders, units, and revenue as formulas over Orders, with a TOTAL row.
- **Method.** Source, pipeline, validation rules, quarantine, definitions, and limits, in plain words inside the file.

**The PDF report** (`outputs/pipeline_report_SAMPLE.pdf`, 2 pages, A4) carries, in order: the client question, a headline table, sales by channel, sales by category, the top 5 products, what the pipeline caught, 3 recommendations, and a method and limits note. Every number and every product, channel, and category name in the report is computed from the warehouse. Nothing from the sample month is typed into the narrative, so the same script reports correctly on a client's files.

**The warehouse and marts.** `data/processed/fact_orders.csv` holds the gold fact table, 2,094 rows. The five mart CSV files in `outputs/` hold sales by day (30 rows), by channel (3 rows), by category (4 rows), the top 10 products (10 rows), and by month (2 rows).

**The JSON summary** (`outputs/analysis.json`) holds every headline figure in machine-readable form, including the daily, channel, category, top-product, and month tables, the quarantine breakdown, the load log, and the weekend against weekday split.

**Checks.** 14 SQL data-quality tests, all passing, recorded in `outputs/test_results.json` and `outputs/dq_report.md`. On top of those, `src/checks.py` runs 174 checks over the raw files, the warehouse, the JSON, the workbook formulas recalculated in LibreOffice, the preview renders, the PDF, the Power BI pack, and the README. All 174 pass. Section 9 lists what they cover.

**Package note.** `PACKAGE-NOTE.md` describes how I sell this as a service, with three tiers. That file is about the offer, not the build, so I only mention it here and in the file list.

What this project does not deliver is just as clear. It does not build the `.pbix` on Linux. It does not refresh itself in the cloud without anyone running a command. It does not fix the till export; it quarantines the bad rows and names the cause. Section 12 covers these limits in full.

## 4. Data

The data is 30 daily CSV files in `data/raw/daily/`, named `sales_2026-10-25.csv` through `sales_2026-11-23.csv`. They are in this repo. Together they hold 2,111 rows, exactly as the shop would drop them in the folder: one order per row, one product line per order.

The data is synthetic SAMPLE data. I generated it with `src/generate_data.py`, seed 28, deterministic: re-running the script regenerates byte-identical files. I verified that. The shop "NoorMart", the 240 customers (`CUST-0001` to `CUST-0240`), the 24 products, and the orders are invented to stand in for a small retailer's real daily till exports. Nothing here is a real shop's sales.

Each daily file has the same 10 columns:

| Column | Type | Meaning |
|---|---|---|
| `order_id` | text | Order id, unique per order (`ORD-YYYYMMDD-NNNN`) |
| `order_date` | text | Sale date (`YYYY-MM-DD`) |
| `customer_id` | text | Synthetic customer |
| `product_id` | text | Product code (`E01`–`H06`, 24 products) |
| `product_name` | text | Product name as the till prints it |
| `category` | text | Electronics / Groceries / Clothing / Home & Kitchen |
| `channel` | text | In-store / Online / WhatsApp |
| `quantity` | integer | Units in the order, 1–5 in the clean rows |
| `unit_price_pkr` | number | Price per unit in PKR, PKR 899 to PKR 84,999 |
| `discount_pct` | number | Discount applied; 0, 5, 10, or 15 in this data |

The 24 products sit in 4 categories of 6 products each: Electronics (`E01`–`E06`), Groceries (`G01`–`G06`), Clothing (`C01`–`C06`), and Home & Kitchen (`H01`–`H06`). The dearest is the Smartphone X1 at PKR 84,999. The cheapest is Green Tea 100ct at PKR 899.

The generator shapes the month on purpose, and I state the shaping plainly so nobody mistakes it for a discovery. Category weights are Groceries 35%, Electronics 25%, Clothing 22%, Home & Kitchen 18%. Channel weights are In-store 50%, Online 35%, WhatsApp 15%. Weekend days (Friday to Sunday in this market) get a higher base order count than weekdays. Grocery orders carry 1–5 units; other categories carry 1–3. Discounts come from a fixed list weighted toward 0. The findings in section 11 reflect this shaping. On a client's real files, the same pipeline reports whatever their till actually sold.

The generator also plants 17 dirty rows across the month, so the validation has real work to do:

- 6 duplicate order ids — exact copies of real orders, dropped into later daily files.
- 4 negative quantities and 2 zero quantities.
- 3 missing unit prices (blank).
- 2 impossible dates (`2026-13-40`).

All 17 land in `quarantine_orders` with their reason. None reaches the fact table. `data/README.md` documents the same dictionary and the same 17 rows.

The processed side holds two files. `data/processed/fact_orders.csv` is the gold fact table as CSV, 2,094 rows, with the recomputed `line_total_pkr` column added. `data/processed/pipeline.db` is the built SQLite warehouse. It is local-only and rebuilds from the scripts.

The grain matters, so I state it once. One raw row is one order for one product. There is no multi-line basket in this data. If a client's till exports one row per basket line, the order id repeats across lines by design, and the duplicate rule would need to change to a line-level key before their files load. Section 12 repeats this limit.

## 5. Architecture / pipeline

The pipeline has six stages: scan, load, validate, store, present, and verify. One command runs the first four. Three small builder scripts run the fifth. The checks run the sixth.

```
data/raw/daily/sales_2026-10-25.csv ... sales_2026-11-23.csv (30 files, 2,111 rows)
   ──▶ src/run_pipeline.py ──▶ bronze_orders (as exported, + source file + hash)
        (control log: SHA-256 per file — re-run skips loaded files, +0 rows)
                                                        ▼
                                           silver_orders (validated, 2,094)
                                           quarantine_orders (17, with reason)
                                                        ▼
                              dim_date / dim_product / dim_channel / dim_customer
                                              ──▶ fact_orders (2,094)
                                                        ▼
              mart_sales_by_day / _channel / _category / mart_top_products / _month
                                                        ▼
                     powerbi/ model + 12 DAX measures ──▶ .pbix (built on Windows)
                     src/build_workbook.py ──▶ pipeline_dashboard_SAMPLE.xlsx
                     src/build_report.py   ──▶ pipeline_report_SAMPLE.pdf
                     src/build_previews.py ──▶ 4 page previews + star-schema diagram
                        ▲ src/checks.py verifies all of it (incl. LibreOffice recalc)
```

**Stage 1 — preflight.** Before touching the warehouse, the pipeline checks that the 5 SQL files exist, that the daily folder exists and holds `sales_*.csv` files, and that every file carries the 10 expected columns. On an incremental run it also checks that an existing database really is a pipeline warehouse, and that no already-loaded file has changed its contents under the same name. A corrected re-export under the same name cannot be merged safely, so the run fails cleanly and tells the owner to use `--rebuild`. A failed preflight leaves the existing warehouse untouched.

**Stage 2 — load once.** Each file's SHA-256 hash is looked up in the control table `pipeline_load_log`. A hash already there means the file is skipped. A new file's rows go into `bronze_orders` exactly as exported, all text, plus the source file name and the file hash. After validation, one row is written to the control log with the file name, hash, date, rows in file, rows loaded, rows quarantined, load time, and status. In this sample the log holds 30 rows summing to 2,111 rows in, 2,094 loaded, 17 quarantined.

**Stage 3 — validate in SQL.** `sql/silver_orders.sql` runs after each new file lands in bronze. It first quarantines the rejects with their reason, then promotes the valid first occurrence of each order id to `silver_orders`. Every statement guards on the bronze row id, so re-running the SQL promotes nothing twice. Section 7 lists the exact rules.

**Stage 4 — gold rebuild.** `sql/gold_dimensions.sql`, `sql/gold_facts.sql`, and `sql/gold_marts.sql` rebuild the four dimensions, the fact table, and the five marts from silver on every run (delete plus insert). A re-run converges on the same gold tables. The pipeline then exports `fact_orders.csv` and the five mart CSV files, and prints the row count of every table.

**Stage 5 — present.** `src/headlines.py` computes every headline number once from the warehouse and writes `outputs/analysis.json`. The workbook builder, the report builder, and the preview builder all read the warehouse or that single computation. Nobody re-types a number. The Power BI model reads the same fact table and marts, so the dashboard and the workbook cannot disagree.

**Stage 6 — verify.** `src/run_tests.py` runs the 14 SQL data-quality tests and writes `outputs/test_results.json`. `src/checks.py` recomputes everything from the raw files independently and compares the warehouse, the JSON, the workbook formulas, the PDF, the Power BI pack, and the README. It also runs the pipeline a second time and proves it adds 0 rows.

The daily routine for the owner is short. Drop the new daily file into `data/raw/daily/`. Run `python3 src/run_pipeline.py`. Refresh the workbook or the dashboard. There is no scheduler in this pack; the command is the automation, and section 12 says so.

## 6. Database design

The warehouse is one SQLite file, `data/processed/pipeline.db`, built by `sql/schema.sql` and the gold SQL files. It holds 14 tables in four groups.

**Bronze and control (2 tables).**

- `bronze_orders` — every raw row exactly as exported, all 10 columns as text, plus `source_file` and `file_hash`. No primary key; the SQLite row id is the identity the silver guards use. 2,111 rows in this sample.
- `pipeline_load_log` — one row per daily file. `file_name` is the primary key and `file_hash` is unique, so the same file content cannot be recorded twice. It also stores the file's date, rows in file, rows loaded, rows quarantined, load time, and status. 30 rows here.

**Silver and quarantine (2 tables).**

- `silver_orders` — the validated orders, typed: `order_id` primary key, date, customer, product, product name, category, channel, integer quantity, real unit price, real discount, the recomputed `line_total_pkr`, and the source file. 2,094 rows.
- `quarantine_orders` — the rejected rows in their raw text form, plus `source_file`, the `bronze_rowid` they came from, and the `reason`. 17 rows.

**Gold star schema (5 tables).**

- `fact_orders` — one row per order, `order_id` primary key, with `order_date`, `customer_id`, `product_id`, `category`, `channel`, quantity, unit price, discount, and line total. 2,094 rows. Category and channel sit on the fact as well as in dimensions, because the marts and the workbook group by them directly.
- `dim_date` — one row per calendar day from the first to the last silver date, built with a recursive calendar query. Zero-order days are included, because Power BI time intelligence needs a contiguous date table. Columns: date (primary key), year, month, month name, day, weekday name, and `is_weekend`. Weekend means Friday to Sunday in this market. 30 rows here, 13 of them weekend days.
- `dim_product` — one row per product, `product_id` primary key, with product name, category, and unit price. The latest silver row per product wins, so a renamed or repriced product shows its current values. 24 rows.
- `dim_channel` — one row per channel, channel as primary key. 3 rows.
- `dim_customer` — one row per customer, `customer_id` primary key, with their order count and total spent. 240 rows.

**Gold marts (5 tables).** Pre-aggregated tables the Power BI model and the CSV exports read: `mart_sales_by_day` (30 rows), `mart_sales_by_channel` (3), `mart_sales_by_category` (4), `mart_top_products` (10), and `mart_sales_by_month` (2). Section 7 gives their formulas.

The relationships are the star: `dim_date`, `dim_product`, `dim_channel`, and `dim_customer` each join one-to-many into `fact_orders` on their key. I state one design fact plainly: the schema declares primary keys and NOT NULL columns, but no foreign keys. The join integrity is proven by test `t11` instead, which checks that every fact key exists in its dimension. Section 12 notes this.

Two more honest design notes. Dimensions are built from silver, so a product or customer with no valid orders does not appear in its dimension. And `dim_customer` carries only an id, an order count, and total spent, because the till export carries no customer name or city to store.

## 7. Transformation & analysis logic

**Validation rules.** A bronze row reaches silver only if every rule holds. The rules live in `sql/silver_orders.sql`, and the quarantine reason names the first rule that failed, in this order:

1. `duplicate_order_id` — this row is not the first occurrence of its order id in bronze. Later copies are duplicates, even exact copies of real orders.
2. `invalid_date` — the order date is missing, not a real calendar date, or not written as `YYYY-MM-DD`. Any real date passes. There is deliberately no fixed window, so tomorrow's file loads.
3. `invalid_quantity` — quantity is missing, not a whole number, or not above 0. A quantity written as `2.0` or `+2` fails this rule; the till must export whole units.
4. `missing_or_invalid_price` — unit price is missing, not a plain number, or not above 0. Prices with commas or currency symbols fail; the export must be a bare number.
5. `invalid_discount` — discount is missing, not a plain number, or outside 0–100. A blank discount is quarantined, not treated as 0.
6. `missing_key` — order id, customer id, product id, or product name is blank.
7. `missing_category_or_channel` — category or channel is blank. Any non-empty value passes, so a client's new category or channel loads instead of being quarantined as unknown.

In this sample the 17 quarantined rows split as 6 `duplicate_order_id`, 6 `invalid_quantity` (4 negative, 2 zero), 3 `missing_or_invalid_price`, and 2 `invalid_date`. No row failed the discount, key, or category rules, because the generator planted none.

One consequence of the first-occurrence rule deserves plain words. If the first copy of an order is itself dirty and a corrected copy arrives later, the corrected copy is still a duplicate. The order stays quarantined until a `--rebuild` reloads corrected files. Section 12 repeats this.

**Line totals are recomputed, never trusted.** Silver computes `line_total_pkr = ROUND(quantity × unit_price × (1 − discount / 100), 2)`. The raw file carries no line total column at all, so there is nothing to trust. Revenue everywhere is the sum of these recomputed line totals.

**Gold logic.** The fact table is silver without the product name and source file, at the same one-row-per-order grain. The marts aggregate the fact:

- By day: orders, units, revenue, and average order value per date. Only days with orders appear in this mart; the calendar completeness lives in `dim_date`.
- By channel and by category: orders, revenue, and share percent, where share is the group's revenue × 100 / total fact revenue, rounded to 2 decimals. The category mart adds units.
- Top products: revenue, orders, and units per product, ordered by revenue descending, limited to 10 rows. The product name comes from `dim_product`.
- By month: orders and revenue per `YYYY-MM` month.

**Headline logic.** `src/headlines.py` computes the numbers every consumer shares: orders, files loaded, raw rows, quarantined rows, revenue, units, average order value (revenue / orders), orders per day and revenue per day (both divided by files loaded), customers, products, categories, channels, first and last date, best and worst day by revenue, top category, channel, and product, the top 10 revenue and its share, the quarantine breakdown, the load log, and the weekend against weekday split (joined through `dim_date`, so zero-order days still count as days).

**Workbook logic.** The Sales summary, Channel, and Top products sheets are formulas over the Orders sheet: `SUM`, `COUNTIF`, `SUMIF`, `MAX`, `MIN`, and `INDEX`/`MATCH` for the best and worst day labels. Distinct counts (days with orders, customers, products) use a `SUMPRODUCT` over `COUNTIF` pattern. The daily table is one `COUNTIF`/`SUMIF` row per day. The Cover sheet points at the summary. The Orders sheet itself holds values from silver, including the line totals; the formulas prove the totals a second way.

**DAX logic.** The 12 measures in `powerbi/dax_measures.md` are written against `fact_orders`, with dimensions only filtering. Total Revenue is `SUM(fact_orders[line_total_pkr])`. Total Orders is `DISTINCTCOUNT` of order id. Average Order Value divides the two. Orders Per Day and Revenue Per Day divide by `COUNTROWS(dim_date)`, the calendar day count, so zero-order days count. Revenue Prior Period uses `DATEADD` to shift the date filter back 30 days; on this single 30-day sample it is blank, which is the honest behaviour, and it fills in once a second month of files is loaded. Channel Share % divides by the revenue with the channel filter removed, so it is correct on every row of a by-channel table whatever the channels are called. The one sample-shaped measure is Online + WhatsApp Share %, which names this sample's two non-store channels as literals; the file tells the client to edit those literals to their own channels.

**Preview logic.** `src/build_previews.py` renders the 4 pages from the marts with matplotlib. The overview bars carry a trailing 7-day moving average; the first 6 points average fewer than 7 days because the window is partial at the start. The daily trend shades weekend days from `dim_date`. The star-schema diagram is a fixed drawing of the model, regenerated with the previews.

## 8. Outputs

Every output file, and what it shows:

| Output | What it shows |
|---|---|
| `outputs/pipeline_dashboard_SAMPLE.xlsx` | The workbook: Cover (8 live headline numbers) + Orders (2,094 orders, filterable) + Sales summary (16 headline formulas + 30-row daily table) + Channel + Top products + Method |
| `outputs/pipeline_report_SAMPLE.pdf` | 2-page report: question, headline numbers, channel and category findings, top 5 products, the quarantine, 3 recommendations, method and limits |
| `outputs/analysis.json` | Every headline figure in machine-readable form, including daily, channel, category, top-product, and month tables, quarantine breakdown, load log, and weekend split |
| `outputs/mart_sales_by_day.csv` | 30 rows: date, orders, units, revenue, average order value |
| `outputs/mart_sales_by_channel.csv` | 3 rows: channel, orders, revenue, share percent |
| `outputs/mart_sales_by_category.csv` | 4 rows: category, orders, units, revenue, share percent |
| `outputs/mart_top_products.csv` | 10 rows: the top 10 products by revenue, with orders and units |
| `outputs/mart_sales_by_month.csv` | 2 rows: month, orders, revenue (October 7 days, November 23 days) |
| `outputs/dq_report.md` | The 14 test results, what they cover, and the reconciliation |
| `outputs/test_results.json` | Machine-readable test results: 14 tests, 14 passed |
| `data/processed/fact_orders.csv` | The gold fact table as CSV, 2,094 rows |
| `data/processed/pipeline.db` | The built warehouse (SQLite, local-only, rebuilds from the scripts) |
| `powerbi/model.md` | The Power BI model: tables, relationships, star-schema diagram |
| `powerbi/dax_measures.md` | The 12 DAX measures to paste into Power BI Desktop |
| `powerbi/build_guide.md` | Exact steps to rebuild the `.pbix` on Windows in about 20 minutes |
| `powerbi/previews/overview.png` | Page 1 render: daily revenue bars with 7-day moving average |
| `powerbi/previews/sales_by_channel.png` | Page 2 render: revenue-share donut by channel |
| `powerbi/previews/top_products.png` | Page 3 render: top 10 products by revenue |
| `powerbi/previews/daily_trend.png` | Page 4 render: daily orders and revenue, weekends shaded |
| `powerbi/model_star_schema.png` | Rendered star-schema diagram |

The headline numbers behind those outputs, for the sample month: 2,094 orders, 4,848 units, revenue PKR 38,573,539.50, average order value PKR 18,420.98, 69.8 orders per day, and PKR 1,285,784.65 revenue per day. Section 11 gives the full results with the evidence.

## 9. Data-quality checks

Two layers of checks guard this project. Both pass.

**Layer 1 — 14 SQL tests** in `sql/tests/`, run by `src/run_tests.py`. Each test is a query that returns its violating rows. Every test expects 0 rows. Results are written to `outputs/test_results.json` and summarised in `outputs/dq_report.md`. All 14 pass:

- **Reconciliation (t01, t10, t14).** Bronze (2,111) equals silver (2,094) plus quarantine (17); nothing lost, nothing added. Fact order count and revenue reconcile exactly to silver. The four aggregating marts reconcile to the fact table on revenue, orders, and units. The top-products mart is a top-10 slice, so it is excluded from that test on purpose.
- **Silver guards (t02–t08).** One row per order id; no NULL join keys; every quantity above 0; every unit price above 0; every discount inside 0–100; every line total equal to quantity × price × (1 − discount) to the paisa; every date a real calendar date, with no fixed window.
- **Gold (t09, t11–t13).** Fact grain is one row per order; no NULL fact keys, and every fact key exists in its dimension; `dim_date` is a contiguous calendar from the first to the last silver date, covering every fact date; no file hash was ever loaded twice, which is the idempotency control.

**Layer 2 — 174 checks** in `src/checks.py`. This layer does not trust the warehouse code. It re-implements the validation rules in Python, recomputes every headline number from the raw daily CSVs, and compares four ways: raw files, warehouse, workbook formulas, and report PDF. All 174 pass. The groups are:

- **Raw recompute (18 checks).** 30 files, 2,111 rows, 2,094 clean orders, 17 quarantined with reasons 6/6/3/2, revenue, average order value, units, customers, products, best and worst day, channel orders and revenue, Electronics share, Groceries order count, top product, and the Smartphone-to-grocery order value ratio of about 27.
- **Warehouse agreement (14 checks).** Every warehouse count and total matches the raw recompute; 30 days and 30 load-log files; silver equals fact; the daily mart sums to fact revenue; month orders October 497 and November 1,597; 13 weekend days, with Friday 30 October 2026 counted as a weekend day.
- **Idempotency (7 checks).** The pipeline runs a second time inside the checks. It must exit cleanly, skip all 30 files, and leave bronze, silver, quarantine, fact, and load-log counts unchanged.
- **JSON agreement (10 checks).** `analysis.json` matches the raw recompute on 8 headline figures, plus the weekend and weekday rows: 13 weekend days, 997 orders, PKR 17,252,753.50; 17 weekday days, 1,097 orders, PKR 21,320,786.00.
- **Test results (2 checks).** `test_results.json` says 14 of 14 passing, with no FAIL entries.
- **Workbook recalculation (31 checks).** LibreOffice recalculates the workbook headlessly. The 6 sheet names must match; Orders must hold 2,094 orders plus header, with line totals summing to revenue; all 16 Sales summary values must match the recompute; the daily table totals and best/worst day labels must match; there must be zero error values anywhere; the Cover values must match; and the source file must hold real formulas, not typed values, in the summary, cover, and daily table.
- **Preview renders (5 checks).** The 4 page previews and the star-schema diagram exist, are real PNG files, and are not empty stubs.
- **PDF report (10 checks).** The PDF exists, is exactly 2 pages, and its extracted text contains the key figures: 2,094, revenue, average order value, Smartphone X1, 50.41%, 65.04%, 17, and the best day date.
- **Power BI pack (10 checks).** Exactly 12 DAX measures, with the 7 named key measures present; the model file carries the Mermaid star diagram; the build guide covers import, relationships, and measures.
- **File inventory and hygiene (38 checks).** Every expected file exists, including the 5 mart CSVs; the tests folder holds 14 SQL files; the raw folder holds 30 daily CSVs; `.gitignore` excludes `*.db`; the database exists locally; `requirements.txt` pins all four packages.
- **Regression guards (8 checks).** Nothing sample-shaped is hardcoded where a client's data would break: silver has no fixed date window and accepts new categories and channels; `dim_date` is a recursive calendar naming all 12 months; tests t08 and t12 carry no sample window; the workbook builder hardcodes no sample rows or groups; the donut wedges are not mislabelled; the report prose follows the data with no fixed indexes; the DAX per-day measures use the calendar `dim_date`.
- **README agreement (21 checks).** The README contains the verified figures, so the front page cannot drift from the data.

One requirement is stated plainly. `src/checks.py` needs LibreOffice (`soffice`), `pdfinfo`, and `pdftotext` on PATH, plus the built database, workbook, PDF, and JSON files. If any are missing, the preflight reports clean failures and stops instead of crashing. Everything before that last step runs on Python and SQLite alone.

## 10. How to run

From a fresh clone, five steps rebuild everything. Python 3.12 is the target version.

1. Install the pinned packages: `pip install -r requirements.txt` (openpyxl 3.1.2, reportlab 5.0.1, matplotlib 3.8.4, pandas 2.1.4).
2. Build the warehouse: `python3 src/run_pipeline.py --rebuild`. This loads all 30 daily files into `data/processed/pipeline.db`, exports `fact_orders.csv`, and writes the five mart CSV files. Expect bronze 2,111, silver 2,094, quarantine 17, fact 2,094. (The SAMPLE daily files are already in the repo. `python3 src/generate_data.py` regenerates them byte-identically, but it first deletes every `sales_*.csv` in the folder, so never run it over a client's real files.)
3. Run the tests and headlines: `python3 src/run_tests.py` (expect 14/14 passing), then `python3 src/headlines.py` (writes `outputs/analysis.json`).
4. Build the deliverables: `python3 src/build_previews.py`, then `python3 src/build_workbook.py`, then `python3 src/build_report.py` (the 2-page PDF plus `dq_report.md`).
5. Verify: `python3 src/checks.py` (expect 174/174 passing). This step also recalculates the workbook in LibreOffice, so `soffice`, `pdfinfo`, and `pdftotext` must be on PATH. Everything before it runs on Python and SQLite alone.

Every morning after that, the routine is one command. Drop the new daily file into `data/raw/daily/` and run `python3 src/run_pipeline.py` with no `--rebuild`. It loads only the new file, skips the ones already loaded, and rebuilds gold. Then rebuild the workbook and report, or refresh Power BI from the warehouse.

For the `.pbix`, follow `powerbi/build_guide.md` in Power BI Desktop on Windows: import `fact_orders.csv` and the mart CSVs, export or derive the four dimensions, set the four relationships, paste the 12 DAX measures, and lay out the 4 pages. The guide gives the exact clicks and the numbers to check before calling it done.

To run this on a client's real files, replace the SAMPLE daily files with their exports in the same 10-column shape, run the pipeline with `--rebuild`, and rebuild the deliverables. The validation accepts their new dates, categories, and channels. Two sample-shaped things need their eyes: the Online + WhatsApp Share % DAX measure names this sample's channels, and `src/checks.py` pins this sample's numbers, so its expected values must be updated to the client's month before it can pass on their data. Section 12 explains both.

## 11. Results

All figures below are for the SAMPLE month, 25 October to 23 November 2026. I recomputed each one from the raw daily files before writing it, and the warehouse, workbook formulas, and report agree with the recompute.

**The month.** 30 daily files, 2,111 raw rows, 2,094 orders loaded, 17 rows quarantined. Revenue PKR 38,573,539.50 on 4,848 units. Average order value PKR 18,420.98. That is 69.8 orders per day and PKR 1,285,784.65 revenue per day. There are 240 customers, 24 products, 4 categories, and 3 channels. Every one of the 240 sample customers placed at least one valid order.

**Best and worst day.** The best day is 20 November 2026: PKR 1,962,402.65 on 76 orders. The worst day is 30 October 2026: PKR 838,444.90 on 78 orders. The worst day actually had more orders than the best day. Revenue here is driven by what sold, not only by how many orders landed. One phone sale moves a day more than a basket of groceries.

**Sales by channel.**

| Channel | Orders | Revenue | Share |
|---|---|---|---|
| In-store | 1,036 | PKR 19,445,092.50 | 50.41% |
| Online | 734 | PKR 12,876,026.90 | 33.38% |
| WhatsApp | 324 | PKR 6,252,420.10 | 16.21% |
| **TOTAL** | **2,094** | **PKR 38,573,539.50** | **100.00%** |

In-store is still the shop: 1,036 orders and 50.41% of revenue. But Online is already a third of the money at 33.38%, and WhatsApp orders (324) are real sales, not enquiries. Together the two non-store channels are 49.59% of revenue. The dashboard now counts them, so the owner stops guessing how much the chat channel is worth.

**Sales by category.**

| Category | Orders | Units | Revenue | Share |
|---|---|---|---|---|
| Electronics | 500 | 978 | PKR 25,086,924.30 | 65.04% |
| Home & Kitchen | 381 | 782 | PKR 5,815,218.40 | 15.08% |
| Groceries | 736 | 2,150 | PKR 4,411,786.75 | 11.44% |
| Clothing | 477 | 938 | PKR 3,259,610.05 | 8.45% |
| **TOTAL** | **2,094** | **4,848** | **PKR 38,573,539.50** | **100.00%** |

Electronics is 65.04% of revenue on only 500 orders. One Smartphone X1 order is worth about 27 grocery orders, comparing average order values. Groceries bring the most orders (736) and the most units (2,150) at the lowest ticket: the footfall category, not the money category. The dashboard keeps both facts in front of the owner at once, instead of letting the busiest shelf look like the most profitable one.

**Top products.** The top product alone, Smartphone X1, is PKR 15,104,322.30 on 93 orders and 189 units. That is 39.16% of the whole month's revenue from one product. LED TV 32 inch follows at PKR 6,854,040.60 on 89 orders. Then Water Dispenser (PKR 2,075,111.65, 71 orders), Dinner Set 24pc (PKR 1,268,052.45, 52 orders), and Non-stick Cookware Set (PKR 1,248,161.30, 67 orders). The top 10 products together are PKR 31,683,020.45, which is 82.14% of the month's revenue. Stock the top 10 first; a stock-out there costs more than anywhere else in the shop.

**Sales by month.** October holds 7 days of the window: 497 orders, PKR 8,598,627.95. November holds 23 days: 1,597 orders, PKR 29,974,911.55. The split is a calendar artefact of where the 30-day window falls, not a trend. The daily table is the honest view, and the prior-period DAX measure stays blank until a second full month of files is loaded.

**Weekends against weekdays.** Weekend means Friday to Sunday in this market. The 13 weekend days carried 997 orders and PKR 17,252,753.50, which is 76.7 orders per day. The 17 weekdays carried 1,097 orders and PKR 21,320,786.00, which is 64.5 orders per day. Weekends run hotter, which is why the daily-trend page shades them: the owner can see at a glance whether a quiet Monday is a problem or just a Monday. I state the shaping again: the generator gave weekend days a higher base order count, so this gap is built into the sample. On real files the same split measures the shop's true week.

**What the pipeline caught.** 17 of 2,111 raw rows never reached the dashboard: 6 duplicate order ids, 6 invalid quantities (4 negative, 2 zero), 3 missing prices, and 2 impossible dates. That is 0.81% of rows. Without the quarantine, the 6 duplicates would have double-counted real orders. Every quarantined row sits in `quarantine_orders` with its reason.

**The three recommendations** in the report follow from these numbers. Protect the top 10 products with a stock alert, because they carry 82.14% of revenue. Grow Online and WhatsApp on purpose, because they are already 49.59% of revenue combined and now measured every morning. Fix the till export, not the dashboard, because every quarantined row is a till-export problem and fixing the export empties the quarantine itself.

**Proof.** 14 of 14 data-quality tests pass. All 174 checks in `src/checks.py` pass, including a LibreOffice recalculation of the workbook with zero error values and a second pipeline run that added 0 rows. The revenue figure PKR 38,573,539.50 is the same in the raw recompute, silver, fact, the four aggregating marts, the workbook formulas, and the report.

## 12. Limitations

I state the limits plainly, including the ones I found while checking my own work.

**The data is synthetic.** NoorMart does not exist. The category weights, channel weights, weekend uplift, prices, and discounts are generator choices, so the findings describe the sample's shaping as much as any shop. The method is the deliverable. The numbers prove the pipeline works; they say nothing about a real market.

**There is no `.pbix` in this repo, and the DAX is untested in Power BI.** A `.pbix` needs Windows Power BI Desktop to build. I ship the model, the 12 measures, the build guide, and labelled preview renders instead. I have not run the measures inside Power BI itself, so the first build on Windows is also their first live test. The build guide ends with the exact KPI values to check, which is how a wrong relationship or measure shows itself.

**Nothing runs by itself.** "Updates itself" means one command each morning, not a scheduled cloud refresh. There is no scheduler, no Power BI Service refresh, and no alerting in this pack. A scheduled cloud refresh is a different job.

**One row must be one order.** The duplicate rule treats a repeated order id as an error. If a client's till exports one row per basket line, with the order id repeated across lines, those lines would be quarantined as duplicates. Their export must be one row per order, or the key must change to a line-level id first.

**A corrected row cannot heal itself.** The first occurrence of an order id wins, even when that first copy is itself quarantined for another reason. A corrected copy arriving later is quarantined as a duplicate. The fix is a `--rebuild` over corrected files. The same applies to a corrected file under the same name: the pipeline refuses it and asks for `--rebuild`, by design, because merging it safely is not possible.

**The checks pin this sample.** `src/checks.py` hardcodes the sample's counts and totals (2,111 rows, 2,094 orders, the channel split, the best day, and more). On a client's files the pipeline, workbook, and report rebuild correctly, but the pinned checks fail until the expected values are updated to the client's month. The 14 SQL tests carry no sample numbers and pass on any clean load. The checks also need the warehouse, workbook, and PDF already built, plus LibreOffice and poppler tools on PATH; without them the preflight fails cleanly and nothing else runs.

**Per-day numbers have three denominators.** Headlines divide by files loaded. The workbook divides by days with orders. The DAX measures divide by calendar days in `dim_date`. On this sample all three are 30, so they agree. If a day's file goes missing, or a day has zero orders, the three answers drift apart. The DAX calendar version is the most honest; the other two are stated here so nobody is surprised.

**Validation is strict about formats.** Quantities must be whole numbers with no sign and no decimal point. Prices and discounts must be bare numbers: no commas, no currency symbols, no negative sign. A blank discount is quarantined instead of read as 0. A till that exports `1,299` or `PKR 1299` needs its export cleaned before these rules accept it. Extra columns in a daily file are ignored, and the file name's date is trusted for the load log; the rows' own dates are what get validated and reported.

**The warehouse has no foreign keys.** Primary keys and NOT NULL are declared, but fact-to-dimension integrity is proven by test t11, not enforced by the schema. Dimensions are built from silver, so a product or customer with no valid orders never appears in its dimension. `dim_product` keeps only the latest name, category, and price per product; price history is not kept, and past revenue is not restated when a price changes, because each fact row keeps its own sold price.

**Some outputs are snapshots, not live views.** The workbook's Orders sheet holds values, and its formula ranges are fixed at build time to the loaded rows; pasting new orders into the sheet by hand does not extend them. The daily table's date labels, the channel labels, and the top-product labels are written at build time, with formulas behind them. `analysis.json`, `test_results.json`, and `dq_report.md` describe the last build, not the current folder. Rebuilding is the refresh.

**Small sample-shaped pieces remain.** The Online + WhatsApp Share % DAX measure names this sample's channels. The preview donut colours name them too, with a fallback palette for other channels. The report's method text states the counts "14 data-quality tests", "12 DAX measures", and "4 page previews" as fixed words. The top-products mart takes the top 10 by revenue with no tie-breaker, and best/worst day and top category, channel, and product picks have no tie-breaker either; an exact tie would pick whichever row the database returns first. The 7-day moving average in the overview preview uses partial windows for its first 6 points.

**`requirements.txt` pins one package nothing imports.** pandas 2.1.4 is pinned, and its comment says the previews and workbook checks use it. In the code as shipped, no script imports pandas; the pipeline is SQL plus the standard library, with openpyxl, reportlab, and matplotlib for the deliverables. Installing the pin is harmless, but the comment overstates it.

**Revenue is all this pack knows.** There is no cost, margin, profit, stock level, returns, or payment-method data in the export, so the dashboard claims none of those. There is no year-ago comparison in a single 30-day window. The prior-period measure compares against the previous 30 days, not the same calendar month last year, and it stays blank until enough files exist.

**Scale is modest by design.** Silver validation re-scans bronze after each new file, and gold rebuilds fully on every run. That is seconds at this size and fine for a small retailer's daily files. It is not built for millions of rows a day, and I do not claim it is.

## 13. File structure

Every file in the project, one line each. The database and Python cache files are local-only; everything else is in the repo.

```
README.md                  Front page: question, method, headline numbers, reproduce steps
PACKAGE-NOTE.md            How I sell this as a service: tiers, scope, honest notes
DOCUMENTATION.md           This document
LICENSE                    Copyright notice: viewing only, no reuse without permission
requirements.txt           Pinned packages: openpyxl, reportlab, matplotlib, pandas
.gitignore                 Excludes *.db, the LibreOffice recalc scratch, and __pycache__/

data/
  README.md                Data dictionary and the 17 planted dirty rows
  raw/daily/
    sales_2026-10-25.csv   Daily till export, day 1 (73 orders)
    ...                    One file per day, 30 files in all, 2,111 rows
    sales_2026-11-23.csv   Daily till export, day 30 (61 rows, 1 quarantined)
  processed/
    fact_orders.csv        Gold fact table as CSV (2,094 rows)
    pipeline.db            Built SQLite warehouse (local-only, rebuilds from scripts)

sql/
  schema.sql               Bronze, control log, silver, quarantine, gold DDL (14 tables)
  silver_orders.sql        Validation rules and quarantine, idempotent
  gold_dimensions.sql      dim_date calendar, dim_product, dim_channel, dim_customer
  gold_facts.sql           fact_orders, one row per order
  gold_marts.sql           The five marts the Power BI model reads
  tests/                   14 data-quality test queries, each expecting 0 violations
    t01_..._reconciles.sql       Bronze = silver + quarantine
    t02_..._duplicate_....sql    Silver grain: one row per order id
    t03_..._null_keys.sql        No NULL join keys in silver
    t04_..._quantity_....sql     Every silver quantity above 0
    t05_..._unit_price_....sql   Every silver unit price above 0
    t06_..._discount_range.sql   Every discount inside 0-100
    t07_..._line_total_....sql   Line totals recomputed to the paisa
    t08_..._dates_....sql        Real calendar dates, no fixed window
    t09_..._grain_....sql        Fact grain: one row per order
    t10_..._reconcile_silver.sql Fact totals reconcile to silver
    t11_..._null_keys.sql        Every fact key exists in its dimension
    t12_..._coverage_30_days.sql dim_date is a contiguous calendar
    t13_..._duplicate_hash.sql   No file hash loaded twice (idempotency)
    t14_..._reconcile_to_fact.sql Four aggregating marts reconcile to fact

src/
  generate_data.py         Generates the 30 SAMPLE daily files (seed 28, deterministic)
  run_pipeline.py          The pipeline: scan, load new files once, validate, gold
  run_tests.py             Runs the 14 SQL tests, writes test_results.json
  headlines.py             Headline numbers from the warehouse, writes analysis.json
  build_previews.py        Builds the 4 page previews and the star-schema diagram
  build_workbook.py        Builds the workbook: 6 sheets, live formulas
  build_report.py          Builds the 2-page report PDF and dq_report.md
  checks.py                Verification suite: 174 checks, incl. LibreOffice recalc

powerbi/
  model.md                 Tables, relationships, star-schema diagram (Mermaid + PNG)
  dax_measures.md          The 12 DAX measures
  build_guide.md           Exact steps to rebuild the .pbix on Windows
  model_star_schema.png    Rendered star-schema diagram
  previews/
    overview.png           Page 1 render: daily revenue with 7-day moving average
    sales_by_channel.png   Page 2 render: revenue-share donut by channel
    top_products.png       Page 3 render: top 10 products by revenue
    daily_trend.png        Page 4 render: daily orders and revenue, weekends shaded

outputs/
  pipeline_dashboard_SAMPLE.xlsx  The workbook deliverable (6 sheets)
  pipeline_report_SAMPLE.pdf      The 2-page report deliverable
  analysis.json            Headline numbers, computed once from the warehouse
  dq_report.md             Data-quality report: 14/14 tests, reconciliation
  test_results.json        Machine-readable test results (14 tests)
  mart_sales_by_day.csv    Daily mart (30 rows)
  mart_sales_by_channel.csv  Channel mart (3 rows)
  mart_sales_by_category.csv Category mart (4 rows)
  mart_top_products.csv    Top 10 products mart (10 rows)
  mart_sales_by_month.csv  Monthly mart (2 rows)
```

That is the whole project: 30 daily files in, a checked warehouse and a dashboard that updates itself out, and every number proven four ways before I call it done.
