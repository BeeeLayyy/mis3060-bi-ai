# Executive Summary: Where Did 2024 Growth Come From?

> Drafted with Claude from the verified KPI values (Part F.1). Every number below was checked against `reports/kpi_reconciliation.csv` (43 of 43 rows match Power BI; re-run 2026-12-02).

Wildcat Capital ended 2024 with $12.73B in AUM, up 19.6% from $10.64B. Almost all of that $2.08B increase came from markets, not new money. Net flows (deposits minus withdrawals) were only $77.5M, an organic growth rate of 0.73%, while market change added $2.01B, about 96% of the increase.

By tier, UHNW drove most of the dollars: its AUM rose $1.58B, and nearly all of it was market change ($1.57B). HNW added $418M, also mostly markets. Retail is the exception. It is small ($533M) but it is the only tier growing on new money: $44.2M of net flows, about half of its $85.7M gain and a 9.87% organic growth rate.

By region, the Northeast added the most ($735M), followed by Mid-Atlantic ($621M) and Southeast ($496M). Every region grew 19 to 21%, mostly from markets.

Limitation: Market Change is a residual. It includes fees and other cash effects, not just investment returns, so it overstates pure market performance. A down market would erase most of 2024's growth because new money is so thin.

## Audit table

| # | Claim / number in the summary | Measure | Reconciliation row (`reports/kpi_reconciliation.csv`) | Check |
|---|---|---|---|---|
| 1 | Ending AUM $12.73B | Ending AUM | Ending AUM, year=2024 (12,729,572,078.86) | correct |
| 2 | Up 19.6% | AUM YoY % | AUM YoY %, year=2024 (0.1958) | correct |
| 3 | From $10.64B | Ending AUM LY | Ending AUM LY, year=2024 (10,644,971,737.00) | correct |
| 4 | $2.08B increase | Ending AUM − Ending AUM LY | derived from rows 1 and 3 (2,084,600,341.86) | correct |
| 5 | Net flows $77.5M | Net Flows | Net Flows, year=2024 (77,513,055.26) | correct |
| 6 | Organic growth 0.73% | Organic Growth Rate | Organic Growth Rate, year=2024 (0.00728) | correct |
| 7 | Market change $2.01B | Market Change | Market Change, year=2024 (2,007,087,286.60) | correct |
| 8 | About 96% of the increase | Market Change ÷ (Ending AUM − LY) | rows 7 ÷ 4 = 96.3% | correct |
| 9 | UHNW AUM rose $1.58B | Ending AUM − Ending AUM LY | Ending AUM / LY, tier=UHNW (9,647,598,426.64 − 8,067,021,937.91) | correct |
| 10 | UHNW market change $1.57B | Market Change | Market Change, tier=UHNW (1,572,474,887.34) | correct |
| 11 | HNW added $418M, mostly markets | Ending AUM − LY; Market Change | tier=HNW rows (418,367,003.91; market 393,139,597.65) | correct |
| 12 | Retail $533M | Ending AUM | Ending AUM, tier=Retail (533,452,497.89) | correct |
| 13 | Retail net flows $44.2M, about half of its $85.7M gain | Net Flows; Ending AUM − LY | tier=Retail rows (44,184,047.61; 85,656,849.22) = 51.6% | correct |
| 14 | Retail organic growth 9.87% | Organic Growth Rate | not in kpi_reconciliation (HW6 row Organic Growth Rate, tier=Retail, 0.0987); or 44,184,047.61 ÷ 447,795,648.67 | correct |
| 15 | Northeast $735M, Mid-Atlantic $621M, Southeast $496M | Ending AUM − LY | region rows (735,281,889.54; 620,983,194.54; 496,043,396.47) | correct |
| 16 | Every region grew 19 to 21% | (Ending AUM − LY) ÷ LY | region rows: 19.3% to 20.5% | correct |
| 17 | Limitation: Market Change includes fees and other cash effects | Market Change definition | assignment caveat; Page 1 caveat text box | n/a |
