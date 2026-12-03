# 10 — Page 2: Supplier Network Explorer

## Goal
| Req | What | Priority |
|---|---|---|
| FR-02.1 | Network graph of Tier 1 → Tier 2, node size/colour = risk | Must |
| FR-02.2 | Filters: Region, Category, Tier, Risk level | Must |
| FR-02.3 | Supplier table next to the graph | Must |
| FR-02.4 | Selection summary: aggregate risk + spend of the selection | Should |
| FR-02.5 | Graph ↔ table selection sync (click node → table shows it + its sub-suppliers) | Should |

## Foundry equivalent
Workshop **Graph/Vertex** widget + Object Table sharing a **selection variable**.

## 10.1 Cytoscape.js inside React (new concept: refs and imperative libraries)
React owns the DOM; Cytoscape wants a real `<div>` to draw into and has its own state. The bridge
is a **ref** (`useRef`) — a box holding a value that survives re-renders without causing them.
(Blazor: `@ref` + JS interop.)

`pages/network/NetworkGraph.jsx`, props `{ nodes, edges, selectedId, onSelect }`:
```jsx
const containerRef = useRef(null)   // the <div>
const cyRef = useRef(null)          // the cytoscape instance

useEffect(() => {                   // create ONCE
  const cy = cytoscape({ container: containerRef.current, style: [...], layout: { name: 'breadthfirst', directed: true } })
  cy.on('tap', 'node', (e) => onSelectRef.current(e.target.id()))
  cyRef.current = cy
  return () => cy.destroy()         // cleanup when the page closes
}, [])

useEffect(() => {                   // update the DATA when props change
  const cy = cyRef.current
  cy.elements().remove()
  cy.add([...nodes.map(n => ({ data: n })), ...edges.map(e => ({ data: { id: `${e.source}>${e.target}`, ...e } }))])
  cy.layout({ name: 'breadthfirst', directed: true, spacingFactor: 1.2 }).run()
}, [nodes, edges])

return <div ref={containerRef} style={{ height: 520 }} />
```
- `onSelectRef`: keep the latest `onSelect` in a ref (`onSelectRef.current = onSelect` on each
  render) — otherwise the `tap` handler created once would call a stale function. This "stale
  closure" problem is a classic React interview question; worth understanding.
- A third effect highlights `selectedId` (`cy.$('#' + id).select()`).

**Style** (Cytoscape stylesheet, not CSS):
- node `label: data(name)`, `width/height: mapData(riskScore, 0, 100, 20, 60)` → size = risk
- colour by level: selectors `node[riskLevel = "HIGH"]`, `"MEDIUM"`, `"LOW"`
- Tier 2 nodes a different **shape** (`node[tier = 2] { shape: diamond }`)
- edges with arrows (`target-arrow-shape: triangle`, `curve-style: bezier`)

## 10.2 Page state and sync (FR-02.5)
`NetworkPage` owns: filters (URL params, like the dashboard) and `selectedId`.
- `useApi(() => getNetwork(filters), [filters...])` → `{nodes, edges}` for the graph.
- Table rows = if nothing selected → all filtered nodes; if selected → that supplier **plus its
  direct sub-suppliers** (edges where `source === selectedId`). Derived data — not new state.
- Clicking a table row sets `selectedId` too → the graph highlights the node. Same variable,
  two widgets → that's the sync.
- Double-click / "Open profile" button → `navigate('/suppliers/' + id)`.

## 10.3 Selection summary (FR-02.4)
Small panel: selected supplier name, number of sub-suppliers, **max** and **average** risk of the
subnetwork, total annual spend, and a warning line when any sub-supplier has
`tier2Dependents ≥ 2` ("shared sub-supplier — concentration risk"). All computed in the
component from data you already have.

## Checkpoint
- The graph shows 40 nodes; SUP-031 is visibly a hub with many incoming arrows.
- Filter Region = Europe → graph and table shrink together.
- Click SUP-031 → table shows it; click a Tier 1 → table shows it + its Tier 2s; summary updates.
- Navigate away and back: no errors in the console (cleanup works).
Commit: `"Page 2: Supplier Network Explorer"`.
