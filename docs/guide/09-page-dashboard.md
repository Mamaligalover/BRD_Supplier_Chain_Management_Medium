# 09 — Page 1: Executive Risk Dashboard

## Goal
| Req | What | Priority |
|---|---|---|
| FR-01.1 | 4 metric cards: AOG-Critical Parts at Risk · Single-Source Parts · Active Escalations · Avg Supplier Risk Score | Must |
| FR-01.2 | Region risk heat grid | Must |
| FR-01.3 | Top At-Risk Suppliers table | Must |
| FR-01.4 | Spend by category chart | Should |
| FR-01.5 | Network risk trend chart | Should |
| FR-01.6 | AI executive summary | Should → step 15 |
| FR-01.7 | Region + date range filters drive everything | Must |
| FR-01.8 | Navigation to all pages | Must (done in 08) |

## Foundry equivalent
Workshop page with Metric Cards, a Pivot/heat-grid widget, an Object Table, Charts (XY / bar),
and **page-level variables** (region, dates) that every widget's object set is filtered by.

## 9.1 Filters in the URL (new technique)
Keep `region`, `from`, `to` in the URL query string with `useSearchParams()`:
```js
const [params, setParams] = useSearchParams()
const region = params.get('region')          // null = all
```
Why the URL and not `useState`? The view becomes **shareable and bookmarkable**
(`/dashboard?region=Europe`), and browser back/forward restores filters. Defaults: last 12 months
(`from = 2025-12-01`, `to = 2026-11-30`).
Every widget below receives the same `{region, from, to}` → FR-01.7 "update consistently".

## 9.2 Layout
```
[ Filters: Region ▾  From [date] To [date]   (Reset) ]
[ KPI ][ KPI ][ KPI ][ KPI ]
[ Region heat grid (6 cols × 5 rows) ][ Top at-risk suppliers table ]
[ Spend by category (bar)            ][ Network risk trend (line)    ]
[ AI executive summary — placeholder until step 15 ]
```
Use CSS grid. Each block is its own component in `pages/dashboard/` and loads its own data with
`useApi(..., [region, from, to])` — so they load in parallel and one failing block doesn't blank
the page (remember Lesson 9's white page).

## 9.3 Widgets
- **KPI cards**: one `useApi(getSummary)` call → 4 `KpiCard`s. Make each card clickable and
  navigate to the page with the matching filter, e.g. Single-Source → `/parts?singleSource=true`,
  Active Escalations → `/escalations`. That's FR-01.8's "from summary into detail".
- **Heat grid** (FR-01.2): an HTML `<table>`, regions as rows, categories as columns; cell
  background from score: write `scoreColor(score)` returning a CSS variable for <40 / 40–69 / ≥70
  (use `style={{ background: ... }}`), and show the number + supplier count. Empty cell = "–".
  Build the 2-D lookup from the list with `Object.groupBy` or a small `reduce`
  (C#: `ToLookup(x => x.Region)`).
- **Top at-risk table** (FR-01.3): `DataTable` with name (click → `/suppliers/:id`), tier, region,
  score, `RiskBadge`, and a ▲ arrow when `trendingToHigh`.
- **Spend by category** (FR-01.4) with Recharts:
  ```jsx
  <ResponsiveContainer width="100%" height={260}>
    <BarChart data={rows}><XAxis dataKey="category" /><YAxis /><Tooltip /><Bar dataKey="spend" /></BarChart>
  </ResponsiveContainer>
  ```
  Format money with `Intl.NumberFormat('en-US', {style:'currency', currency:'USD', notation:'compact'})`.
- **Risk trend** (FR-01.5): `LineChart` with `month` / `avgRiskScore`; add a `ReferenceLine y={70}`
  labelled "High risk" — instantly readable for executives.

## Checkpoint
- Changing the region changes **all** cards, the grid row(s), the table, both charts.
- URL reflects filters; copy it into a new tab → same view.
- The story supplier (SUP-007) appears in the top table with ▲.
- Clicking a supplier opens its profile URL (page still a placeholder — fine).
Commit: `"Page 1: Executive Risk Dashboard"`.
