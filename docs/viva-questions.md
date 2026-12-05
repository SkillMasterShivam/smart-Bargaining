# Viva Questions and Answers

1. **Why this problem?** Perishable stock has time-sensitive recovery decisions and waste risk.
2. **Why Favorita?** It provides real historical grocery sales suitable for a local demand-model exercise.
3. **Why synthetic expiry data?** Favorita does not include lot expiry or on-hand inventory; we keep those demo records separate.
4. **Why chronological splitting?** Future dates must not leak into training.
5. **Why not random splitting?** It would overstate time-series performance through future leakage.
6. **What model result is reported?** One selected-series holdout: ML MAE 1.3233, RMSE 1.6494, WAPE 0.4519.
7. **What is MAE?** Mean absolute prediction error in demand units.
8. **What is RMSE?** Root mean square error, which penalizes larger errors more.
9. **What is WAPE?** Total absolute error divided by total actual demand.
10. **Why a baseline?** It establishes whether ML improves on a simple recent-history forecast.
11. **Why not reinforcement learning?** There is no safe, sufficiently rich interaction/reward data for it in this project.
12. **Why is elasticity not learned?** The chosen data and scope do not support causal price-response claims.
13. **How is pricing safe?** Expired/sold-out batches are blocked and Decimal policy floors apply.
14. **Why policy-based negotiation?** It is inspectable and controllable with limited data.
15. **How is the floor protected?** Every offer compares against a locked minimum allowed price.
16. **How is double reservation prevented?** Accepted sessions are idempotent and stock is checked during reservation.
17. **What makes it AI/ML?** The offline model forecasts historical demand; rules safely consume forecast provenance.
18. **Is Analytics actual revenue?** No; operational values are labelled estimates and reservations.
19. **Can it process payments?** No.
20. **Can it validate food safety?** No; it is not food-safety guidance.
21. **Main limitation?** One historical series and synthetic operational data.
22. **How can it become real?** Validate with retailer data, safety processes, richer evaluation, and secure integrations.
