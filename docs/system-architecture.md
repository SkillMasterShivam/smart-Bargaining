# System Architecture

```mermaid
flowchart LR
  UI[React + TypeScript + Tailwind frontend] --> API[FastAPI HTTP API]
  API --> INV[Inventory / expiry service]
  API --> PRICE[Pricing policy service]
  API --> NEG[Negotiation policy service]
  API --> ANA[Analytics read models]
  INV --> DB[(SQLite runtime database)]
  PRICE --> DB
  NEG --> DB
  ANA --> DB
  RAW[Locally supplied Favorita CSV files] --> PREP[Offline ML preparation]
  PREP --> TRAIN[Offline chronological training/evaluation]
  TRAIN --> ART[Model artifact, metrics, holdout chart]
  ART --> API
```

The runtime application uses SQLite for products, batches, synthetic daily sales, recommendations, and negotiation audit records. Offline ML preparation and training consume only locally supplied Favorita data and create artifacts under `ml/`; they do not write real retailer outcomes into the runtime database. Synthetic `DEMO-*` inventory is separate from historical Favorita model evaluation.
