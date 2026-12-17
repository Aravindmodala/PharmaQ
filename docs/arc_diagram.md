# PharmaQ Architecture

```mermaid
flowchart TD
    subgraph SOURCE["01 — Data Sources"]
        PM["ProfitMaker ERP"]
        EX["Excel Reports"]
        EXT["External Pharmacy Data - Future"]
        PM --> EX
    end

    subgraph INGESTION["02 — Python Ingestion Engine"]
        IN["Incoming File Directory"]
        ARCH["Original File Archive"]
        HASH["Calculate SHA-256 Checksum"]
        MD["Collect File Metadata"]
        RAM["Metadata Dictionary - Python RAM"]
        DUP{"File already imported?"}
        SKIP["Skip Duplicate File"]
        REG["Register Import - PENDING"]
        EXTRACT["Extract Excel - Pandas / openpyxl"]
        RAW["Prepare Raw Records"]
        LOADB["Transactional Bronze Load"]

        IN --> ARCH
        IN --> HASH --> MD --> RAM --> DUP
        DUP -->|Yes| SKIP
        DUP -->|No| REG
        REG --> EXTRACT --> RAW --> LOADB
    end

    subgraph SUPABASE["03 — Supabase PostgreSQL"]
        subgraph AUDIT["Audit Schema"]
            AI[("file_imports")]
            AP[("pipeline_runs")]
            AL[("data_lineage")]
            AE[("validation_errors")]
            AR[("reconciliation_results")]
        end

        subgraph BRONZE["Bronze Layer — Raw Data"]
            BS[("raw_sales")]
            BP[("raw_purchases")]
            BI[("raw_inventory")]
            BC[("raw_customers")]
            BU[("raw_suppliers")]
            BA[("raw_accounting")]
            BR[("raw_returns")]
        end

        subgraph SILVER["Silver Layer — Structured Data"]
            subgraph DIM["Dimension Tables"]
                DC[("dim_customer")]
                DP[("dim_product")]
                DS[("dim_supplier")]
                DD[("dim_date")]
                DB[("dim_batch")]
                DT[("dim_territory")]
            end

            subgraph FACT["Fact Tables"]
                FS[("fact_sales")]
                FP[("fact_purchases")]
                FI[("fact_inventory_snapshot")]
                FR[("fact_receivables_snapshot")]
                FT[("fact_payments")]
                FE[("fact_expenses")]
                FV[("fact_returns")]
            end

            DIM --- FACT
        end

        subgraph GOLD["Gold Layer — Analytical SQL Views"]
            GF["Financial Performance"]
            GC["Customer Profitability"]
            GP["Product Profitability"]
            GI["Inventory Intelligence"]
            GS["Supplier Performance"]
            GW["Working Capital"]
            GR["Receivables Aging"]
            GG["Geospatial Intelligence - Future"]
        end

        SILVER --> GOLD
    end

    subgraph TRANSFORM["04 — Python Transformation Engine"]
        READ["Read Bronze Records"]
        PROFILE["Data Profiling"]
        CLEAN["Data Cleaning"]
        NORM["Data Normalization"]
        MATCH["Entity Resolution"]
        DEDUP["Business Key Deduplication"]
        VALID{"Schema and Business Validation"}
        STAGE["Prepare Facts and Dimensions"]
        RECON{"Financial Reconciliation"}
        LOADS["Transactional Silver Load"]
        QUAR["Quarantine Invalid Records"]

        READ --> PROFILE --> CLEAN --> NORM
        NORM --> MATCH --> DEDUP --> VALID
        VALID -->|Passed| STAGE --> RECON
        VALID -->|Failed| QUAR
        RECON -->|Passed| LOADS
        RECON -->|Failed| QUAR
    end

    subgraph ORCH["05 — Pipeline Orchestration"]
        SCHED["Task Scheduler"]
        RETRY["Retry and Recovery"]
        MON["Logging and Monitoring"]
    end

    subgraph PRESENTATION["06 — Business Intelligence"]
        META["Metabase"]
        EXEC["Executive Dashboard"]
        FIN["Financial Dashboard"]
        CUST["Customer Dashboard"]
        INV["Inventory and Expiry Dashboard"]
        SUP["Supplier Dashboard"]
        GEO["Market Intelligence - Future"]

        META --> EXEC
        META --> FIN
        META --> CUST
        META --> INV
        META --> SUP
        META -.-> GEO
    end

    subgraph STRATEGY["07 — Business Strategy"]
        INSIGHT["Business Insights"]
        OPP["Identify Growth Opportunities"]
        DECISION["Management Decisions"]
        ACTION["Business Execution"]
        ROI["Measure ROI"]

        INSIGHT --> OPP --> DECISION --> ACTION --> ROI
    end

    EX --> IN
    EXT -.-> IN

    DUP <-->|Query checksum and status| AI
    REG -->|INSERT and COMMIT metadata| AI
    LOADB -->|Bulk insert raw records| BRONZE
    LOADB -->|Atomic SUCCESS update| AI
    EXTRACT -.->|Failure status| AI
    LOADB -.->|Rollback and record failure| AI

    BRONZE --> READ
    LOADS -->|Upsert dimensions and facts| SILVER

    READ -.-> AP
    LOADS -.-> AL
    QUAR -.-> AE
    RECON -.-> AR

    SCHED -.-> HASH
    SCHED -.-> READ
    RETRY -.-> REG
    RETRY -.-> READ
    AP -.-> MON

    GOLD -->|Read-only SQL access| META
    EXEC --> INSIGHT
    FIN --> INSIGHT
    CUST --> INSIGHT
    INV --> INSIGHT
    SUP --> INSIGHT
    GEO -.-> INSIGHT

    classDef bronze fill:#CD7F32,color:#fff,stroke:#9A5D24
    classDef silver fill:#E2E8F0,color:#1E293B,stroke:#94A3B8
    classDef gold fill:#FDE68A,color:#713F12,stroke:#D4A017
    classDef audit fill:#DBEAFE,color:#1E40AF,stroke:#2563EB
    classDef error fill:#FEE2E2,color:#991B1B,stroke:#DC2626
    classDef future fill:#F3E8FF,color:#581C87,stroke:#9333EA,stroke-dasharray:5 5
    classDef success fill:#DCFCE7,color:#14532D,stroke:#16A34A

    class BS,BP,BI,BC,BU,BA,BR bronze
    class DC,DP,DS,DD,DB,DT,FS,FP,FI,FR,FT,FE,FV silver
    class GF,GC,GP,GI,GS,GW,GR gold
    class AI,AP,AL,AE,AR audit
    class QUAR error
    class EXT,GG,GEO future
    class ROI success
```
