import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AnalyticsPage } from "./SectionPages";

const json = (body: unknown) => ({ ok: true, json: async () => body }) as Response;

describe("AnalyticsPage", () => {
  afterEach(() => vi.restoreAllMocks());

  it("loads live analytics sections and changes the selected pricing comparison", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/overview")) return json({ active_inventory_batches: 2, near_expiry_units: 9, expired_units: 1, total_generated_pricing_recommendations: 3, approved_pricing_recommendations: 1, negotiation_sessions_by_status: { accepted: 1, countered: 1 }, accepted_negotiation_reservations: 1, reserved_inventory_quantity: 3, note: "Operational demo analytics are estimates." });
      if (url.includes("negotiation-summary")) return json({ total_sessions: 2, accepted_sessions: 1, acceptance_rate: 0.5, total_units_reserved: 3, average_accepted_quantity: 3, average_agreed_unit_price: "4.20", average_negotiation_rounds: 1.5, status_distribution: { accepted: 1, countered: 1 }, note: "Accepted negotiations are inventory reservations only." });
      if (url.includes("model-performance")) return json({ available: true, source_dataset: "Favorita", number_of_series: 2, train_date_range: { start: "2016-01-01" }, test_date_range: { start: "2017-01-01" }, metrics: { selected: { mae: 1.2, rmse: 2.3, wape: 0.1 } }, note: "Historical evaluation" });
      if (url.includes("eligible-batches")) return json([{ batch_id: 1, product: "Milk", batch_code: "M1", quantity_available: 9, days_to_expiry: 1, regular_price: "5.00", target_price: "4.00", floor_price: "3.00", forecast_source: "synthetic_demo" }, { batch_id: 2, product: "Yogurt", batch_code: "Y1", quantity_available: 4, days_to_expiry: 2, regular_price: "6.00", target_price: "4.80", floor_price: "3.60", forecast_source: "synthetic_demo" }]);
      if (url.includes("pricing-comparison")) return json({ label: "Estimated scenario comparison — not actual store performance.", methodology_note: "Same assumptions.", strategies: [{ strategy: "Static pricing", candidate_price: "5.00", discount_percentage: "0", expected_units_sold: 2, expected_unsold_units: 7, expected_revenue: "10.00", expected_net_recovery: "5.00", estimated_waste_risk: "high" }, { strategy: "Fixed markdown baseline", candidate_price: "4.00", discount_percentage: "20", expected_units_sold: 5, expected_unsold_units: 4, expected_revenue: "20.00", expected_net_recovery: "10.00", estimated_waste_risk: "medium" }, { strategy: "BargainIQ dynamic recommendation", candidate_price: "3.80", discount_percentage: "24", expected_units_sold: 7, expected_unsold_units: 2, expected_revenue: "26.60", expected_net_recovery: "12.00", estimated_waste_risk: "low" }] });
      throw new Error(`Unexpected ${url}`);
    });
    render(<AnalyticsPage />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading analytics");
    await waitFor(() => expect(screen.getByText("Active batches")).toBeInTheDocument());
    expect(screen.getByText("Estimated scenario comparison — not actual store performance.")).toBeInTheDocument();
    expect(screen.getByLabelText("Estimated net recovery chart")).toBeInTheDocument();
    expect(screen.getByText("Demand-model evaluation on selected historical data. This is not live store validation.")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Analytics batch"), { target: { value: "2" } });
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining("batch_id=2"), expect.anything()));
  });
});
