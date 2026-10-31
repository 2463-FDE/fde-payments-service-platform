# Browser and accessibility QA

Date: **2026-10-30 UTC**. Final-depth addendum: **2026-10-31 UTC**.

## Final-depth process and UI acceptance

The changed four-process head was exercised in fresh task-owned contexts after the gateway identity and deny-only proxy were proven before navigation. The platform used loopback ports 18461/18463/18464/18465 with disposable data under `.tmp/final-depth-qa`; the proxy used 18469. Each Chrome context had its own profile, named `chrome-devtools-axi` session, explicit proxy/bypass flags and a unique reserved `.invalid` CONNECT denial recorded before the first local navigation. Browser background requests were denied without upstream connections.

Current-depth evidence:

- a normal payment crossed the gateway, bus fixture, ledger and reconciliation processes and reached `settled` with three processed events and one balanced journal;
- after the task-owned ledger process was SIGKILLed, a new payment stayed `accepted`, the service board named `ledger` as down, the bus showed one item in flight and the journal region said the ledger store was unreachable rather than empty;
- restarting only the ledger against the same data directory and advancing one cycle reported `relayed: 1`, `processed: 3`, no degraded services, then the same payment reached `settled` without replay;
- Chrome mobile emulation at 320x720, 390x844 and 768x1024 reported document `scrollWidth === clientWidth`; coarse/touch controls were at least 48px high;
- at 390px, the Auditor role disabled every initiation field and action while preserving readable service status and explicit permission copy;
- the final current-depth console contained no messages;
- the Impeccable detector's one warning (a three-pixel side accent on the legacy note) was corrected to a one-pixel ruled border; the confirmation run returned no findings.

The genuine Chrome 200% result below remains evidence for the completed prototype UI. A fresh changed-head browser-UI zoom setting could not be driven through the available DevTools bridge: keyboard zoom commands left the page at 100%. Final-depth mobile/tablet/desktop overflow checks passed, but this addendum does **not** claim a new native-200% result for the changed head.

## Isolation evidence

The browser was opened only after both local identity and deny-by-default egress were proven.

- FastAPI listened on `127.0.0.1:8461` from this worktree and `/api/health` returned `Morrowfield Payment Control`, `synthetic-local-only` and `sqlite-fixture-not-kafka`.
- A task-owned proxy, `scripts/deny_egress_proxy.py`, listened on `127.0.0.1:8469` and returned 403 to every request without opening an upstream socket.
- A reserved `.invalid` CONNECT test was denied and logged before browser launch.
- The isolated Chrome command line was inspected and included `--proxy-server=http://127.0.0.1:8469` with a temporary user-data directory.
- The deny proxy recorded Chrome's attempted background Google connections as `denied-without-upstream-connection`.
- The application CSP independently blocked a reserved `.invalid` fetch through `connect-src 'self'`.

No public site was opened in the browser session.

The supplemental original-scope checks reused that guarded task-owned Chrome context. Native zoom used a second temporary profile and debugging listener on `127.0.0.1:9476`; before that Chrome process started, `/api/health` was rechecked, the API and proxy listeners were re-identified, and `zoom-pre-navigation.invalid:443` was denied with 403. Its inspected command line also included `--proxy-server=http://127.0.0.1:8469`.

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

## Original responsive and accessibility matrix

The missing original acceptance checks were completed in the guarded local contexts above:

- At `320x720` with DPR 2, document `clientWidth` and `scrollWidth` were both 320. The task rail remained intentionally horizontally scrollable (`320/479`), and the smallest measured control height was 48px.
- At `768x1024` with DPR 2 and coarse-pointer emulation, document `clientWidth` and `scrollWidth` were both 768, the task rail did not overflow, every measured control was at least 48px, and no control was below 44px.
- Genuine Chrome 200% page zoom was checked in the separate desktop profile, not by CSS scaling or device emulation. `outerWidth/innerWidth` was 2, DPR doubled from 2 to 4, `visualViewport.scale` remained 1, and both the document and task rail had `scrollWidth` equal to `clientWidth` at the resulting 600px CSS viewport.
- Keyboard Tab traversal was sampled through the first eight interactive controls in DOM order: product link, role selector, four task tabs, account selector and beneficiary input. Every sampled target exposed a 2px visible focus outline.
- With `prefers-reduced-motion: reduce`, the media query matched and measured transition and animation durations were `0.00001s` with one animation iteration.
- With script execution disabled, the page rendered one bounded `<noscript>` explanation and a link to `/api/health`; it did not attempt to provide a second no-JavaScript payment application.
- A controlled local 503 for `/api/bootstrap` produced the workbench error message and a **Retry load** action.
- With the auditor role selected, payment initiation was disabled and the interface stated that auditors may inspect evidence but cannot initiate a payment.
- The normal final console and the native-zoom console contained no messages.

Corrections required by these checks were limited to the no-JavaScript fallback, effective reduced-motion overrides and 48px coarse-pointer form controls. Static tests now pin those three rules.

## Evidence limits

This is a bounded original-acceptance matrix, not a claim of exhaustive assistive-technology or device coverage. The 320px and 768px checks used Chrome viewport emulation rather than physical devices; native 200% zoom covered one desktop initiation view; keyboard evidence sampled the first eight controls rather than every state; the error test covered controlled bootstrap failure; and the permission check covered auditor initiation in addition to the previously exercised analyst-only exception resolution. No screen-reader session, production identity, external network, or complete browser/OS matrix was used.

## Architecture browser-context evidence

The original Archify browser-check receipts remain valid automated layout evidence, but their separate browser contexts are **unverified for pre-navigation ownership and deny enforcement** because those process-specific receipts were not retained. They are therefore not used for that local-only safety claim.

Each unchanged architecture HTML artifact was rechecked with Archify in a fresh browser process launched through the task-owned deny-only proxy. Before each launch, a unique reserved `.invalid` CONNECT was denied, and each effective Chrome command recorded the proxy, loopback-bypass removal, DevTools pipe, disabled background networking and private profile. The guarded browser checks all passed with current provenance. Their browser-check and guarded-context receipts are under each artifact's `docs/architecture/evidence/*/guarded-review-1/` directory. These are automated checks; perceptual visual review remains `not-requested`.

## Mechanical detector limitation

The required Impeccable detector was run once after UI completion. It returned no regex findings but explicitly reported degraded mode because `htmlparser2`, `css-select`, `css-tree` and `domutils` were unavailable. Therefore it did not compute custom properties, selector matching or contrast. Browser semantics, responsive inspection and Lighthouse were used as the executable checks; this is not represented as a full detector pass.

## Bounded finish verdict

The interface keeps the selected payment stable, exposes every critical state in text, preserves role restrictions, avoids generic dashboard-card composition and remains usable at the target mobile width. No second visual polish loop is warranted. Remaining production work belongs to the explicit Week 6-10 change requests rather than the starter interface.
