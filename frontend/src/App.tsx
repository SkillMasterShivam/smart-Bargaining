import { useCallback, useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import type { HealthState } from "./components/HealthBadge";
import { Layout } from "./components/Layout";
import { fetchBackendHealth } from "./lib/api";
import { DashboardPage } from "./pages/DashboardPage";
import { InventoryPage } from "./pages/InventoryPage";
import {
  AnalyticsPage,
  NegotiationsPage,
  PricingPage,
} from "./pages/SectionPages";

export function App() {
  const [health, setHealth] = useState<HealthState>({ kind: "loading" });

  const loadHealth = useCallback(async (signal?: AbortSignal) => {
    setHealth({ kind: "loading" });
    try {
      const data = await fetchBackendHealth(signal);
      setHealth({ kind: "healthy", data });
    } catch (error) {
      if (signal?.aborted) {
        return;
      }
      const message =
        error instanceof Error ? error.message : "Unable to reach BargainIQ backend.";
      setHealth({ kind: "error", message });
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadHealth(controller.signal);
    return () => controller.abort();
  }, [loadHealth]);

  return (
    <Routes>
      <Route element={<Layout health={health} onRefreshHealth={() => void loadHealth()} />}>
        <Route path="/" element={<DashboardPage health={health} />} />
        <Route path="/inventory" element={<InventoryPage />} />
        <Route path="/pricing" element={<PricingPage />} />
        <Route path="/negotiations" element={<NegotiationsPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export default App;
