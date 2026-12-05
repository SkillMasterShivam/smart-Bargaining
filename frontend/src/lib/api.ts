export interface HealthStatusResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  database: string;
  timestamp: string;
}

export type ComputedInventoryStatus =
  | "FRESH"
  | "NEAR_EXPIRY"
  | "CRITICAL"
  | "EXPIRED"
  | "SOLD_OUT";

export interface Product {
  id: number;
  name: string;
  category: string;
  unit: string;
  regular_price: string;
  unit_cost: string;
  active: boolean;
}

export interface ProductCreateInput {
  name: string;
  category: string;
  unit: string;
  regular_price: string;
  unit_cost: string;
  active: boolean;
}

export interface InventoryBatch {
  id: number;
  product_id: number;
  batch_code: string;
  received_date: string;
  expiry_date: string;
  quantity_received: number;
  quantity_available: number;
  status: string;
  product: Product;
  days_to_expiry: number;
  computed_status: ComputedInventoryStatus;
  is_sellable: boolean;
  sellability_label: string;
  reference_date: string;
}

export interface InventoryBatchCreateInput {
  product_id: number;
  batch_code: string;
  received_date: string;
  expiry_date: string;
  quantity_received: number;
  quantity_available: number;
}

export interface BatchQueryParams {
  status?: ComputedInventoryStatus | "";
  product_id?: number;
  search?: string;
  sort_by?: "expiry_date" | "quantity_available" | "product_name";
  sort_order?: "asc" | "desc";
}

export interface DashboardSummary {
  reference_date: string;
  total_products: number;
  total_batches: number;
  total_active_batches: number;
  total_near_expiry_units: number;
  critical_batches: number;
  near_expiry_batches: number;
  fresh_batches: number;
  sold_out_batches: number;
  expired_batches: number;
  expired_units: number;
  fresh_units: number;
  near_expiry_only_units: number;
  critical_units: number;
  recommended_markdowns: number;
  active_negotiations: number;
  potential_waste_avoided: string | null;
  potential_waste_avoided_note: string;
  is_demo_mode: boolean;
}

export type ForecastSource = "model" | "historical_baseline" | "synthetic_demo" | "unavailable";

export interface ForecastEstimate {
  expected_daily_demand: number | null;
  forecast_source: ForecastSource;
  created_at: string;
  available: boolean;
  note: string;
}

export interface PricingPolicy {
  minimum_margin: string;
  maximum_discount: string;
  disposal_cost_per_unsold_unit: string;
  demand_lift_per_discount_percent: string;
  candidate_discounts: string[];
  note: string;
}

export interface PricingCandidate {
  candidate_price: string;
  discount_percentage: string;
  projected_daily_demand: number;
  projected_sell_through: string;
  expected_units_sold: number;
  expected_unsold_units: number;
  expected_revenue: string;
  expected_product_cost: string;
  expected_disposal_cost: string;
  expected_net_recovery: string;
}

export interface PricingEligibleBatch {
  batch: InventoryBatch;
  eligible: boolean;
  ineligibility_reason: string | null;
  forecast: ForecastEstimate;
}

export interface PricingRecommendation {
  id: number;
  inventory_batch_id: number;
  batch_code: string;
  product_name: string;
  regular_price: string;
  recommended_price: string;
  minimum_allowed_price: string;
  discount_percentage: string;
  forecast: ForecastEstimate;
  expected_units_sold: number;
  expected_unsold_units: number;
  expected_revenue: string;
  expected_net_recovery: string;
  waste_risk: "low" | "medium" | "high" | "critical";
  decision_status: "draft" | "approved" | "rejected";
  days_to_expiry: number;
  explanation: string;
  candidates: PricingCandidate[];
  created_at: string;
}

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (typeof configured === "string" && configured.trim().length > 0) {
    return configured.trim().replace(/\/+$/, "");
  }
  return DEFAULT_API_BASE_URL;
}

async function extractErrorMessage(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as {
      detail?: string | Array<{ msg?: string; loc?: Array<string | number> }>;
    };
    if (typeof body.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      return body.detail
        .map((item) => {
          const field = item.loc ? item.loc[item.loc.length - 1] : undefined;
          const msg = item.msg ?? "Invalid value";
          return field ? `${String(field)}: ${msg}` : msg;
        })
        .join("; ");
    }
  } catch {
    // Ignore non-JSON error bodies and fall back to status text.
  }
  return `Request failed with HTTP ${response.status}`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });

  if (!response.ok) {
    throw new Error(await extractErrorMessage(response));
  }

  return (await response.json()) as T;
}

export async function fetchBackendHealth(signal?: AbortSignal): Promise<HealthStatusResponse> {
  return requestJson<HealthStatusResponse>("/health", { method: "GET", signal });
}

export async function fetchDashboardSummary(signal?: AbortSignal): Promise<DashboardSummary> {
  return requestJson<DashboardSummary>("/api/dashboard/summary", { method: "GET", signal });
}

export async function fetchProducts(signal?: AbortSignal): Promise<Product[]> {
  return requestJson<Product[]>("/api/products", { method: "GET", signal });
}

export async function createProduct(payload: ProductCreateInput): Promise<Product> {
  return requestJson<Product>("/api/products", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchInventoryBatches(
  params: BatchQueryParams = {},
  signal?: AbortSignal,
): Promise<InventoryBatch[]> {
  const searchParams = new URLSearchParams();
  if (params.status) {
    searchParams.set("status", params.status);
  }
  if (params.product_id) {
    searchParams.set("product_id", String(params.product_id));
  }
  if (params.search && params.search.trim().length > 0) {
    searchParams.set("search", params.search.trim());
  }
  if (params.sort_by) {
    searchParams.set("sort_by", params.sort_by);
  }
  if (params.sort_order) {
    searchParams.set("sort_order", params.sort_order);
  }

  const query = searchParams.toString();
  const path = query ? `/api/inventory/batches?${query}` : "/api/inventory/batches";
  return requestJson<InventoryBatch[]>(path, { method: "GET", signal });
}

export async function fetchInventoryBatch(
  batchId: number,
  signal?: AbortSignal,
): Promise<InventoryBatch> {
  return requestJson<InventoryBatch>(`/api/inventory/batches/${batchId}`, {
    method: "GET",
    signal,
  });
}

export async function createInventoryBatch(
  payload: InventoryBatchCreateInput,
): Promise<InventoryBatch> {
  return requestJson<InventoryBatch>("/api/inventory/batches", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function adjustBatchQuantity(
  batchId: number,
  quantityAvailable: number,
): Promise<InventoryBatch> {
  return requestJson<InventoryBatch>(`/api/inventory/batches/${batchId}/quantity`, {
    method: "PATCH",
    body: JSON.stringify({ quantity_available: quantityAvailable }),
  });
}

export async function fetchPricingPolicy(signal?: AbortSignal): Promise<PricingPolicy> {
  return requestJson<PricingPolicy>("/api/pricing/policy", { method: "GET", signal });
}

export async function fetchPricingEligibleBatches(signal?: AbortSignal): Promise<PricingEligibleBatch[]> {
  return requestJson<PricingEligibleBatch[]>("/api/pricing/eligible-batches", { method: "GET", signal });
}

export async function fetchPricingRecommendations(signal?: AbortSignal): Promise<PricingRecommendation[]> {
  return requestJson<PricingRecommendation[]>("/api/pricing/recommendations", { method: "GET", signal });
}

export async function generatePricingRecommendation(batchId: number): Promise<PricingRecommendation> {
  return requestJson<PricingRecommendation>("/api/pricing/recommendations/generate", {
    method: "POST",
    body: JSON.stringify({ batch_id: batchId }),
  });
}

export async function reviewPricingRecommendation(
  recommendationId: number,
  action: "approve" | "reject",
): Promise<PricingRecommendation> {
  return requestJson<PricingRecommendation>(`/api/pricing/recommendations/${recommendationId}/${action}`, {
    method: "POST",
  });
}

export interface NegotiationEligibleBatch { batch_id: number; product: string; batch_code: string; quantity_available: number; days_to_expiry: number; regular_price: string; target_price: string; floor_price: string; forecast_source: string; }
export interface NegotiationOffer { actor: string; decision: string; price: string; quantity: number; message: string; reasoning: string; }
export interface NegotiationSession { id: number; batch_id: number; buyer_name: string; requested_quantity: number; status: string; locked_regular_price: string; locked_target_price: string; locked_floor_price: string; buyer_offer_rounds_used: number; maximum_buyer_offer_rounds: number; agreed_unit_price: string | null; agreed_quantity: number | null; policy_version: string; offers: NegotiationOffer[]; }
export async function fetchNegotiationEligibleBatches(): Promise<NegotiationEligibleBatch[]> { return requestJson('/api/negotiations/eligible-batches', { method: 'GET' }); }
export async function createNegotiation(payload: { batch_id: number; buyer_name: string; requested_quantity: number; offered_unit_price: string }): Promise<NegotiationSession> { return requestJson('/api/negotiations/sessions', { method: 'POST', body: JSON.stringify(payload) }); }
export async function acceptCounteroffer(id: number): Promise<NegotiationSession> { return requestJson(`/api/negotiations/sessions/${id}/accept-counteroffer`, { method: 'POST' }); }
export async function cancelNegotiation(id: number): Promise<NegotiationSession> { return requestJson(`/api/negotiations/sessions/${id}/cancel`, { method: 'POST' }); }

export interface AnalyticsOverview { active_inventory_batches: number; near_expiry_units: number; expired_units: number; total_generated_pricing_recommendations: number; approved_pricing_recommendations: number; negotiation_sessions_by_status: Record<string, number>; accepted_negotiation_reservations: number; reserved_inventory_quantity: number; note: string; }
export interface PricingComparisonStrategy { strategy: string; candidate_price: string; discount_percentage: string; expected_units_sold: number; expected_unsold_units: number; expected_revenue: string; expected_net_recovery: string; estimated_waste_risk: string; }
export interface PricingComparison { label: string; methodology_note: string; strategies: PricingComparisonStrategy[]; }
export interface AnalyticsNegotiationSummary { total_sessions: number; accepted_sessions: number; acceptance_rate: number; total_units_reserved: number; average_accepted_quantity: number; average_agreed_unit_price: string | null; average_negotiation_rounds: number; status_distribution: Record<string, number>; note: string; }
export interface ModelPerformance { available: boolean; source_dataset?: string; number_of_series?: number; train_date_range?: Record<string, string>; test_date_range?: Record<string, string>; metrics?: Record<string, Record<string, number>>; holdout_chart_available?: boolean; holdout_chart_url?: string | null; note: string; }
export async function fetchAnalyticsOverview(): Promise<AnalyticsOverview> { return requestJson('/api/analytics/overview', { method: 'GET' }); }
export async function fetchAnalyticsComparison(batchId: number): Promise<PricingComparison> { return requestJson(`/api/analytics/pricing-comparison?batch_id=${batchId}`, { method: 'GET' }); }
export async function fetchAnalyticsNegotiations(): Promise<AnalyticsNegotiationSummary> { return requestJson('/api/analytics/negotiation-summary', { method: 'GET' }); }
export async function fetchModelPerformance(): Promise<ModelPerformance> { return requestJson('/api/analytics/model-performance', { method: 'GET' }); }
