# 08 — Web foundation: routing, layout, users, API client, shared widgets

## Goal
The empty "Workshop" shell: a side navigation with the 7 pages (FR-01.8), a top bar with a demo
user switcher (roles), one API client, and reusable widgets every page will use.

## Foundry equivalent
A Workshop app with **pages**, a **navigation** layout, and the widget library (Metric Card,
Object Table, Filter List, Tabs, Action buttons/forms).

## 8.1 Routing — `react-router-dom`
New concept: one React app, several "pages", each with its own URL, no full page reloads.
(C#/Blazor: `@page "/suppliers/{Id}"` + `<Router>` in `App.razor`.)

`main.jsx`:
```jsx
<BrowserRouter>
  <UserProvider>
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="network" element={<NetworkPage />} />
        <Route path="suppliers/:supplierId" element={<SupplierProfilePage />} />
        <Route path="parts" element={<PartsPage />} />
        <Route path="simulator" element={<SimulatorPage />} />
        <Route path="escalations" element={<EscalationsPage />} />
        <Route path="assistant" element={<AssistantPage />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  </UserProvider>
</BrowserRouter>
```
- `Layout` renders the side nav (`<NavLink to="/parts">` gets an `active` class automatically)
  and `<Outlet />` where the current page appears.
- In a page: `const { supplierId } = useParams()` reads `:supplierId` from the URL;
  `const navigate = useNavigate()` → `navigate('/suppliers/SUP-007')` to move programmatically
  (e.g. clicking a row in a table).
- Start each page as a placeholder (`<h1>Parts</h1>`) and check navigation works before building any.

## 8.2 Demo users — React Context (new concept)
State that **every** component needs (the current user) would otherwise be passed through props
at every level. Context makes it available anywhere. (Blazor: `CascadingParameter` / a scoped
service.)

`auth/UserContext.jsx`:
- a list of 4 demo users, one per role, e.g.
  `{ name: 'sam.viewer', role: 'VIEWER' }`, `{ name: 'ana.analyst', role: 'ANALYST' }`,
  `{ name: 'alice.chen', role: 'RISK_MANAGER' }`, `{ name: 'dan.director', role: 'RISK_DIRECTOR' }`
- `UserContext = createContext()`; `UserProvider` holds `const [user, setUser] = useState(USERS[2])`
- hook `useUser()` → `useContext(UserContext)`
- helper `hasRole(user, minimum)` using the same role order as the API
- the top bar shows a `<select>` to switch user — great in the demo: switch to VIEWER and the
  action buttons disappear; force a call anyway and the API answers 403.

**Hide in the UI, enforce in the API.** Hiding buttons is only convenience; the API check is the
real security. Say this in the presentation.

## 8.3 API client — `api/client.js`
Start from the course's `request()` and add:
- the base URL from `import.meta.env.VITE_API_URL` with fallback `http://localhost:8000/api`
- the user headers. The client isn't a component, so it can't use `useUser()`. Simple solution: a
  module variable set by the provider:
  ```js
  let currentUser = null
  export function setApiUser(u) { currentUser = u }
  // in request(): headers: { 'X-User': currentUser?.name, 'X-Role': currentUser?.role, ... }
  ```
  and in `UserProvider`, call `setApiUser(user)` whenever `user` changes (a `useEffect` with `[user]`).
- a helper `qs(params)` that builds `?region=Europe&tier=1`, **skipping** null/empty values
  (`new URLSearchParams(...)`).

Then one file per area with small functions, e.g. `api/suppliers.js`:
`listSuppliers(filters)`, `getSupplier(id)`, `getScoreHistory(id)`, `flagRiskEvent(id, body)` …

## 8.4 A reusable data-loading hook — `hooks/useApi.js` (new concept: custom hooks)
Every page repeats "data / loading / error + useEffect". Extract it once:
```js
export function useApi(fetcher, deps) {
  // state: data, loading, error
  // useEffect(() => { let ignore = false; ...fetcher()... ; return () => { ignore = true } }, deps)
  // return { data, loading, error, reload }
}
```
Usage: `const { data, loading, error, reload } = useApi(() => getSupplier(id), [id])`.
A custom hook is just a function whose name starts with `use` and that calls other hooks.
(C#: extracting a reusable service/base component.)

## 8.5 Shared widgets — `components/`
Build these now, each small, each with props only (no fetching inside):
| Widget | Props | Notes |
|---|---|---|
| `KpiCard` | label, value, hint, tone, onClick? | from the course |
| `RiskBadge`, `StatusBadge`, `CriticalityBadge`, `PriorityBadge` | value | one CSS class per value |
| `DataTable` | `columns=[{key, header, render?, align?}]`, `rows`, `rowKey`, `onRowClick?`, `selectedKey?` | generic Object Table; `render(row)` lets a column show a badge or link |
| `FilterBar` | `filters=[{name, label, options}]`, `values`, `onChange` | renders `<select>`s |
| `Tabs` | `tabs=[{id,label}]`, `active`, `onChange` | FR-03.11 |
| `Modal` | `open`, `title`, `onClose`, children | used by every action form |
| `Loading`, `ErrorBox` | message, onRetry | the 3 request states |

`DataTable` is the most valuable one: write it carefully, every page uses it.
`columns.map` for headers, `rows.map` for rows, `col.render ? col.render(row) : row[col.key]` for cells.

## 8.6 Look and feel
Reuse `index.css` / `App.css` variables from the course (light/dark). Layout: fixed side nav
(220px), top bar, content area. BRD NFR *Usability*: consistent widgets on every page.

## Checkpoint
- All 7 links in the side nav open their placeholder page; the URL changes; browser back works.
- `/suppliers/SUP-007` shows "SUP-007" (from `useParams`).
- Switching user in the top bar updates the name shown, and a test call
  (`getSupplier('SUP-001')` logged in the console) sends the new `X-Role` header
  (DevTools → Network → request headers).
Commit: `"Web shell: routing, users, API client, widgets"`.
