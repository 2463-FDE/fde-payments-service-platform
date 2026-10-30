import type {
  Bootstrap,
  Payment,
  PaymentDetail,
  PlatformHealth,
  Reconciliation,
  Role,
  Simulation,
} from "./models";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, role: Role, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("X-Demo-Role", role);
  if (init?.body) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...init, headers });
  if (!response.ok) {
    const payload = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new ApiError(response.status, payload.detail ?? `Request failed with ${response.status}.`);
  }
  return response.json() as Promise<T>;
}

export function loadBootstrap(role: Role): Promise<Bootstrap> {
  return request<Bootstrap>("/api/bootstrap", role);
}

export function loadPayment(paymentId: string, role: Role): Promise<PaymentDetail> {
  return request<PaymentDetail>(`/api/payments/${paymentId}`, role);
}

export function loadPlatformHealth(role: Role): Promise<PlatformHealth> {
  return request<PlatformHealth>("/api/platform/health", role);
}

export interface CreatePaymentInput {
  fromAccountId: string;
  beneficiaryName: string;
  beneficiaryAccountMasked: string;
  amount: string;
  memo: string;
  simulation: Simulation;
  idempotencyKey: string;
}

export function createPayment(input: CreatePaymentInput, role: Role): Promise<Payment> {
  return request<Payment>("/api/payments", role, {
    method: "POST",
    headers: { "Idempotency-Key": input.idempotencyKey },
    body: JSON.stringify({
      from_account_id: input.fromAccountId,
      beneficiary_name: input.beneficiaryName,
      beneficiary_account_masked: input.beneficiaryAccountMasked,
      amount: input.amount,
      memo: input.memo,
      simulation: input.simulation,
    }),
  });
}

export function runCycle(role: Role): Promise<Record<string, number>> {
  return request<Record<string, number>>("/api/operations/cycle", role, { method: "POST" });
}

export function replayEvent(eventId: string, role: Role): Promise<unknown> {
  return request(`/api/events/${encodeURIComponent(eventId)}/replay`, role, {
    method: "POST",
    headers: { "X-Confirm-Replay": "replay-local-event" },
  });
}

export function resolveException(
  reconciliationId: string,
  note: string,
  role: Role,
): Promise<Reconciliation> {
  return request<Reconciliation>(`/api/reconciliation/${reconciliationId}/resolve`, role, {
    method: "POST",
    body: JSON.stringify({ note }),
  });
}
