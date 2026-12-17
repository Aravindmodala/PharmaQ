flowchart TD
    A["Scheduler / CLI"] --> B["Pipeline Execution Manager"]
    B --> C["Register Pipeline Run"]
    C --> D["Load Checkpoint"]
    D --> E["Execute Pipeline Stage"]

    E --> F{"Execution Result"}

    F -->|Success| G["Commit Data and Checkpoint"]
    G --> H{"More Processing Units?"}
    H -->|Yes| E
    H -->|No| I["Mark Pipeline SUCCESS"]

    F -->|Failure| J["Rollback Active Transaction"]
    J --> K["Classify Exception"]
    K --> L["Persist Error Details"]
    L --> M{"Retryable?"}

    M -->|Yes| N{"Retry Limit Reached?"}
    N -->|No| O["Exponential Backoff + Jitter"]
    O --> D
    N -->|Yes| P["Mark Pipeline FAILED"]

    M -->|Invalid Records| Q["Persist Rejected Records"]
    Q --> R{"Publication Policy"}
    R -->|Safe to Continue| G
    R -->|Critical Failure| P

    M -->|Permanent Error| P

    P --> S["Send Failure Notification"]
    S --> T["Manual Review / Recovery"]

    subgraph OBS["Cross-cutting Observability"]
        LOG["Structured Logging"]
        MET["Pipeline Metrics"]
        AUD[("Audit Tables")]
        ALERT["Notification Adapters"]
    end

    B -.-> LOG
    E -.-> MET
    L -.-> AUD
    Q -.-> AUD
    G -.-> AUD
    S -.-> ALERT

    classDef error fill:#FEE2E2,color:#991B1B
    classDef success fill:#DCFCE7,color:#14532D
    classDef audit fill:#DBEAFE,color:#1E40AF
    class P,J,K,L,Q error
    class G,I success
    class AUD,LOG,MET,ALERT audit
