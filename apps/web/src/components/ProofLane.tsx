import {
  ArrowClockwise,
  ArrowsCounterClockwise,
  CheckCircle,
  FileMagnifyingGlass,
  Scales,
} from "@phosphor-icons/react";
import { useState } from "react";
import { replayEvent, runCycle } from "../api";
import { shortId, timeLabel } from "../format";
import type { PaymentDetail, Role } from "../models";
import { StateMark } from "./StateMark";

interface Props {
  detail: PaymentDetail | null;
  loading: boolean;
  role: Role;
  onRefresh: () => Promise<void>;
}

export function ProofLane({ detail, loading, role, onRefresh }: Props) {
  const [actionState, setActionState] = useState<"idle" | "loading" | "error">("idle");
  const [message, setMessage] = useState("");

  if (loading) {
    return <ProofLaneSkeleton />;
  }
  if (!detail) {
    return (
      <section className="work-panel empty-proof" aria-labelledby="proof-empty-heading">
        <FileMagnifyingGlass aria-hidden="true" weight="duotone" />
        <h1 id="proof-empty-heading">No docket selected</h1>
        <p>Open a payment or choose a recent docket to inspect its causal evidence.</p>
      </section>
    );
  }

  const retryEvent = detail.events.find((event) => event.status === "retry");
  const replayable = detail.events.find((event) => event.topic === "payment.created.v1");
  const isLegacy = detail.payment.sourceSystem === "teller-import";
  const down = (service: string) => detail?.dependencies?.[service] === "down";

  async function perform(action: () => Promise<unknown>, success: string) {
    setActionState("loading");
    setMessage("");
    try {
      await action();
      await onRefresh();
      setActionState("idle");
      setMessage(success);
    } catch (error) {
      setActionState("error");
      setMessage(error instanceof Error ? error.message : "The local operation failed.");
    }
  }

  return (
    <div className="proof-stack">
      <section className="work-panel docket-summary" aria-labelledby="proof-heading">
        <div className="panel-heading">
          <div>
            <h1 id="proof-heading">Payment proof lane</h1>
            <p>{shortId(detail.payment.paymentId)} stays identifiable through every retry and replay.</p>
          </div>
          <StateMark state={detail.payment.state} />
        </div>
        <dl className="docket-facts">
          <div><dt>Beneficiary</dt><dd>{detail.payment.beneficiaryName}</dd></div>
          <div><dt>Amount</dt><dd>{detail.payment.amount.display}</dd></div>
          <div><dt>Account</dt><dd>{detail.payment.beneficiaryAccountMasked}</dd></div>
          <div><dt>Simulation</dt><dd>{detail.payment.simulation.replaceAll("-", " ")}</dd></div>
          <div><dt>Memo</dt><dd>{detail.payment.memoDisplay || "No memo supplied"}</dd></div>
          <div><dt>Idempotency</dt><dd>{shortId(detail.payment.idempotencyKey)}</dd></div>
        </dl>
        {isLegacy && (
          <p className="legacy-note">
            Teller import {detail.payment.legacyReference} (schema rev {detail.payment.schemaRev}),
            batch TLR-EXPORT-1996-11. This record is frozen history from the retired teller
            system: its journal was archived to microfiche before the cutover and it can never
            change state or emit events.
          </p>
        )}
        {(retryEvent || replayable) && (
          <div className="evidence-actions">
            {retryEvent && (
              <button
                className="button button--primary"
                type="button"
                disabled={role !== "operator" || actionState === "loading"}
                onClick={() => perform(() => runCycle(role), "The retry cycle completed.")}
              >
                <ArrowClockwise aria-hidden="true" weight="bold" />
                Retry eligible event
              </button>
            )}
            {replayable && (
              <button
                className="button button--secondary"
                type="button"
                disabled={role !== "operator" || actionState === "loading"}
                onClick={() => perform(
                  () => replayEvent(replayable.eventId, role),
                  "The source event was replayed. The ledger remained idempotent.",
                )}
              >
                <ArrowsCounterClockwise aria-hidden="true" weight="bold" />
                Replay source event
              </button>
            )}
            <span className="form-state" data-state={actionState} aria-live="polite">{message}</span>
          </div>
        )}
      </section>

      <section className="work-panel evidence-panel" aria-labelledby="event-heading">
        <div className="panel-heading panel-heading--compact">
          <div>
            <h2 id="event-heading">Event custody</h2>
            <p>SQLite fixture evidence. This is not Kafka broker execution.</p>
          </div>
          <FileMagnifyingGlass aria-hidden="true" weight="duotone" className="panel-icon" />
        </div>
        {down("event-bus") && (
          <div className="empty-state empty-state--offline" role="status">
            <strong>Event bus unreachable.</strong>
            <span>
              Delivery evidence is owned by the event-bus process. Restart it with
              scripts/launch_platform.py --only event-bus.
            </span>
          </div>
        )}
        {!down("event-bus") && isLegacy && detail.events.length === 0 && (
          <div className="empty-state">
            <strong>No events exist for this docket.</strong>
            <span>The teller import predates the event-driven platform.</span>
          </div>
        )}
        <ol className="event-lane">
          {detail.events.map((event) => (
            <li key={event.eventId} className="event-step" data-status={event.status}>
              <div className="event-step__rail" aria-hidden="true"><span /></div>
              <div className="event-step__body">
                <div className="event-step__topline">
                  <strong>{event.topic}</strong>
                  <StateMark state={event.status} />
                </div>
                <dl>
                  <div><dt>Event</dt><dd>{shortId(event.eventId)}</dd></div>
                  <div><dt>Attempt</dt><dd>{event.attempts}</dd></div>
                  <div><dt>Recorded</dt><dd>{timeLabel(event.createdAt)}</dd></div>
                </dl>
                {event.lastError && <p className="inline-error">{event.lastError}</p>}
              </div>
            </li>
          ))}
        </ol>
      </section>

      <div className="evidence-grid">
        <section className="work-panel evidence-panel" aria-labelledby="journal-heading">
          <div className="panel-heading panel-heading--compact">
            <div>
              <h2 id="journal-heading">Balanced journal</h2>
              <p>One journal is allowed for each payment.</p>
            </div>
            <Scales aria-hidden="true" weight="duotone" className="panel-icon" />
          </div>
          {detail.journal ? (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Account</th><th>Direction</th><th>Amount</th></tr></thead>
                <tbody>
                  {detail.journal.lines.map((line) => (
                    <tr key={`${line.accountCode}-${line.direction}`}>
                      <td data-label="Account">{line.accountCode}</td>
                      <td data-label="Direction">{line.direction}</td>
                      <td data-label="Amount">{line.amount.display}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot><tr><th colSpan={2}>Balanced</th><td>{detail.journal.balanced ? "Yes" : "No"}</td></tr></tfoot>
              </table>
            </div>
          ) : down("ledger") ? (
            <div className="empty-state empty-state--offline" role="status">
              <strong>Ledger service unreachable.</strong>
              <span>
                The journal store belongs to the ledger process. Restart it with
                scripts/launch_platform.py --only ledger; pending deliveries catch up.
              </span>
            </div>
          ) : isLegacy ? (
            <div className="empty-state">
              <strong>Journal archived to microfiche.</strong>
              <span>Teller journals never migrated into the ledger service.</span>
            </div>
          ) : (
            <div className="empty-state">
              <strong>No journal posted.</strong>
              <span>Inspect the retry state before advancing the local event cycle.</span>
            </div>
          )}
        </section>

        <section className="work-panel evidence-panel" aria-labelledby="clearing-heading">
          <div className="panel-heading panel-heading--compact">
            <div>
              <h2 id="clearing-heading">Clearing comparison</h2>
              <p>The synthetic clearing amount is compared with the journal.</p>
            </div>
            <CheckCircle aria-hidden="true" weight="duotone" className="panel-icon" />
          </div>
          {detail.reconciliation ? (
            <div className="clearing-sheet">
              <StateMark state={detail.reconciliation.state} />
              <dl>
                <div><dt>Reference</dt><dd>{detail.reconciliation.clearingReference}</dd></div>
                <div><dt>Expected</dt><dd>{detail.reconciliation.expected.display}</dd></div>
                <div><dt>Clearing</dt><dd>{detail.reconciliation.clearing.display}</dd></div>
                <div><dt>Difference</dt><dd>{detail.reconciliation.difference.display}</dd></div>
              </dl>
              {detail.reconciliation.reason && <p className="inline-error">{detail.reconciliation.reason}</p>}
              {detail.reconciliation.resolutionNoteDisplay && (
                <p className="resolution-note">Resolution: {detail.reconciliation.resolutionNoteDisplay}</p>
              )}
            </div>
          ) : down("reconciliation") ? (
            <div className="empty-state empty-state--offline" role="status">
              <strong>Reconciliation service unreachable.</strong>
              <span>
                Clearing comparisons belong to the reconciliation process. Restart it with
                scripts/launch_platform.py --only reconciliation.
              </span>
            </div>
          ) : isLegacy ? (
            <div className="empty-state">
              <strong>No clearing record exists.</strong>
              <span>
                The teller import predates the reconciliation service; its flagged mismatch was
                never carried over.
              </span>
            </div>
          ) : (
            <div className="empty-state">
              <strong>No clearing record yet.</strong>
              <span>The record appears only after the balanced journal event.</span>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

function ProofLaneSkeleton() {
  return (
    <div className="proof-stack" aria-label="Loading payment evidence" aria-busy="true">
      <div className="work-panel skeleton-panel"><span /><span /><span /></div>
      <div className="work-panel skeleton-panel skeleton-panel--tall"><span /><span /><span /><span /></div>
    </div>
  );
}
