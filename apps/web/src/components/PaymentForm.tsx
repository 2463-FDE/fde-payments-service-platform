import { ArrowClockwise, PaperPlaneTilt } from "@phosphor-icons/react";
import { FormEvent, useMemo, useState } from "react";
import { ApiError, createPayment } from "../api";
import type { Account, Payment, Role, Simulation } from "../models";

interface Props {
  accounts: Account[];
  role: Role;
  onCreated: (payment: Payment) => void;
}

function freshKey(): string {
  const suffix = globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`;
  return `morrowfield-${suffix}`;
}

export function PaymentForm({ accounts, role, onCreated }: Props) {
  const openAccounts = useMemo(() => accounts.filter((account) => account.status === "open"), [accounts]);
  const [fromAccountId, setFromAccountId] = useState(openAccounts[0]?.accountId ?? "");
  const [beneficiaryName, setBeneficiaryName] = useState("Harbor Tool Supply");
  const [beneficiaryAccountMasked, setBeneficiaryAccountMasked] = useState("****6104");
  const [amount, setAmount] = useState("184.25");
  const [memo, setMemo] = useState("Fixture order 4816");
  const [simulation, setSimulation] = useState<Simulation>("standard");
  const [idempotencyKey, setIdempotencyKey] = useState(freshKey);
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [message, setMessage] = useState("");
  const canSubmit = role === "operator" && status !== "loading";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus("loading");
    setMessage("");
    try {
      const payment = await createPayment(
        {
          fromAccountId,
          beneficiaryName,
          beneficiaryAccountMasked,
          amount,
          memo,
          simulation,
          idempotencyKey,
        },
        role,
      );
      setStatus("success");
      setMessage(
        payment.idempotentReplay
          ? "The existing payment was returned. No balance or journal changed."
          : "Payment accepted. The local event cycle is advancing its evidence.",
      );
      onCreated(payment);
    } catch (error) {
      setStatus("error");
      setMessage(error instanceof ApiError ? error.message : "The payment request could not be completed.");
    }
  }

  return (
    <section className="work-panel payment-form-panel" aria-labelledby="payment-form-heading">
      <div className="panel-heading">
        <div>
          <h1 id="payment-form-heading">Open a payment docket</h1>
          <p>Reserve funds, publish one event, then inspect every custody handoff.</p>
        </div>
        <span className="local-label">Synthetic ACH-style transfer</span>
      </div>

      {role !== "operator" && (
        <div className="permission-note" role="status">
          The {role.replaceAll("-", " ")} role can inspect evidence but cannot initiate a payment.
        </div>
      )}

      <form onSubmit={submit} className="payment-form" noValidate>
        <label className="field field--wide">
          <span>Source account</span>
          <select
            value={fromAccountId}
            onChange={(event) => setFromAccountId(event.target.value)}
            disabled={!canSubmit}
            name="from-account"
          >
            {openAccounts.map((account) => (
              <option key={account.accountId} value={account.accountId}>
                {account.customerName} | {account.available.display} available
              </option>
            ))}
          </select>
          <small>Only open synthetic accounts can reserve funds.</small>
        </label>

        <label className="field">
          <span>Beneficiary</span>
          <input
            required
            minLength={2}
            maxLength={80}
            value={beneficiaryName}
            onChange={(event) => setBeneficiaryName(event.target.value)}
            disabled={!canSubmit}
            name="beneficiary-name"
            autoComplete="off"
          />
          <small>Use a fictional organization.</small>
        </label>

        <label className="field">
          <span>Beneficiary account</span>
          <input
            required
            pattern="\*{4}\d{4}"
            value={beneficiaryAccountMasked}
            onChange={(event) => setBeneficiaryAccountMasked(event.target.value)}
            disabled={!canSubmit}
            name="beneficiary-account"
            inputMode="numeric"
            aria-describedby="beneficiary-account-help"
          />
          <small id="beneficiary-account-help">Four asterisks followed by four digits.</small>
        </label>

        <label className="field">
          <span>Amount in USD</span>
          <input
            required
            type="number"
            min="0.01"
            max="10000"
            step="0.01"
            value={amount}
            onChange={(event) => setAmount(event.target.value)}
            disabled={!canSubmit}
            name="amount"
            inputMode="decimal"
          />
          <small>Maximum fixture amount: $10,000.00.</small>
        </label>

        <label className="field">
          <span>Controlled outcome</span>
          <select
            value={simulation}
            onChange={(event) => setSimulation(event.target.value as Simulation)}
            disabled={!canSubmit}
            name="simulation"
          >
            <option value="standard">Clear normally</option>
            <option value="ledger-timeout-once">Ledger times out once</option>
            <option value="clearing-amount-mismatch">Clearing amount mismatch</option>
          </select>
          <small>The selected fault is deterministic and local.</small>
        </label>

        <label className="field field--wide">
          <span>Memo</span>
          <input
            maxLength={140}
            value={memo}
            onChange={(event) => setMemo(event.target.value)}
            disabled={!canSubmit}
            name="memo"
            autoComplete="off"
          />
          <small>Untrusted text is escaped by the server before display.</small>
        </label>

        <div className="idempotency-row field--wide">
          <label className="field">
            <span>Idempotency key</span>
            <input
              required
              minLength={8}
              maxLength={100}
              value={idempotencyKey}
              onChange={(event) => setIdempotencyKey(event.target.value)}
              disabled={!canSubmit}
              name="idempotency-key"
              autoComplete="off"
            />
            <small>Reuse it with the same payload to retrieve the original payment.</small>
          </label>
          <button
            className="button button--secondary icon-action"
            type="button"
            onClick={() => setIdempotencyKey(freshKey())}
            disabled={!canSubmit}
          >
            <ArrowClockwise aria-hidden="true" weight="bold" />
            New key
          </button>
        </div>

        <div className="form-actions field--wide">
          <button className="button button--primary" type="submit" disabled={!canSubmit}>
            <PaperPlaneTilt aria-hidden="true" weight="fill" />
            {status === "loading" ? "Opening docket…" : "Initiate payment"}
          </button>
          <span className="form-state" aria-live="polite" data-state={status}>
            {message}
          </span>
        </div>
      </form>
    </section>
  );
}
