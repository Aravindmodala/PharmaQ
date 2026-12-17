# PharmaIQ — Architecture Overview

Status: Proposed MVP architecture. ProfitMaker export schemas and data volumes are pending validation.

```mermaid
flowchart TB
    subgraph SOURCE["01 — Data Sources"]
        PM["ProfitMaker ERP"]
        EX["Excel Reports"]
        EXT["External Pharmacy Data - Future"]
        PM --> EX
    end
    subgraph LOCAL["02 — Local Processing Environment"]
        IN["Incoming Directory"]
        ARCH["Original Excel Archive"]
        BACKUP["Secure Off-site Backup"]
        SCH["Windows Task Scheduler"]
        subgraph ETL["Python ETL Engine"]
            E["Extract - Pandas / openpyxl"]
            LOADB["Transactional Bronze Load"]
            READ["Read Bronze Records"]
            P["Data Profiling"]
            T["Clean and Normalize"]
            V["Schema and Business Validation"]
            S["Staging and Deduplication"]
            R{"Financial Reconciliation"}
            L["Transactional Load"]
        end
        Q["Quarantine"]
        IN --> ARCH
        ARCH --> BACKUP
        ARCH --> E
        SCH -.-> E
        E --> LOADB
        READ --> P --> T --> V --> S --> R
        V -->|Invalid| Q
        R -->|Failed| Q
        R -->|Passed| L
    end
    subgraph CLOUD["03 — Supabase PostgreSQL"]
        AUDIT["Audit Logs and Data Lineage"]
        BR[("Bronze - Raw Records")]
        subgraph SILVER["Silver - Validated Data"]
            SALES["Sales and Purchases"]
            MASTER["Customer and Product Master"]
            STOCK["Inventory and Batches"]
            ACC["Receivables and Accounting"]
        end
        subgraph GOLD["Gold - SQL Analytics Views"]
            FIN["Financial Intelligence"]
            CUST["Customer Intelligence"]
            INV["Inventory Intelligence"]
            SUP["Supplier Intelligence"]
            GEO["Market Intelligence - Future"]
        end
        SILVER --> GOLD
        POSTGIS["PostGIS - Future"] -.-> GEO
    end
    subgraph BI["04 — Business Intelligence"]
        META["Metabase Dashboards"]
        MAP["Geospatial Dashboard - Future"]
    end
    subgraph BUSINESS["05 — Strategic Decision Intelligence"]
        INSIGHT["Identify Opportunities"]
        ACTION["Management Actions"]
        ROI["Measure Business ROI"]
        INSIGHT --> ACTION --> ROI
    end
    EX --> IN
    EXT -.-> IN
    LOADB -->|Bulk insert over TLS| BR
    LOADB -.->|Atomic import status update| AUDIT
    BR -->|Read over TLS| READ
    L -->|TLS - Encrypted Connection| SILVER
    E -.-> AUDIT
    Q -.-> AUDIT
    L -.-> AUDIT
    GOLD -->|Read-only Access| META
    GEO -.-> MAP
    META --> INSIGHT
    MAP -.-> INSIGHT
    classDef bronze fill:#CD7F32,color:#fff,stroke:#9A5D24
    classDef silver fill:#E2E8F0,color:#1E293B,stroke:#94A3B8
    classDef gold fill:#FDE68A,color:#713F12,stroke:#D4A017
    classDef error fill:#FEE2E2,color:#991B1B,stroke:#DC2626
    classDef future fill:#F3E8FF,color:#581C87,stroke:#9333EA,stroke-dasharray:5 5
    classDef success fill:#DCFCE7,color:#14532D,stroke:#16A34A
    class BR bronze
    class SALES,MASTER,STOCK,ACC silver
    class FIN,CUST,INV,SUP gold
    class Q error
    class EXT,POSTGIS,GEO,MAP future
    class ROI success
```

## Architecture principles

- ProfitMaker remains the operational source of truth; no write-back.
- Archive original Excel files locally and keep secure off-site backups. Use SHA-256 checksums in the Supabase import audit table to detect duplicate imports.
- Local Python extracts raw records into Bronze tables in Supabase PostgreSQL. Commit the raw records and the import success status in one transaction.
- Local Python reads Bronze records for transformation and validation. Stage and reconcile each import before atomic publication to Silver.
- Use stable source identifiers, idempotent loading, exact decimal arithmetic and documented inventory valuation.
- Gold uses SQL views initially; publish consistent metrics only from validated data.
- Metabase uses a restricted read-only database role and must be hosted separately for remote access.
- Preserve source lineage, quarantine failed imports and expose data freshness. Local scheduling requires the office computer and network to be available; retry safely after interruption.
- Keep real business data, credentials and confidential records out of Git.
- Dashed future features are not MVP requirements. Actual report mappings, deployment costs and business metrics remain unverified.
