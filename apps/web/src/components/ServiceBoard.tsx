import { CircleNotch, PlugsConnected, Warning } from "@phosphor-icons/react";
import type { PlatformHealth } from "../models";

interface Props {
  health: PlatformHealth | null;
  loading: boolean;
}

const SERVICE_LABELS: Record<string, string> = {
  "payment-gateway": "Gateway",
  ledger: "Ledger",
  reconciliation: "Reconciliation",
  "event-bus": "Event bus",
};

export function ServiceBoard({ health, loading }: Props) {
  if (loading && !health) {
    return (
      <div className="service-board" aria-label="Checking local services" aria-busy="true">
        <CircleNotch aria-hidden="true" className="service-board__spinner" />
        <span className="service-board__note">Checking the four local processes…</span>
      </div>
    );
  }
  if (!health) {
    return (
      <div className="service-board service-board--offline" role="status">
        <Warning aria-hidden="true" weight="bold" />
        <span className="service-board__note">
          Platform status is unavailable. The gateway process may be down.
        </span>
      </div>
    );
  }
  const deadLetters = health.bus?.deliveries.dead_letter ?? 0;
  const backlog = (health.bus?.deliveries.available ?? 0) + (health.bus?.deliveries.leased ?? 0);
  return (
    <div
      className="service-board"
      data-degraded={health.degraded.length > 0}
      aria-label="Local service processes"
    >
      <span className="service-board__title">
        <PlugsConnected aria-hidden="true" weight="bold" />
        Processes
      </span>
      <ul className="service-board__list">
        {Object.entries(health.services).map(([name, service]) => (
          <li key={name} className="service-board__item" data-status={service.status}>
            <span className="service-board__dot" aria-hidden="true" />
            <span>{SERVICE_LABELS[name] ?? name}</span>
            <span className="visually-hidden">{service.status}</span>
          </li>
        ))}
      </ul>
      {health.bus && (
        <span className="service-board__note">
          {backlog > 0 ? `${backlog} in flight` : "bus idle"}
          {deadLetters > 0 && (
            <strong className="service-board__dead"> · {deadLetters} dead-lettered</strong>
          )}
        </span>
      )}
      {health.degraded.length > 0 && (
        <span className="service-board__alert" role="status">
          <Warning aria-hidden="true" weight="bold" />
          Degraded: {health.degraded.join(", ")}. Restart with{" "}
          <code>scripts/launch_platform.py --only &lt;service&gt;</code>
        </span>
      )}
    </div>
  );
}
