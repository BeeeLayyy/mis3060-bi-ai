# Part E: Design critique with Claude

**Session:** Claude, 2026-12-02. Claude looked at both pages in Power BI Desktop (Page 1 on 2024 and on 2022, Page 2 after drilling through on HNW), with the audience and the question below. *Note: this critique ran in a Claude session that could see and operate Power BI directly, not in Claude Desktop with uploaded screenshots.*

**Prompt used**

> Audience: Wildcat Capital's managing director. Question: "Where did 2024 growth come from, markets or new money, and which client segments and regions drove it?" Critique both pages of my Power BI report against the Week 11 checklist (right visual for the data and analysis type, sorting, one accent color, bars from zero, accessible color, insight titles, clutter, labels), and give me your top three changes.

## Suggestions and decisions

| # | Claude's suggestion | Decision | Reason |
|---|---|---|---|
| 1 | Test the page on a down year. With the year slicer on 2022 the insight titles are wrong ("AUM grew -7.0% in 2022: markets drove 111%, net new money -11%"; "market gains drove every region" when markets lost money in 3 of 5 regions), and the stacked bars have the X-axis minimum fixed at 0, so the negative market change is cut off without any warning | **accept** | A dashboard with a year slicer has to tell the truth for every year, not just the one it is saved on. I rewrote `Title Page 1`, `Title Tier Split` and `Title Region Split` to handle a fall in AUM, and set the X-axis minimum to Auto on both stacked bars. The 2024 view is unchanged. See before/after below |
| 2 | Turn off the auto-generated subtitles ("Growth Component Value by Component", "Net Flows, Market Change, AUM Change and Flows Share of Growth by client_tier", "Ending AUM by date"). They show raw field names and repeat the legend | **accept** | Clutter that a managing director should never see. Turned off on the waterfall, both stacked bars, the organic growth bar and the Page 2 line |
| 3 | Page 2 subtitle says "$2.5B AUM" while the card next to it says "2.55bn": two roundings of the same number on one page | **accept** | Changed `Subtitle Page 2` to two decimals, so it now reads "HNW clients, 2024 \| 687 clients, $2.55B AUM" and matches the card |
| 4 | Add data labels to the net flows segments of the stacked bars, because UHNW's $8.1M of flows is a sliver next to $1.57B of market change | **reject** | That sliver *is* the message: new money is tiny next to markets. Labels on every segment would crowd the bars. The exact values are in the tooltip, the alt text, and the "organic growth rate by tier" bar right below |
| 5 | The waterfall title hard-codes "2024" ("2024 AUM change: net flows vs market change ($M)"), so it is wrong when the year slicer changes | **adapt** | Correct, but the report is saved on 2024 and the page title above it always names the selected year. I kept the static title and listed it as a known limitation rather than adding another fx-bound measure the night it is due |
| 6 | The Page 2 line chart's y-axis starts at $2.1B, which makes the 2024 growth look steeper than it is | **reject** | Week 11's zero-baseline rule is for bars, where length encodes the value. A line encodes change through its slope, and starting at zero would flatten the 12 month-ends into a near-straight line. The card above gives the level |
| 7 | Move the Market Change caveat from the footer to directly under the page title | **reject** | It is full-width on a highlighted background and visible without scrolling, which is what the assignment asks. Moving it up would push the cards and charts down for a reader who already sees "markets drove 96%" in the title |

## Claude's top three changes
1. Make the titles and the stacked-bar axes correct for any year (#1)
2. Remove the auto subtitles (#2)
3. Use one rounding for the same number on Page 2 (#3)

## A claim Claude made that was wrong

Looking at Page 2, Claude said that the grey-highlighted row in the top-10 table (client 1721, Crystal Sutton) looked like a saved selection that might be cross-filtering the page. It was not. The filter pane showed only the two drill-through filters (`client_tier is HNW`, `year is 2024`), and the highlight disappeared as soon as the mouse moved: it was a hover state from the cursor resting on that row after the drill-through click. No number on the page was affected.

## Before / after (accepted change #1)

Year slicer set to 2022 to show the problem. 2024 is unchanged.

**Before:** the title says AUM "grew -7.0%" with "markets drove 111%"; the region title says "market gains drove every region"; the market loss is missing from both stacked bars because the axis starts at 0.

![Before](before.png)

**After:** the title reads "AUM fell 7.0% in 2022: a $778M market loss outweighed $76M of net flows", the region title reads "market gains drove 2 of 5 regions", and the market loss is drawn left of zero on both stacked bars.

![After](after.png)

What changed: `Title Page 1`, `Title Tier Split` and `Title Region Split` (DAX in `powerbi/hw07_measures.dax`), and X-axis minimum from 0 to Auto on the tier and region stacked bars. The before/after screenshots were taken before #2 (subtitles off), so the auto subtitles still show in both.
