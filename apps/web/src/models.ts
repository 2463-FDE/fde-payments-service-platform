export type Role = "operator" | "reconciliation-analyst" | "auditor";
export type View = "initiate" | "proof" | "exceptions" | "briefs";
export type Simulation =
  | "standard"
  | "ledger-timeout-once"
  | "clearing-amount-mismatch";

export interface Money {
  cents: number;
  currency: string;
  display: string;
}

export interface Account {
  accountId: string;
  displayName: string;
  customerName: string;
  available: Money;
  status: string;
}

export interface Payment {
  paymentId: string;
  idempotencyKey: string;
  fromAccountId: string;
  beneficiaryName: string;
  beneficiaryAccountMasked: string;
  amount: Money;
  memoDisplay: string;
  simulation: Simulation;
  state: string;
  failureReason: string | null;
  createdAt: string;
  updatedAt: string;
  idempotentReplay: boolean;
  sourceSystem: "payment-control" | "teller-import";
  legacyReference: string | null;
  schemaRev: number;
}

export type DependencyState = "up" | "down";

export interface ServiceStatus {
  status: DependencyState;
  detail: string;
}

export interface PlatformHealth {
  fictional: boolean;
  services: Record<string, ServiceStatus>;
  bus: {
    transport: string;
    events: number;
    deliveries: Record<string, number>;
    consumers: Record<string, Record<string, number>>;
  } | null;
  degraded: string[];
}

export interface EventRecord {
  eventId: string;
  topic: string;
  eventKey: string;
  payload: Record<string, unknown>;
  metadata: Record<string, unknown>;
  status: string;
  attempts: number;
  createdAt: string;
  lastError: string | null;
}

export interface JournalLine {
  accountCode: string;
  direction: "debit" | "credit";
  amount: Money;
}

export interface Journal {
  journalId: string;
  paymentId: string;
  sourceEventId: string;
  currency: string;
  createdAt: string;
  debit: Money;
  credit: Money;
  balanced: boolean;
  lines: JournalLine[];
}

export interface Reconciliation {
  reconciliationId: string;
  paymentId: string;
  journalId: string;
  clearingReference: string;
  expected: Money;
  clearing: Money;
  difference: Money;
  state: string;
  reason: string | null;
  resolutionNoteDisplay: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface ChangeBrief {
  id: string;
  week: number;
  fictional: boolean;
  title: string;
  requester: { name: string; role: string; fictional: boolean };
  sourceObjectives: string[];
  request: string;
  constraints: string[];
  ambiguity: string[];
  pushback: string;
  simulatedReply: { availableAfterSeconds: number; from: string; body: string };
  formativeCoaching: string[];
  acceptanceEvidence: string[];
  ownerSeams: string[];
  stretch?: string[];
  sourceFile: string;
}

export interface Bootstrap {
  fictional: boolean;
  product: string;
  bank: string;
  role: Role;
  roles: Role[];
  accounts: Account[];
  payments: Payment[];
  exceptions: Reconciliation[];
  eventStats: Record<string, number>;
  changeBriefs: ChangeBrief[];
}

export interface PaymentDetail {
  payment: Payment;
  events: EventRecord[];
  journal: Journal | null;
  reconciliation: Reconciliation | null;
  dependencies?: Record<string, DependencyState>;
}
