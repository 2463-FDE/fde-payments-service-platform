import type { Bootstrap, PaymentDetail, PlatformHealth } from "../models";

export const bootstrapFixture: Bootstrap = {
  fictional: true,
  product: "Morrowfield Payment Control",
  bank: "Morrowfield Regional Bank",
  role: "operator",
  roles: ["operator", "reconciliation-analyst", "auditor"],
  accounts: [
    {
      accountId: "acct-1",
      displayName: "Operating account 2048",
      customerName: "North Pier Bicycle Works",
      available: { cents: 2487532, currency: "USD", display: "$24,875.32" },
      status: "open",
    },
  ],
  payments: [],
  exceptions: [],
  eventStats: { pending: 0, retry: 0, processed: 0, dead_letter: 0 },
  changeBriefs: [],
};

export const platformHealthFixture: PlatformHealth = {
  fictional: true,
  services: {
    "payment-gateway": { status: "up", detail: "this process" },
    ledger: { status: "up", detail: "ledger-internal-v1" },
    reconciliation: { status: "up", detail: "reconciliation-internal-v1" },
    "event-bus": { status: "up", detail: "sqlite-fixture-not-kafka" },
  },
  bus: {
    transport: "sqlite-fixture-not-kafka",
    events: 3,
    deliveries: { available: 0, leased: 0, acked: 5, dead_letter: 0 },
    consumers: {},
  },
  degraded: [],
};

export const paymentDetailFixture: PaymentDetail = {
  payment: {
    paymentId: "pay_example",
    idempotencyKey: "local-key-1234",
    fromAccountId: "acct-1",
    beneficiaryName: "Harbor Tool Supply",
    beneficiaryAccountMasked: "****6104",
    amount: { cents: 18425, currency: "USD", display: "$184.25" },
    memoDisplay: "Fixture order",
    simulation: "standard",
    state: "settled",
    failureReason: null,
    createdAt: "2026-10-30T10:00:00Z",
    updatedAt: "2026-10-30T10:00:01Z",
    idempotentReplay: false,
    sourceSystem: "payment-control",
    legacyReference: null,
    schemaRev: 2,
  },
  events: [],
  journal: null,
  reconciliation: null,
  dependencies: { "event-bus": "up", ledger: "up", reconciliation: "up" },
};
