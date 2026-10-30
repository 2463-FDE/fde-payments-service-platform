import { ShieldCheck, WarningDiamond } from "@phosphor-icons/react";
import { FormEvent, useState } from "react";
import { resolveException } from "../api";
import { shortId } from "../format";
import type { Reconciliation, Role } from "../models";
import { StateMark } from "./StateMark";

interface Props {
  items: Reconciliation[];
  role: Role;
  onResolved: () => Promise<void>;
}

export function ExceptionQueue({ items, role, onResolved }: Props) {
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const openItems = items.filter((item) => item.state === "exception");

  async function submit(event: FormEvent, item: Reconciliation) {
    event.preventDefault();
    setWorkingId(item.reconciliationId);
    setMessage("");
    try {
      await resolveException(item.reconciliationId, notes[item.reconciliationId] ?? "", role);
      await onResolved();
      setMessage("The exception was resolved in the local fixture.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "The exception could not be resolved.");
    } finally {
      setWorkingId(null);
    }
  }

  return (
    <section className="work-panel exception-panel" aria-labelledby="exception-heading">
      <div className="panel-heading">
        <div>
          <h1 id="exception-heading">Reconciliation exceptions</h1>
          <p>Resolve a mismatch only with the reconciliation analyst role.</p>
        </div>
        <WarningDiamond aria-hidden="true" weight="duotone" className="panel-icon" />
      </div>
      {openItems.length === 0 ? (
        <div className="empty-state empty-state--large">
          <ShieldCheck aria-hidden="true" weight="duotone" />
          <strong>No open clearing exceptions.</strong>
          <span>Initiate a payment with the clearing mismatch outcome to exercise this queue.</span>
        </div>
      ) : (
        <div className="exception-list">
          {openItems.map((item) => (
            <article className="exception-row" key={item.reconciliationId}>
              <div className="exception-row__summary">
                <div>
                  <strong>{item.clearingReference}</strong>
                  <span>Payment {shortId(item.paymentId)}</span>
                </div>
                <StateMark state={item.state} />
              </div>
              <dl className="exception-amounts">
                <div><dt>Expected</dt><dd>{item.expected.display}</dd></div>
                <div><dt>Clearing</dt><dd>{item.clearing.display}</dd></div>
                <div><dt>Difference</dt><dd>{item.difference.display}</dd></div>
              </dl>
              <p className="inline-error">{item.reason}</p>
              <form onSubmit={(event) => submit(event, item)} className="resolution-form">
                <label className="field">
                  <span>Resolution note</span>
                  <textarea
                    required
                    minLength={8}
                    maxLength={240}
                    value={notes[item.reconciliationId] ?? ""}
                    onChange={(event) => setNotes({ ...notes, [item.reconciliationId]: event.target.value })}
                    disabled={role !== "reconciliation-analyst" || workingId === item.reconciliationId}
                    name={`resolution-${item.reconciliationId}`}
                  />
                  <small>State what was verified. The server escapes display output.</small>
                </label>
                <button
                  className="button button--primary"
                  type="submit"
                  disabled={role !== "reconciliation-analyst" || workingId === item.reconciliationId}
                >
                  <ShieldCheck aria-hidden="true" weight="bold" />
                  {workingId === item.reconciliationId ? "Resolving…" : "Resolve exception"}
                </button>
              </form>
            </article>
          ))}
        </div>
      )}
      <span className="form-state" aria-live="polite">{message}</span>
    </section>
  );
}
