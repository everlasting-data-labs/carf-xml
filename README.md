# `carf-xml` — OECD CARF v2.0, EU DAC8 & EU DAC7 AEOI XML Validator

[![PyPI version](https://img.shields.io/pypi/v/carf-xml.svg)](https://pypi.org/project/carf-xml/)
[![GHCR Multi-Arch Container](https://img.shields.io/badge/GHCR-ghcr.io%2Feverlasting--data--labs%2Fcarf--xml-0db7ed?logo=docker&logoColor=white)](https://github.com/everlasting-data-labs/carf-xml/pkgs/container/carf-xml)
[![GitHub Actions Marketplace](https://img.shields.io/badge/GitHub%20Marketplace-OECD%20CARF%20v2.0%20%26%20EU%20DAC8-2088FF?logo=githubactions&logoColor=white)](https://github.com/marketplace/actions/oecd-carf-v2-0-eu-dac8-xml-validator)
[![CI Status](https://github.com/everlasting-data-labs/carf-xml/actions/workflows/ci.yml/badge.svg)](https://github.com/everlasting-data-labs/carf-xml/actions/workflows/ci.yml)
[![SARIF 2.1.0](https://img.shields.io/badge/GitHub%20Code%20Scanning-SARIF%202.1.0-6E40C9)](https://carfxml.cuhuuhoang.com/dac8-carf-2027-filing-guide)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://github.com/everlasting-data-labs/carf-xml/blob/main/LICENSE)

**Zero-dependency, pure Python 3.10+ standard-library CLI, zero-install multi-arch Docker image (`ghcr.io`), and offline Composite GitHub Action** for pre-flight validation, 35-jurisdiction TIN checksum verification, and CSV-to-XML conversion of **OECD CARF v2.0 (`CARF_OECD`, `urn:oecd:ties:carf:v2`)**, **EU DAC8 (Directive 2023/2226)**, and **EU DAC7 (`DPI_OECD`, `urn:oecd:ties:dpi:v1`)** Automatic Exchange of Information (AEOI) XML returns.

> **Need an interactive local-first studio for visual XML repair, CSV-to-CARF v2.0 XML export, 35-country TIN auditing, and multi-jurisdiction pre-flight compliance reports (0 bytes uploaded)?**  
> Open **[CARF XML Studio](https://carfxml.cuhuuhoang.com/)** — 100% browser-local execution under strict `CSP: connect-src 'self'` (free unlimited validator + `$99` Single-Entity 2027 Filing Pass / `$249` Multi-Entity Advisor Pass).

---

## 2027 Statutory Filing Deadlines (2026 Inaugural CARF/DAC8 Reporting Year)

Mandatory transaction and tax-residency collection for Reporting Crypto-Asset Service Providers (**RCASPs**) closed on **December 31, 2026**. First statutory XML filings hit national tax portals across Q1–Q2 2027 alongside annual EU DAC7 digital platform filings:

| Jurisdiction / Authority | Framework | Schema Root & Namespace | 2027 Filing Deadline |
| :--- | :--- | :--- | :--- |
| **Netherlands (Belastingdienst)** | EU DAC8 / OECD CARF v2.0 & EU DAC7 | `CARF_OECD` (`urn:oecd:ties:carf:v2`) / `DPI_OECD` | **January 31, 2027** |
| **EU-27 Digital Platform Operators** | EU DAC7 (Directive 2021/514) | `DPI_OECD` (`urn:oecd:ties:dpi:v1`) | **January 31, 2027** |
| **United Kingdom (HMRC)** | OECD CARF v2.0 | `CARF_OECD` (`urn:oecd:ties:carf:v2`) | **May 31, 2027** |
| **EU Member State National Portals** *(DE BZSt, FR DGFiP, LU ACD, IE Revenue, ES AEAT, etc.)* | EU DAC8 (Directive 2023/2226) | `CARF_OECD` (`urn:oecd:ties:carf:v2`) | **Q1–Q3 2027** *(national windows ahead of Sep 30 exchange)* |
| **EU & OECD Inter-Governmental Exchange** | EU CCN / OECD CTS | `CARF_OECD` v2.0 | **September 30, 2027** |

See the complete **[2027 OECD CARF v2.0 & EU DAC8 XML Error Code Reference](https://github.com/everlasting-data-labs/carf-xml/blob/main/docs/carf-dac8-error-codes-2027.md)** for portal rejection codes, schema namespaces, TIN checksum algorithms, and exact CLI remediation steps.

---

## Key Capabilities

- **100% Offline, Air-Gap Safe & Zero Runtime Dependencies:** Pure Python 3.10+ standard library (`xml.parsers.expat`, `csv`, `json`). Runs with `--network=none` and read-only filesystems, with explicit XXE / `<!DOCTYPE>` / `<!ENTITY>` blocking (`XML-SEC-001`).
- **35-Jurisdiction TIN Checksum Engine:** Validates format and mathematical check digits across **all 27 EU Member States** plus **`GB, CH, NO, US, CA, AU, JP, SG`** (German ISO 7064 Mod 11,10 Steuer-IdNr, Dutch 11-proef BSN, Spanish Mod 23 DNI/NIE, Italian Codice Fiscale, Polish PESEL/NIP, Belgian Mod 97, Swiss AHV13/CHE UID, Irish Mod 23, Swedish/Canadian Luhn, Australian Mod 11/89, Singapore NRIC/FIN, Japanese My Number/Corporate Number, and more).
- **Full AEOI Structural & Semantic Gate:** Verifies `MessageSpec`, `MessageTypeIndic` (`CARF701/702/703` & `DPI401/402/403`) vs. `DocTypeIndic` (`OECD0..3` production vs. `OECD10..13` test) parity, mandatory `<CorrDocRefId>` on amendments/deletions, global `<DocRefId>` collision detection, `ReportingRCASP` nexus (`CARF801..805`), relevant crypto-asset transaction codes (`CARF401..404`, `CARF501..509`, `CARF601..607`), non-negative amounts/units, ISO 4217 currency codes, and EU DAC7 `PlatformOperator` / `ReportableSeller` quarterly `Consideration`.
- **CI/CD & GitHub Code Scanning Native:** Emits **SARIF 2.1.0** (`--sarif`) for GitHub Security → Code Scanning Alerts, structured JSON (`--json-out`), and rich `$GITHUB_STEP_SUMMARY` Markdown reports (`--summary-out`).

---

## CLI Quickstart

Requires **Python 3.10+** (zero third-party dependencies):

```bash
pip install carf-xml
```

### 1. Generate & Inspect Built-In Sample Fixtures

```bash
carf-xml sample carf-valid -o filing-2026.xml
carf-xml sample carf-broken -o broken-2026.xml
carf-xml sample dac7-valid -o dac7-2026.xml
carf-xml sample csv -o users-2026.csv
```

### 2. Validate CARF v2.0 / EU DAC8 / EU DAC7 XML Files

```bash
# Validate one or more XML files (auto-detects CARF_OECD v2.0 or DPI_OECD DAC7)
carf-xml validate filing-2026.xml

# CI gate: strict mode (fail on warnings) + SARIF 2.1.0 + JSON + Markdown Step Summary
carf-xml validate "filings/2026/*.xml" \
  --schema auto \
  --strict \
  --sarif carf-results.sarif \
  --json-out carf-report.json \
  --summary-out carf-summary.md
```

Exit codes: `0` = compliant (`READY`, or `NEEDS_REVIEW` without `--strict`), `1` = compliance failure (`BLOCKED`, or warnings under `--strict`), `2` = CLI usage / file-not-found error.

### 3. Convert RFC-4180 CSV Extract to OECD CARF v2.0 XML

```bash
carf-xml convert users-2026.csv \
  -o filing-2026.xml \
  --tx-country DE \
  --rx-country DE \
  --period 2026-12-31 \
  --rcasp-name "Nordic Digital Asset Custody GmbH" \
  --rcasp-in DE-RCASP-2026-0041 \
  --rcasp-nexus CARF801
```

### 4. Verify Individual Taxpayer TIN Checksums Offline

```bash
carf-xml check-tin DE 86095742719
carf-xml check-tin NL 111222333 --json
carf-xml check-tin CH 7561234567897
```

---

## Zero-Install Docker Container (`ghcr.io`) — GitLab CI, Jenkins & Air-Gapped Runners

No Python runtime required. Run the hardened, non-root (`65534:65534`), multi-arch (`linux/amd64`, `linux/arm64`) Alpine container (`pip` stripped, `--network=none --read-only --cap-drop=ALL` compatible) directly in enterprise DevSecOps pipelines:

```bash
# Hardened offline validation (read-only mount, zero network access)
docker run --rm --network=none --read-only --cap-drop=ALL \
  -v "$PWD:/data:ro" \
  ghcr.io/everlasting-data-labs/carf-xml:latest \
  validate /data/filing-2026.xml --strict

# Write SARIF 2.1.0 & JSON reports into mounted workspace
docker run --rm --network=none --read-only --cap-drop=ALL \
  -v "$PWD:/data" \
  ghcr.io/everlasting-data-labs/carf-xml:latest \
  validate "/data/filings/2026/*.xml" --strict --sarif /data/carf-results.sarif --json-out /data/carf-report.json

# Verify EU-27 / OECD TIN checksums offline
docker run --rm --network=none --read-only --cap-drop=ALL \
  ghcr.io/everlasting-data-labs/carf-xml:latest \
  check-tin NL 111222333
```

### GitLab CI (`.gitlab-ci.yml`)

```yaml
carf_dac8_preflight:
  image:
    name: ghcr.io/everlasting-data-labs/carf-xml:v0.1.1
    entrypoint: [""]
  script:
    - carf-xml validate "filings/2026/*.xml" --strict --json-out carf-report.json --sarif carf-results.sarif
  artifacts:
    when: always
    paths:
      - carf-report.json
      - carf-results.sarif
```

### Jenkins (`Jenkinsfile`)

```groovy
stage('CARF / DAC8 XML Pre-Flight') {
  agent {
    docker {
      image 'ghcr.io/everlasting-data-labs/carf-xml:v0.1.1'
      args '--network=none --read-only --cap-drop=ALL --entrypoint=""'
    }
  }
  steps {
    sh 'carf-xml validate "filings/2026/*.xml" --strict --sarif carf-results.sarif'
  }
}
```

---

## GitHub Action (CI/CD Compliance Gate + SARIF 2.1.0 Code Scanning)

Run offline OECD CARF v2.0 / EU DAC8 / EU DAC7 pre-flight checks on every pull request or release — zero external network calls, env-only inputs (zero shell injection), automatic `$GITHUB_STEP_SUMMARY` tables, and SARIF 2.1.0 upload into **GitHub Security → Code Scanning Alerts**:

```yaml
name: OECD CARF v2.0 & EU DAC8 XML Pre-Flight Gate
on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read
  security-events: write # Required for GitHub Code Scanning SARIF upload

jobs:
  aeoi-validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Validate OECD CARF v2.0 / EU DAC8 XML
        id: carf
        continue-on-error: true
        uses: everlasting-data-labs/carf-xml@v0.1.1
        with:
          files: "filings/2026/*.xml"
          schema: "auto"           # auto | carf | dac7
          strict: "true"
          sarif-file: "carf-results.sarif"
          json-file: "carf-report.json"

      - name: Upload SARIF 2.1.0 findings to GitHub Code Scanning
        if: always() && steps.carf.outputs.sarif-file != ''
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: ${{ steps.carf.outputs.sarif-file }}
          category: carf-xml

      - name: Enforce compliance gate
        if: steps.carf.outcome == 'failure'
        run: exit 1
```

### Action Inputs & Outputs

| Input | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `files` | Yes | — | Space- or newline-separated XML file paths or glob patterns to validate |
| `schema` | No | `"auto"` | Schema mode: `auto` (detect `<CARF_OECD>` / `<DPI_OECD>`), `carf`, or `dac7` |
| `strict` | No | `"false"` | Fail with exit code `1` on warnings in addition to blocking errors |
| `sarif-file` | No | `""` | Output path for SARIF 2.1.0 report (`github/codeql-action/upload-sarif@v3` compatible) |
| `json-file` | No | `""` | Output path for structured JSON validation report |

**Outputs:** `readiness-score` (`0`–`100`), `status` (`READY` | `NEEDS_REVIEW` | `BLOCKED`), `errors`, `warnings`, `sarif-file`.

---

## Free MIT CLI vs. CARF XML Studio Commercial Passes

Legacy desktop CARF converters charge `$500/month` (`$6,000/yr`) and managed EU AEOI portals charge `€499–€1,999` per filing while requiring cloud uploads of sensitive taxpayer TINs. **CARF XML Studio** runs 100% locally in your browser (`0` bytes uploaded, `POST /api/upload -> 404`) with transparent one-time pricing:

| Capability | `carf-xml` CLI & Action (MIT, `$0`) | [Single-Entity 2027 Pass](https://carfxml.cuhuuhoang.com/) (`$99` one-time) | [Multi-Entity Advisor Pass](https://carfxml.cuhuuhoang.com/) (`$249` one-time) |
| :--- | :---: | :---: | :---: |
| Unlimited offline CARF v2.0, EU DAC8 & EU DAC7 XML validation | Yes | Yes | Yes |
| 35-jurisdiction TIN mathematical checksum verification | Yes | Yes | Yes |
| GitHub Actions Marketplace Gate, SARIF 2.1.0 & Step Summary | Yes | Yes | Yes |
| Browser-local interactive XML diagnostics & XPath error inspector (`0` bytes uploaded) | — | Yes | Yes |
| Production CSV → OECD CARF v2.0 XML export (full multi-asset user grouping) | Basic CLI | **Unlimited (`1` RCASP / `3` activations)** | **Unlimited (`25` client activations)** |
| Printable Pre-Flight Compliance Audit Report (PDF / standalone HTML, zero-JS) | — | Yes | **Multi-Entity Client Audit Packs** |
| Multi-jurisdiction national portal checklists (NL, UK HMRC, DE, FR, LU, IE, ES) | — | Yes | Yes |

Explore the interactive studio (free validation, zero signup): **[https://carfxml.cuhuuhoang.com/](https://carfxml.cuhuuhoang.com/)**

---

## Python Library API

```python
from carf_xml import validate_aeoi_xml, validate_tin, csv_to_carf_xml, to_sarif

res = validate_aeoi_xml(open("filing-2026.xml", encoding="utf-8").read())
print(res.status, res.readiness_score, res.summary["errors"])

tin = validate_tin("DE", "86095742719")
assert tin.valid and tin.checksum_verified
```

---

## Documentation & Guides

- **[2027 OECD CARF v2.0 & EU DAC8 XML Error Code Reference](https://github.com/everlasting-data-labs/carf-xml/blob/main/docs/carf-dac8-error-codes-2027.md)** — Complete rule catalog (`CARF-DOC-*`, `CARF-TIN-*`, `CARF-TXN-*`, `CARF-RCASP-*`, `DAC7-*`), namespaces, `OECD0..13` matrix, and CLI remediation recipes.
- **[2027 EU DAC8 / OECD CARF v2.0 Filing Guide](https://carfxml.cuhuuhoang.com/dac8-carf-2027-filing-guide)** — Regulatory timeline, top rejection causes, and local-first architecture overview.

---

## Disclaimer & License

Independent open-source compliance utility built strictly against public OECD CARF v2.0, EU Directive 2023/2226 (DAC8), and EU Directive 2021/514 (DAC7) specifications. Not affiliated with the OECD, European Commission, or any national tax authority. Always verify final submissions in your National Competent Authority test portal.

Released under the [MIT License](https://github.com/everlasting-data-labs/carf-xml/blob/main/LICENSE) by **Everlasting Data Labs**.
