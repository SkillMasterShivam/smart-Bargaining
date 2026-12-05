import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PricingPage } from "./SectionPages";

const batch = { id: 1, product_id: 1, batch_code: "DEMO-MILK-001", received_date: "2026-11-25", expiry_date: "2026-11-29", quantity_received: 20, quantity_available: 12, status: "near_expiry", product: { id: 1, name: "Demo milk", category: "Dairy", unit: "carton", regular_price: "4.00", unit_cost: "2.00", active: true }, days_to_expiry: 1, computed_status: "CRITICAL" as const, is_sellable: true, sellability_label: "Sellable", reference_date: "2026-11-28" };
const recommendation = { id: 7, inventory_batch_id: 1, batch_code: "DEMO-MILK-001", product_name: "Demo milk", regular_price: "4.00", recommended_price: "3.20", minimum_allowed_price: "2.40", discount_percentage: "20", forecast: { expected_daily_demand: 6, forecast_source: "synthetic_demo" as const, created_at: "2026-11-28T00:00:00Z", available: true, note: "Synthetic demo forecast" }, expected_units_sold: 12, expected_unsold_units: 0, expected_revenue: "38.40", expected_net_recovery: "14.40", waste_risk: "low" as const, decision_status: "draft" as const, days_to_expiry: 1, explanation: "Selected policy candidate; does not change the product's selling price.", candidates: [{ candidate_price: "3.20", discount_percentage: "20", projected_daily_demand: 7, projected_sell_through: "14", expected_units_sold: 12, expected_unsold_units: 0, expected_revenue: "38.40", expected_product_cost: "24.00", expected_disposal_cost: "0.00", expected_net_recovery: "14.40" }], created_at: "2026-11-28T00:00:00Z" };

describe("PricingPage", () => {
  afterEach(() => vi.restoreAllMocks());

  it("renders eligible and unavailable batches, candidate comparison, source badge, and review action", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes("eligible-batches")) return { ok: true, json: async () => [{ batch, eligible: true, ineligibility_reason: null, forecast: recommendation.forecast }, { batch: { ...batch, id: 2, batch_code: "USER-NO-FORECAST" }, eligible: false, ineligibility_reason: "No compatible configured model mapping", forecast: { ...recommendation.forecast, forecast_source: "unavailable", available: false, expected_daily_demand: null } }] } as Response;
      if (url.includes("/policy")) return { ok: true, json: async () => ({ minimum_margin: "0", maximum_discount: "40", disposal_cost_per_unsold_unit: "0.00", demand_lift_per_discount_percent: "0.0125", candidate_discounts: ["0", "20", "40"], note: "Policy assumption" }) } as Response;
      if (url.includes("/recommendations/generate")) return { ok: true, json: async () => recommendation } as Response;
      if (url.includes("/recommendations/7/approve")) return { ok: true, json: async () => ({ ...recommendation, decision_status: "approved" }) } as Response;
      if (url.includes("/recommendations")) return { ok: true, json: async () => [] } as Response;
      throw new Error(`Unexpected ${url} ${init?.method}`);
    });
    render(<PricingPage />);
    await waitFor(() => expect(screen.getByText("DEMO-MILK-001")).toBeInTheDocument());
    expect(screen.getByText(/unavailable — no compatible/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Generate" }));
    await waitFor(() => expect(screen.getByText("Candidate comparison")).toBeInTheDocument());
    expect(screen.getAllByText("synthetic demo").length).toBeGreaterThan(0);
    expect(screen.getAllByText("3.20").length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: /Approve for review/i }));
    await waitFor(() => expect(screen.getByText(/Recommendation #7 · approved/i)).toBeInTheDocument());
  });
});
