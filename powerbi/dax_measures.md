// P28 DAX measures — paste into Power BI Desktop (Modeling > New measure).
// Assumes tables fact_orders, dim_date, dim_product, dim_channel,
// dim_customer with the relationships in powerbi/model.md.
// All money is PKR. All measures are written against fact_orders;
// dimensions only filter.

// ---- KPI cards ----
Total Revenue = SUM(fact_orders[line_total_pkr])

Total Orders = DISTINCTCOUNT(fact_orders[order_id])

Total Units = SUM(fact_orders[quantity])

Average Order Value = DIVIDE([Total Revenue], [Total Orders])

// Per calendar day in dim_date (zero-order days included), not per
// day that happened to have orders.
Orders Per Day = DIVIDE([Total Orders], COUNTROWS(dim_date))

Revenue Per Day = DIVIDE([Total Revenue], COUNTROWS(dim_date))

// ---- Trend: vs the prior 30-day period ----
// dim_date ships a real date column (order_date, Date type on import),
// so DATEADD works with no extra setup. On this SAMPLE the window is
// a single 30 days, so Prior Period Revenue is blank until a second
// month of daily files is loaded — that is the honest behaviour, and
// the measure is written now so the dashboard never needs rebuilding.
Revenue Prior Period =
    CALCULATE([Total Revenue], DATEADD(dim_date[order_date], -30, DAY))

Revenue Growth vs Prior Period % =
    DIVIDE([Total Revenue] - [Revenue Prior Period], [Revenue Prior Period])

// ---- Mix ----
Top Category Revenue =
    MAXX(
        TOPN(1, VALUES(dim_product[category]),
            CALCULATE([Total Revenue])),
        [Total Revenue]
    )

Top Product Revenue =
    MAXX(
        TOPN(1, VALUES(dim_product[product_name]),
            CALCULATE([Total Revenue])),
        [Total Revenue]
    )

// Share of the channel in the current filter context — correct on
// every row of a by-channel table, whatever the channels are called.
Channel Share % =
    DIVIDE(
        [Total Revenue],
        CALCULATE([Total Revenue], ALL(dim_channel[channel]))
    )

// SAMPLE channel names: on a client's data, edit the two literals
// below to their non-store channels (or delete the measure).
Online + WhatsApp Share % =
    DIVIDE(
        CALCULATE([Total Revenue],
            dim_channel[channel] IN { "Online", "WhatsApp" }),
        [Total Revenue]
    )
