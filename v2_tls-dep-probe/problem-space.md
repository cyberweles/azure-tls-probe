# TLS Retirement – Runtime Impact (v2 Problem Space)

## 1. Context

v1 of this tool answers the *inventory* question:

> “Which Azure Storage Accounts are potentially risky for TLS retirement?”

Using Azure Resource Graph + KQL, we list all Storage Accounts where:
- `minimumTlsVersion` is set to `TLS1_0` or `TLS1_1`, or
- `minimumTlsVersion` is missing / not enforced.

This produces `tls_report_storage.csv` – a clean list of *potentially risky* Storage Accounts.

That’s necessary, but not sufficient.

---

## 2. The real hard question (runtime impact)

For platform and app owners, the hard part is different:

> “Which applications will break if we enforce TLS 1.2 on these Storage Accounts?”

That question splits into three sub-questions:

1. **Who talks to this Storage Account at all?**  
   (dependencies / calling apps / hosts)
2. **How do they talk to it at runtime?**  
   (TLS version in the actual connection)
3. **How bad is it if we break them?**  
   (blast radius / priority / business impact)

In an ideal world, we would simply ask Azure telemetry:

> “Show me all clients still negotiating TLS < 1.2 to this Storage Account.”

In practice, today, you can’t.

---

## 3. Hard limitations in Azure telemetry (today)

From real-world conversations and current docs:

- **NSG Flow Logs**  
  - Great for: *who* talks to *whom* (IP / port / direction).  
  - Missing: negotiated TLS version.  
  - You see the connection, not `TLS1_0` vs `TLS1_2`.

- **Azure Storage logs / diagnostic logs**  
  - Great for: operation type, auth method, `callerIpAddress`, performance.  
  - Missing: negotiated TLS version as a first-class field.

- **Application Insights / OpenTelemetry**  
  - Can help *if* the app or SDK logs TLS details itself.  
  - In reality: depends heavily on the stack and how the team instrumented telemetry.

The vendor answer in many TLS retirement scenarios is still:

> “Assess each application individually and run scream tests.”

Translation: you enforce TLS 1.2 and then see who screams.

---

## 4. What v2 can realistically do

Given those constraints, **v2 is not a “magic TLS version scanner”**.

Instead, v2 is designed as a **dependency / blast radius probe**:

- Input: the v1 CSV (`tls_report_storage.csv`) listing risky Storage Accounts.
- For each risky Storage Account, we try to discover:
  - which applications / services / hosts are using it,
  - from which subnets or IP ranges,
  - with which intensity (rough order of magnitude, not perfect metrics).

The goal is to move from:

> “Dark tunnel + pure scream test”

to:

> “We know which apps and teams to talk to **before** they scream.”

It’s about **shrinking the unknown blast radius**, not about perfectly detecting TLS 1.0 clients.

---

## 5. Signals we can use (v2 scope)

v2 focuses on a few pragmatic signals:

1. **Application Insights / OTEL dependencies (if available)**  
   - Query dependency / request telemetry where the `target` contains the Storage endpoint  
     (e.g. `mystorage.blob.core.windows.net`).  
   - Outcome: a list of services / components that are calling this Storage Account.  
   - This is a high-quality list of *candidates to test and coordinate with*.

2. **Storage logs / diagnostics (without TLS version)**  
   - Use `callerIpAddress`, operation names, auth type, and counts.  
   - Outcome: which subnets, VMs or app tiers are actively using the Storage Account.  
   - Even without TLS version, this gives:
     - “heavy users” vs “almost unused” accounts,
     - a concrete list of IPs/subnets/hosts to map back to owners.

3. **(Out of scope for day 1) Config / IaC artefacts**  
   - Terraform/Bicep/ARM (connection strings, endpoints),
   - App Service / Functions config (e.g. `AzureWebJobsStorage`),
   - Kubernetes Secrets / config maps,
   - hard-coded endpoints in code.  
   - These are extremely useful for deeper analysis, but v2 keeps them out of scope to avoid over-engineering.

---

## 6. What v2 explicitly does *not* do

To stay honest and focused, v2 **does not**:

- Detect which specific clients still negotiate TLS < 1.2.
- Parse NSG Flow Logs in search of TLS versions (they aren’t there).
- Deploy packet capture, custom proxies, or agents to inspect TLS handshakes.

Those approaches are:
- expensive to design and operate,
- out of scope for a small, GitHub-style helper tool.

They absolutely belong in the “Open Problems / Future Work” section, but not in this v2 implementation.

---

## 7. v2 – “TLS Dependency Probe” in one sentence

> Given a list of risky Storage Accounts (v1), v2 helps you map who is using them and where they live, so you can prioritize testing and talk to the right teams before enforcing TLS 1.2.

The output is not a yes/no “TLS 1.0 detector”,  
but a **prioritized list of dependencies** for each Storage Account.

This is often enough to turn TLS retirement from a pure scream test into a controlled change.
