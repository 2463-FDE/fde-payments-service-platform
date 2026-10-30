import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { bootstrapFixture, paymentDetailFixture, platformHealthFixture } from "./test/fixtures";

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("Morrowfield app shell", () => {
  beforeEach(() => {
    window.history.replaceState({}, "", "/?view=initiate");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/api/bootstrap")) return jsonResponse(bootstrapFixture);
        if (url.includes("/api/platform/health")) return jsonResponse(platformHealthFixture);
        if (url.endsWith("/api/payments") && init?.method === "POST") {
          return jsonResponse(paymentDetailFixture.payment, 201);
        }
        if (url.includes("/api/payments/pay_example")) return jsonResponse(paymentDetailFixture);
        throw new Error(`Unexpected request: ${url}`);
      }),
    );
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("renders labelled payment fields and the first-days permission state", async () => {
    const user = userEvent.setup();
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Open a payment docket" })).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: /Source account/ })).toBeEnabled();
    expect(screen.getByRole("textbox", { name: /Idempotency key/ })).toBeEnabled();

    await user.selectOptions(screen.getByLabelText("Demo role"), "auditor");
    await waitFor(() => expect(screen.getByText(/auditor role can inspect evidence/)).toBeInTheDocument());
    expect(screen.getByRole("button", { name: "Initiate payment" })).toBeDisabled();
  });

  it("opens the created payment without losing the selected docket", async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole("heading", { name: "Open a payment docket" });

    await user.click(screen.getByRole("button", { name: "Initiate payment" }));

    expect(await screen.findByRole("heading", { name: "Payment proof lane" })).toBeInTheDocument();
    expect(screen.getByText("Harbor Tool Supply")).toBeInTheDocument();
    expect(new URLSearchParams(window.location.search).get("view")).toBe("proof");
  });

  it("shows the four local processes on the service board", async () => {
    render(<App />);
    expect(await screen.findByLabelText("Local service processes")).toBeInTheDocument();
    expect(screen.getByText("Ledger")).toBeInTheDocument();
    expect(screen.getByText("Event bus")).toBeInTheDocument();
    expect(screen.getByText(/bus idle/)).toBeInTheDocument();
  });

  it("stores the selected task in the URL", async () => {
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole("heading", { name: "Open a payment docket" });

    await user.click(screen.getByRole("button", { name: "Change desk" }));
    expect(new URLSearchParams(window.location.search).get("view")).toBe("briefs");
  });
});
