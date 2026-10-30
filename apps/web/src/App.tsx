import {
  Bank,
  FileText,
  GitBranch,
  PlusCircle,
  ShieldCheck,
  WarningDiamond,
} from "@phosphor-icons/react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, loadBootstrap, loadPayment, loadPlatformHealth } from "./api";
import { ChangeBriefs } from "./components/ChangeBriefs";
import { ExceptionQueue } from "./components/ExceptionQueue";
import { PaymentForm } from "./components/PaymentForm";
import { ProofLane } from "./components/ProofLane";
import { RecentPayments } from "./components/RecentPayments";
import { ServiceBoard } from "./components/ServiceBoard";
import type { Bootstrap, Payment, PaymentDetail, PlatformHealth, Role, View } from "./models";

const navigation: Array<{ view: View; label: string; icon: typeof PlusCircle }> = [
  { view: "initiate", label: "Initiate", icon: PlusCircle },
  { view: "proof", label: "Proof lane", icon: GitBranch },
  { view: "exceptions", label: "Exceptions", icon: WarningDiamond },
  { view: "briefs", label: "Change desk", icon: FileText },
];

function viewFromUrl(): View {
  const value = new URLSearchParams(window.location.search).get("view");
  return navigation.some((item) => item.view === value) ? (value as View) : "initiate";
}

export function App() {
  const [role, setRole] = useState<Role>("operator");
  const [view, setView] = useState<View>(viewFromUrl);
  const [bootstrap, setBootstrap] = useState<Bootstrap | null>(null);
  const [platformHealth, setPlatformHealth] = useState<PlatformHealth | null>(null);
  const [selectedPaymentId, setSelectedPaymentId] = useState<string | null>(null);
  const [detail, setDetail] = useState<PaymentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState("");

  const selectView = useCallback((next: View) => {
    const url = new URL(window.location.href);
    url.searchParams.set("view", next);
    window.history.replaceState({}, "", url);
    setView(next);
  }, []);

  const refreshBootstrap = useCallback(async () => {
    const result = await loadBootstrap(role);
    setBootstrap(result);
    setSelectedPaymentId((current) => current ?? result.payments[0]?.paymentId ?? null);
    // The service board is diagnosis context: its failure must never block
    // the workbench, so it degrades to an offline notice instead of an error.
    loadPlatformHealth(role)
      .then(setPlatformHealth)
      .catch(() => setPlatformHealth(null));
    return result;
  }, [role]);

  const refreshDetail = useCallback(async () => {
    if (!selectedPaymentId) {
      setDetail(null);
      return;
    }
    setDetailLoading(true);
    try {
      setDetail(await loadPayment(selectedPaymentId, role));
    } finally {
      setDetailLoading(false);
    }
  }, [role, selectedPaymentId]);

  const refreshAll = useCallback(async () => {
    await refreshBootstrap();
    await refreshDetail();
  }, [refreshBootstrap, refreshDetail]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    refreshBootstrap()
      .catch((requestError) => {
        if (active) {
          setError(
            requestError instanceof ApiError
              ? requestError.message
              : "The local fixture could not be loaded.",
          );
        }
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [refreshBootstrap]);

  useEffect(() => {
    if (!selectedPaymentId) {
      setDetail(null);
      return;
    }
    void refreshDetail().catch((requestError) => {
      setError(requestError instanceof Error ? requestError.message : "Payment evidence could not be loaded.");
    });
  }, [refreshDetail, selectedPaymentId]);

  useEffect(() => {
    const requiresOperator = detail?.events.some((event) => ["retry", "dead_letter"].includes(event.status));
    if (!detail || requiresOperator || ["settled", "exception"].includes(detail.payment.state)) return;
    const timer = window.setInterval(() => void refreshAll(), 1200);
    return () => window.clearInterval(timer);
  }, [detail, refreshAll]);

  const openExceptions = useMemo(
    () => bootstrap?.exceptions.filter((item) => item.state === "exception").length ?? 0,
    [bootstrap],
  );

  function paymentCreated(payment: Payment) {
    setSelectedPaymentId(payment.paymentId);
    selectView("proof");
    void refreshBootstrap().catch((requestError) => {
      setError(requestError instanceof Error ? requestError.message : "Payment list could not be refreshed.");
    });
  }

  function selectPayment(paymentId: string) {
    setSelectedPaymentId(paymentId);
    selectView("proof");
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="product-mark" href="/?view=initiate">
          <span className="product-mark__symbol"><Bank aria-hidden="true" weight="fill" /></span>
          <span><strong>Morrowfield</strong><small>Payment Control</small></span>
        </a>
        <div className="environment-strip">
          <span><ShieldCheck aria-hidden="true" weight="bold" /> External egress off</span>
          <span>Fictional local fixture</span>
        </div>
        <label className="role-control">
          <span>Demo role</span>
          <select
            id="demo-role"
            name="demo-role"
            value={role}
            onChange={(event) => setRole(event.target.value as Role)}
          >
            <option value="operator">Operator</option>
            <option value="reconciliation-analyst">Reconciliation analyst</option>
            <option value="auditor">Auditor</option>
          </select>
        </label>
      </header>

      <nav className="task-nav" aria-label="Payment control tasks">
        {navigation.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.view}
              type="button"
              className="task-nav__item"
              data-current={view === item.view}
              aria-current={view === item.view ? "page" : undefined}
              onClick={() => selectView(item.view)}
            >
              <Icon aria-hidden="true" weight={view === item.view ? "fill" : "regular"} />
              {item.label}
              {item.view === "exceptions" && openExceptions > 0 && (
                <span className="count-badge" aria-label={`${openExceptions} open exceptions`}>{openExceptions}</span>
              )}
            </button>
          );
        })}
      </nav>

      <ServiceBoard health={platformHealth} loading={loading} />

      <main className="main-content">
        {error && (
          <section className="app-error" role="alert">
            <div><strong>The local workbench could not finish loading.</strong><p>{error}</p></div>
            <button className="button button--secondary" type="button" onClick={() => window.location.reload()}>
              Retry load
            </button>
          </section>
        )}

        {loading ? (
          <div className="loading-workbench" aria-label="Loading local payment fixture" aria-busy="true">
            <div /><div /><div />
          </div>
        ) : bootstrap ? (
          <>
            {view === "initiate" && (
              <div className="initiate-grid">
                <PaymentForm accounts={bootstrap.accounts} role={role} onCreated={paymentCreated} />
                <RecentPayments
                  payments={bootstrap.payments}
                  selectedPaymentId={selectedPaymentId}
                  onSelect={selectPayment}
                />
              </div>
            )}
            {view === "proof" && (
              <ProofLane detail={detail} loading={detailLoading} role={role} onRefresh={refreshAll} />
            )}
            {view === "exceptions" && (
              <ExceptionQueue items={bootstrap.exceptions} role={role} onResolved={refreshAll} />
            )}
            {view === "briefs" && <ChangeBriefs briefs={bootstrap.changeBriefs} />}
          </>
        ) : null}
      </main>

      <footer className="app-footer">
        <span>Morrowfield Regional Bank is fictional. All records are synthetic.</span>
        <a href="/api/health">API identity</a>
      </footer>
    </div>
  );
}
