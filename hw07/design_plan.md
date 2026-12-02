# HW7 Design Plan: Where Did 2024 Growth Come From?

## 1. Audience and question
- **Audience:** Wildcat Capital's managing director, reading the report in a few minutes between meetings.
- **Question:** Where did 2024 AUM growth come from (markets or new money), and which client tiers and regions drove it?
- **10-second takeaway:** AUM grew 19.6% in 2024, but almost all of it (96%) was market change. Net new money was only $78M (0.73% organic growth), and Retail is the only tier where new money matters.

## 2. Wireframes
- Page 1, Growth Drivers: `design/wireframe_page1.png`
- Page 2, Segment Detail (drill-through): `design/wireframe_page2.png`

![Page 1](design/wireframe_page1.png)
![Page 2](design/wireframe_page2.png)

| Page | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| 1 | Insight title | `[Title Page 1]` | What happened, in one line |
| 1 | Card | `[Ending AUM]` + reference `[AUM YoY %]` | How big are we and how much did we grow? |
| 1 | Card | `[Net Flows]` | How much new money came in? |
| 1 | Card | `[Market Change]` | How much came from markets and other effects? |
| 1 | Card | `[Organic Growth Rate]` | New money relative to where we started |
| 1 | Waterfall | `Growth Component[Component]`, `[Growth Component Value]` | Markets or new money? |
| 1 | Stacked bar | `dim_client[client_tier]`, `[Net Flows]`, `[Market Change]` | Which tier drove growth, and how? |
| 1 | Stacked bar | `dim_advisor[region]`, `[Net Flows]`, `[Market Change]` | Which region drove growth? |
| 1 | Text box | static caveat | What Market Change does and does not mean |
| 1 | Slicers | `dim_date[year]` (2024), `dim_advisor[region]` | Change the year or focus a region |
| 2 | Subtitle | `[Subtitle Page 2]` | Which segment and year am I looking at? |
| 2 | 5 cards | Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha + Alpha Signal | Size, client base, pricing, performance of the segment |
| 2 | Line chart | `dim_date[date]` (month), `[Ending AUM]` | Did the segment grow steadily through the year? |
| 2 | Table | client_id, last_name, `[Ending AUM]`, `[AUM YoY %]`, Top N 10 | Who holds the segment's money? |

## 3. Visual choices (Week 11 reasoning)

| Visual | Data types | Measures | Analysis type | Why this visual |
|---|---|---|---|---|
| KPI cards | none (single value) | 1 each (+1 reference) | Status / comparison to last year | One number the reader must see first; the reference label gives the YoY comparison without a second visual |
| Waterfall | 1 categorical (component) | 1 | Part-to-whole of a change | Shows how two contributions add up to the total change, and handles a negative component (2022) correctly |
| Stacked bar by tier | 1 categorical (3 values) | 2 | Comparison + composition | Horizontal bars for category names, sorted by total change; stacking shows composition and the total in one bar; axis includes zero |
| Stacked bar by region | 1 categorical (5 values) | 2 | Comparison + composition | Same encoding as tier so the reader learns it once |
| Line chart (Page 2) | 1 temporal | 1 | Trend over time | Time on x, continuous line for 12 month-ends |
| Table with data bars (Page 2) | 2 categorical (id, name) | 2 | Ranking / lookup | The reader needs names and exact values; data bars add the ranking at a glance |

Principles applied: sorted by size, one accent color (blue `#1F5FA8` for net flows, the thing the MD asked about; everything else grey), bars include zero (the X-axis minimum is Auto, so a negative market change in a down year is drawn left of zero instead of being cut off), colorblind-safe blue/grey, insight titles instead of label titles, no 3D, no pie.

## 4. Interaction plan
- **Slicers:** `dim_date[year]` (dropdown, single select, saved on 2024) and `dim_advisor[region]` (dropdown).
- **Edited interactions:** tier split ↔ region split set to **None** in both directions, so clicking a tier does not silently re-cut the region chart. Slicers filter every visual.
- **Drill-through:** Page 1 tier bar → right-click → Drill through → **Segment Detail**, on `dim_client[client_tier]` with **Keep all filters On** (year and region carry over). Back button on Page 2.
- **Tooltip:** stacked bars show `[AUM Change]`, `[Flows Share of Growth]` and `[Organic Growth Rate]` in the default tooltip.

## 5. Prototype with Claude

**Extract.** `scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows = 5 years × 3 tiers × 5 regions) with pandas from the Wildcat Capital Clean CSVs. Region comes from the advisor on each fact row, the active relationship in the model. Columns are labeled balance vs flow in `data/README.md`.

**Options Claude prototyped** from the CSV and README (`design/prototypes/`):

| Option | Image | Week 11 assessment |
|---|---|---|
| 1. Waterfall, firm level | `option1_waterfall.png` | Best for the main question: part-to-whole of a change, the two drivers add up to the total. One category, one measure. |
| 2. Stacked bar by tier ($) | `option2_stacked_bar_tier.png` | Good for "which tier": shows size and composition. Retail's flows are almost invisible next to UHNW's $1.57B of market change, so composition is hard to read for small tiers. |
| 3. 100% stacked bar by tier | `option3_100pct_stacked_tier.png` | Best for composition ("how much of each tier's growth is new money": Retail 52%, HNW 6%, UHNW 0.5%) but hides size, so it cannot answer "which tier drove growth". |
| 4. Clustered column by year | `option4_clustered_by_year.png` | Shows the 2022 market loss well, but it is a trend view, not the 2024 split the MD asked for. |

**Decision:** build the **waterfall** (Option 1) for the firm split and the **$ stacked bar** (Option 2) for tier and region, because the MD's question is about *where the dollars came from*, which needs size. I keep the composition insight from Option 3 in the tier chart's title (`[Title Tier Split]`) and tooltip (`[Flows Share of Growth]`) instead of a separate chart.

**What Claude got wrong:** Option 4 answers a different question (a five-year trend, not the 2024 split), so it was never a real candidate. The bigger miss showed up once the options were built: Claude only checked them on 2024, a year when every component is positive. Its stacked bars had the X-axis minimum fixed at 0, and its insight titles assumed growth was positive. With the year slicer on 2022, the market loss disappeared from the tier and region bars, and the titles read "AUM grew -7.0% in 2022: markets drove 111%" and "market gains drove every region". I found this in the Part E critique and fixed it (§6 and `claude/design_critique.md`).

## 6. Claude-assisted formatting measure (added after building Page 1)

Two formatting measures are on Page 1: `Organic Leader Color` (field value color on the "organic growth rate by tier" bar) and the dynamic insight titles. The one documented here is **`Title Region Split`**, the title of the region chart, because its draft went wrong in a way that changed the measure.

**Claude's draft** (what was in `hw07.pbix` after the first build):
```DAX
Title Region Split =
VAR Leader =
    TOPN ( 1, ALLSELECTED ( dim_advisor[region] ), [AUM Change], DESC )
RETURN
    MAXX ( Leader, dim_advisor[region] ) & " added the most AUM ("
        & FORMAT ( MAXX ( Leader, [AUM Change] ) / 1000000, "$#,0" ) & "M"
        & "); market gains drove every region"
```

**Final DAX:**
```DAX
Title Region Split =
VAR T =
    ADDCOLUMNS (
        ALLSELECTED ( dim_advisor[region] ),
        "@chg", [AUM Change], "@mc", [Market Change], "@nf", [Net Flows]
    )
VAR Leader = TOPN ( 1, T, [@chg], DESC )
VAR LeaderChange = MAXX ( Leader, [@chg] )
VAR MarketLed = COUNTROWS ( FILTER ( T, [@mc] > 0 && [@mc] > [@nf] ) )
VAR N = COUNTROWS ( T )
RETURN
    MAXX ( Leader, dim_advisor[region] )
        & IF ( LeaderChange >= 0, " added the most AUM (", " had the smallest loss (" )
        & FORMAT ( ABS ( LeaderChange ) / 1000000, "$#,0" ) & "M); "
        & IF (
            MarketLed = N,
            "market gains drove every region",
            "market gains drove " & MarketLed & " of " & N & " regions"
        )
```

**What changed and why:**
- The draft hard-coded "market gains drove every region". That is true for 2024 but stays on screen when the year slicer moves. In 2022 markets *lost* money in three of five regions, so the title was false. The final version counts the regions where market change is positive and larger than net flows.
- "Added the most AUM" assumed the leader grew. If every region shrinks, the final version says "had the smallest loss" and uses the absolute value.
- The 2024 output is unchanged: "Northeast added the most AUM ($735M); market gains drove every region". 2022 now reads "Midwest added the most AUM ($27M); market gains drove 2 of 5 regions".

The same fix was applied to `Title Page 1` (a separate sentence when AUM falls) and `Title Tier Split` (the leader is picked by organic growth rate, which stays meaningful when the change is negative). All three are in `powerbi/hw07_measures.dax`.

`Organic Leader Color`, for reference:
```DAX
Organic Leader Color =
VAR ThisRate = [Organic Growth Rate]
VAR TierOnAxis = ISINSCOPE ( dim_client[client_tier] )
VAR RegionOnAxis = ISINSCOPE ( dim_advisor[region] )
VAR BestRate =
    SWITCH (
        TRUE (),
        TierOnAxis,   MAXX ( ALLSELECTED ( dim_client[client_tier] ), [Organic Growth Rate] ),
        RegionOnAxis, MAXX ( ALLSELECTED ( dim_advisor[region] ), [Organic Growth Rate] )
    )
RETURN
    IF ( NOT ISBLANK ( ThisRate ) && ThisRate = BestRate, "#1F5FA8", "#B8BEC6" )
```
`ALLSELECTED` keeps the slicers in play, `ISINSCOPE` lets the same measure work on a tier or a region axis, and the `ISBLANK` guard stops a blank rate (2020) from being colored as the leader. Result in 2024: Retail (9.87% organic growth) is blue, HNW and UHNW grey.
