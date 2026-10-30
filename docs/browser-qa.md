# Browser and accessibility QA

Date: **2026-10-30 UTC**.

## Isolation evidence

The browser was opened only after both local identity and deny-by-default egress were proven.

- FastAPI listened on `127.0.0.1:8461` from this worktree and `/api/health` returned `Morrowfield Payment Control`, `synthetic-local-only` and `sqlite-fixture-not-kafka`.
- A task-owned proxy, `scripts/deny_egress_proxy.py`, listened on `127.0.0.1:8469` and returned 403 to every request without opening an upstream socket.
- A reserved `.invalid` CONNECT test was denied and logged before browser launch.
- The isolated Chrome command line was inspected and included `--proxy-server=http://127.0.0.1:8469` with a temporary user-data directory.
- The deny proxy recorded Chrome's attempted background Google connections as `denied-without-upstream-connection`.
- The application CSP independently blocked a reserved `.invalid` fetch through `connect-src 'self'`.

No public site was opened in the browser session.

## Exercised flows

Using `chrome-devtools-axi` against the local application:

- standard payment reached settled with three processed events, a two-line balanced journal and zero clearing difference;
- replay added a fourth event while the journal stayed at two lines in one journal;
- one-time ledger timeout showed retry attempt 1, no journal and the controlled error, then settled after the explicit retry;
- clearing mismatch showed a $1.37 difference and one open exception;
- operator resolution was disabled, reconciliation analyst resolution succeeded, and the queue became empty;
- task state persisted in the URL;
- desktop at 1440px and exact mobile emulation at 390x844 had no document-level horizontal overflow;
- mobile task navigation remained intentionally horizontally scrollable and controls were at least 48px high;
- the final mobile proof-lane Lighthouse snapshot scored 100 for Accessibility, Best Practices, SEO and Agentic Browsing, with zero failed audits;
- the final console contained no messages.

## Mechanical detector limitation

The required Impeccable detector was run once after UI completion. It returned no regex findings but explicitly reported degraded mode because `htmlparser2`, `css-select`, `css-tree` and `domutils` were unavailable. Therefore it did not compute custom properties, selector matching or contrast. Browser semantics, responsive inspection and Lighthouse were used as the executable checks; this is not represented as a full detector pass.

## Bounded finish verdict

The interface keeps the selected payment stable, exposes every critical state in text, preserves role restrictions, avoids generic dashboard-card composition and remains usable at the target mobile width. No second visual polish loop is warranted. Remaining production work belongs to the explicit Week 6-10 change requests rather than the starter interface.
