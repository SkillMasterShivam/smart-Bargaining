import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NegotiationsPage } from "./SectionPages";

const eligible = [{ batch_id: 1, product: "Demo milk", batch_code: "DEMO-1", quantity_available: 10, days_to_expiry: 1, regular_price: "5.00", target_price: "4.00", floor_price: "3.00", forecast_source: "synthetic_demo" }, { batch_id: 2, product: "Demo yogurt", batch_code: "DEMO-2", quantity_available: 8, days_to_expiry: 2, regular_price: "6.00", target_price: "4.80", floor_price: "3.60", forecast_source: "synthetic_demo" }];
const session = (status: string, decision: string, rounds = 1) => ({ id: 9, batch_id: 2, buyer_name: "Cafe", requested_quantity: 3, status, locked_regular_price: "6.00", locked_target_price: "4.80", locked_floor_price: "3.60", buyer_offer_rounds_used: rounds, maximum_buyer_offer_rounds: 3, agreed_unit_price: status === "accepted" ? "4.20" : null, agreed_quantity: status === "accepted" ? 3 : null, policy_version: "negotiation-v1", offers: [{ actor: "buyer", decision: "offer", price: "4.00", quantity: 3, message: "Buyer opening offer.", reasoning: "Buyer supplied offer." }, { actor: "seller_agent", decision, price: "4.20", quantity: 3, message: status === "rejected" ? "Maximum buyer-offer rounds reached; no inventory was reserved." : "Seller policy response.", reasoning: status === "rejected" ? "Round limit reached." : "Deterministic urgency, quantity, and round concession." }] });
const json = (body: unknown, ok = true) => ({ ok, status: ok ? 200 : 422, json: async () => body }) as Response;

describe("NegotiationsPage", () => {
  afterEach(() => vi.restoreAllMocks());

  it("shows loading and the honest empty eligible-batch state", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(json([]));
    render(<NegotiationsPage />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading eligible batches");
    await waitFor(() => expect(screen.getByText(/No sellable batches/i)).toBeInTheDocument());
    expect(screen.getByText(/Reservation only/i)).toBeInTheDocument();
  });

  it("validates fields, selects a batch, creates a counteroffer, and accepts it", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes("eligible-batches")) return json(eligible);
      if (url.includes("accept-counteroffer")) return json(session("accepted", "accept"));
      if (url.endsWith("/api/negotiations/sessions")) {
        expect(init?.method).toBe("POST");
        expect(JSON.parse(String(init?.body))).toMatchObject({ batch_id: 2, buyer_name: "Cafe", requested_quantity: 3, offered_unit_price: "4.00" });
        return json(session("countered", "counter"));
      }
      throw new Error(`Unexpected ${url}`);
    });
    render(<NegotiationsPage />);
    await waitFor(() => expect(screen.getByLabelText("Eligible batch")).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /Submit buyer offer/i }));
    expect(screen.getByRole("alert")).toHaveTextContent("Buyer name is required");
    fireEvent.change(screen.getByLabelText("Buyer name"), { target: { value: "Cafe" } });
    fireEvent.change(screen.getByLabelText("Requested quantity"), { target: { value: "0" } });
    fireEvent.click(screen.getByRole("button", { name: /Submit buyer offer/i }));
    expect(screen.getByRole("alert")).toHaveTextContent("Requested quantity");
    fireEvent.change(screen.getByLabelText("Requested quantity"), { target: { value: "3" } });
    fireEvent.click(screen.getByRole("button", { name: /Submit buyer offer/i }));
    expect(screen.getByRole("alert")).toHaveTextContent("Offered unit price");
    fireEvent.change(screen.getByLabelText("Eligible batch"), { target: { value: "2" } });
    fireEvent.change(screen.getByLabelText("Offered unit price"), { target: { value: "4.00" } });
    fireEvent.click(screen.getByRole("button", { name: /Submit buyer offer/i }));
    await waitFor(() => expect(screen.getByText(/Negotiation #9 · countered/i)).toBeInTheDocument());
    expect(screen.getByText(/Deterministic urgency/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Accept seller counteroffer/i }));
    await waitFor(() => expect(screen.getByText(/Accepted inventory reservation/i)).toBeInTheDocument());
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("renders rejected round-limit and cancelled states, and reports API failures", async () => {
    let createResult: Response = json(session("rejected", "reject", 3));
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("eligible-batches")) return json(eligible);
      if (url.endsWith("/api/negotiations/sessions")) return createResult;
      throw new Error(`Unexpected ${url}`);
    });
    const view = render(<NegotiationsPage />);
    await waitFor(() => expect(screen.getByLabelText("Buyer name")).toBeInTheDocument());
    fireEvent.change(screen.getByLabelText("Buyer name"), { target: { value: "Cafe" } }); fireEvent.change(screen.getByLabelText("Offered unit price"), { target: { value: "4.00" } }); fireEvent.click(screen.getByRole("button", { name: /Submit buyer offer/i }));
    await waitFor(() => expect(screen.getByText(/Offer rejected. No inventory was reserved/i)).toBeInTheDocument());
    expect(screen.getByText(/Maximum buyer-offer rounds reached/i)).toBeInTheDocument();
    view.unmount();
    createResult = json(session("cancelled", "offer"));
    const cancelledView = render(<NegotiationsPage />);
    await waitFor(() => expect(screen.getByLabelText("Buyer name")).toBeInTheDocument());
    fireEvent.change(screen.getByLabelText("Buyer name"), { target: { value: "Cafe" } }); fireEvent.change(screen.getByLabelText("Offered unit price"), { target: { value: "4.00" } }); fireEvent.click(screen.getByRole("button", { name: /Submit buyer offer/i }));
    await waitFor(() => expect(screen.getByText(/Negotiation cancelled. No inventory was reserved/i)).toBeInTheDocument());
    cancelledView.unmount();
    createResult = json({ detail: "Pricing recommendation is unavailable." }, false);
    render(<NegotiationsPage />);
    await waitFor(() => expect(screen.getByLabelText("Buyer name")).toBeInTheDocument());
    fireEvent.change(screen.getByLabelText("Buyer name"), { target: { value: "Cafe" } }); fireEvent.change(screen.getByLabelText("Offered unit price"), { target: { value: "4.00" } }); fireEvent.click(screen.getByRole("button", { name: /Submit buyer offer/i }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Pricing recommendation is unavailable"));
  });
});
