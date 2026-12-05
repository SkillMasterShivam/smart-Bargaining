import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const HEALTH_PAYLOAD = {
  status: "ok",
  app_name: "BargainIQ",
  version: "0.1.0",
  environment: "development",
  database: "connected",
  timestamp: "2026-11-28T00:00:00Z",
};

const SUMMARY_PAYLOAD = {
  reference_date: "2026-11-28",
  total_products: 7,
  total_batches: 9,
  total_active_batches: 6,
  total_near_expiry_units: 78,
  critical_batches: 2,
  near_expiry_batches: 2,
  fresh_batches: 2,
  sold_out_batches: 1,
  expired_batches: 2,
  expired_units: 15,
  fresh_units: 77,
  near_expiry_only_units: 40,
  critical_units: 38,
  recommended_markdowns: 0,
  active_negotiations: 0,
  potential_waste_avoided: null,
  potential_waste_avoided_note: "Available after pricing analysis.",
  is_demo_mode: true,
};

describe("BargainIQ Dashboard Shell", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders title, subtitle, demo notice, DB-backed KPIs, and healthy backend badge", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/health")) {
        return {
          ok: true,
          json: async () => HEALTH_PAYLOAD,
        } as Response;
      }
      if (url.includes("/api/dashboard/summary")) {
        return {
          ok: true,
          json: async () => SUMMARY_PAYLOAD,
        } as Response;
      }
      throw new Error(`Unexpected fetch URL: ${url}`);
    });

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );

    expect(screen.getByRole("heading", { name: "BargainIQ" })).toBeInTheDocument();
    expect(
      screen.getByText(
        "AI-assisted dynamic pricing and safe bulk negotiation for near-expiry inventory.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Demo mode: inventory records are synthetic. AI recommendations are not yet active.",
      ),
    ).toBeInTheDocument();

    expect(screen.getByRole("link", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Inventory" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Pricing" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Negotiations" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Analytics" })).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText(/Backend Healthy/i)).toBeInTheDocument();
      expect(screen.getByText("78")).toBeInTheDocument();
      expect(screen.getByText("Available after pricing analysis.")).toBeInTheDocument();
      expect(screen.getByText("Pricing engine pending.")).toBeInTheDocument();
      expect(screen.getByText("Negotiation engine pending.")).toBeInTheDocument();
    });
  });

  it("shows unreachable state when backend health check fails", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Network error"));

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("Backend Unreachable")).toBeInTheDocument();
    });
  });
});
