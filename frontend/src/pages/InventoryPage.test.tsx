import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { InventoryPage } from "./InventoryPage";

const MOCK_PRODUCTS = [
  {
    id: 1,
    name: "Meadowbrook Whole Milk 1L",
    category: "Dairy",
    unit: "carton",
    regular_price: "3.99",
    unit_cost: "2.20",
    active: true,
  },
];

const MOCK_BATCHES = [
  {
    id: 10,
    product_id: 1,
    batch_code: "DEMO-MILK-001",
    received_date: "2026-11-25",
    expiry_date: "2026-11-29",
    quantity_received: 36,
    quantity_available: 24,
    status: "near_expiry",
    product: MOCK_PRODUCTS[0],
    days_to_expiry: 1,
    computed_status: "CRITICAL" as const,
    is_sellable: true,
    sellability_label: "Sellable",
    reference_date: "2026-11-28",
  },
  {
    id: 11,
    product_id: 1,
    batch_code: "DEMO-MILK-EXP",
    received_date: "2026-11-20",
    expiry_date: "2026-11-26",
    quantity_received: 16,
    quantity_available: 6,
    status: "expired",
    product: MOCK_PRODUCTS[0],
    days_to_expiry: -2,
    computed_status: "EXPIRED" as const,
    is_sellable: false,
    sellability_label: "Not sellable",
    reference_date: "2026-11-28",
  },
];

const MOCK_SUMMARY = {
  reference_date: "2026-11-28",
  total_products: 1,
  total_batches: 2,
  total_active_batches: 1,
  total_near_expiry_units: 24,
  critical_batches: 1,
  near_expiry_batches: 0,
  fresh_batches: 0,
  sold_out_batches: 0,
  expired_batches: 1,
  expired_units: 6,
  fresh_units: 0,
  near_expiry_only_units: 0,
  critical_units: 24,
  recommended_markdowns: 0,
  active_negotiations: 0,
  potential_waste_avoided: null,
  potential_waste_avoided_note: "Available after pricing analysis.",
  is_demo_mode: true,
};

describe("InventoryPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders summary cards, batch statuses, and Not sellable state for expired lots", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/inventory/batches")) {
        const filtered = url.includes("status=EXPIRED")
          ? MOCK_BATCHES.filter((b) => b.computed_status === "EXPIRED")
          : MOCK_BATCHES;
        return { ok: true, json: async () => filtered } as Response;
      }
      if (url.endsWith("/api/products")) {
        return { ok: true, json: async () => MOCK_PRODUCTS } as Response;
      }
      if (url.includes("/api/dashboard/summary")) {
        return { ok: true, json: async () => MOCK_SUMMARY } as Response;
      }
      throw new Error(`Unexpected URL: ${url}`);
    });

    render(
      <MemoryRouter>
        <InventoryPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getAllByText("DEMO-MILK-001").length).toBeGreaterThan(0);
      expect(screen.getAllByText("DEMO-MILK-EXP").length).toBeGreaterThan(0);
    });

    expect(screen.getAllByText("Not sellable").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Expired 2 days ago").length).toBeGreaterThan(0);

    // Filter by Expired status pill
    fireEvent.click(screen.getByRole("button", { name: "Expired" }));

    await waitFor(() => {
      expect(screen.queryByText("DEMO-MILK-001")).not.toBeInTheDocument();
      expect(screen.getAllByText("DEMO-MILK-EXP").length).toBeGreaterThan(0);
    });
  });

  it("shows API error state when inventory fetch fails", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("API offline"));

    render(
      <MemoryRouter>
        <InventoryPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("API offline");
      expect(screen.getByRole("button", { name: /Retry/i })).toBeInTheDocument();
    });
  });
});
