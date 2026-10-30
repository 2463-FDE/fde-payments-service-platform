import { ArrowSquareOut, Receipt } from "@phosphor-icons/react";
import { shortId, timeLabel } from "../format";
import type { Payment } from "../models";
import { StateMark } from "./StateMark";

interface Props {
  payments: Payment[];
  selectedPaymentId: string | null;
  onSelect: (paymentId: string) => void;
}

export function RecentPayments({ payments, selectedPaymentId, onSelect }: Props) {
  return (
    <section className="work-panel recent-panel" aria-labelledby="recent-payments-heading">
      <div className="panel-heading panel-heading--compact">
        <div>
          <h2 id="recent-payments-heading">Recent payment dockets</h2>
          <p>Each amount below comes from the current local fixture.</p>
        </div>
        <Receipt aria-hidden="true" weight="duotone" className="panel-icon" />
      </div>
      {payments.length === 0 ? (
        <div className="empty-state">
          <strong>No payment dockets yet.</strong>
          <span>Initiate one to create an event, journal, and clearing record.</span>
        </div>
      ) : (
        <div className="payment-list">
          {payments.map((payment) => (
            <button
              key={payment.paymentId}
              type="button"
              className="payment-row"
              data-selected={payment.paymentId === selectedPaymentId}
              onClick={() => onSelect(payment.paymentId)}
            >
              <span className="payment-row__identity">
                <strong>{payment.beneficiaryName}</strong>
                <span>
                  {shortId(payment.paymentId)} at {timeLabel(payment.createdAt)}
                  {payment.sourceSystem === "teller-import" && (
                    <span className="legacy-chip">Teller 1996</span>
                  )}
                </span>
              </span>
              <span className="payment-row__amount">{payment.amount.display}</span>
              <StateMark state={payment.state} />
              <ArrowSquareOut aria-hidden="true" weight="bold" />
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
