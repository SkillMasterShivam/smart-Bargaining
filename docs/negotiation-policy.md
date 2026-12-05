# Negotiation Policy

BargainIQ is a deterministic policy agent, not a chatbot, legal contract, payment system, or autonomous seller. A session locks the latest pricing recommendation's target and floor, regular price, quantity, expiry context, forecast provenance, and three buyer-offer-round limit.

Offers below the locked floor, for unavailable quantity, expired, sold-out, cancelled, or closed batches are rejected. Offers at or above the deterministic acceptance threshold reserve inventory at no more than the locked target or regular price. Other floor-safe offers receive a counter between floor and target; urgency, requested-quantity share, and round count only affect this documented concession calculation.

Accepted sessions atomically reduce batch availability once and record the agreed quantity/unit price. This is an inventory reservation only: no payment, shipment, legal agreement, or completed sale is implied. Favorita data does not supply negotiation behavior or elasticity; demo forecasts remain synthetic.
