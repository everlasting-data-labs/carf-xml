# 2027 OECD CARF v2.0 & EU DAC8 XML Validation Error Codes Reference

Technical engineering guide to pre-flight validation errors, XML schema namespaces, `DocTypeIndic` / `DocRefId` pairing rules, 35-jurisdiction TIN checksum failures, and CLI remediation for **OECD Crypto-Asset Reporting Framework (CARF) v2.0**, **EU DAC8 (Directive 2023/2226)**, and **EU DAC7 (Directive 2021/514)** AEOI XML submissions.

> **Interactive Browser-Local Validator & XML Converter (`0` bytes uploaded):** [https://carfxml.cuhuuhoang.com/](https://carfxml.cuhuuhoang.com/) · **Open-Source CLI:** `pip install carf-xml`

---

## 1. 2027 Filing Calendar & Target XML Namespaces

| Framework | Root Element | Canonical XML Namespace | Version Attr | Key 2027 Statutory Deadlines |
| :--- | :--- | :--- | :---: | :--- |
| **OECD CARF v2.0 / EU DAC8** | `<CARF_OECD>` | `urn:oecd:ties:carf:v2` | `version="2.0"` | **NL Belastingdienst:** Jan 31, 2027 · **UK HMRC:** May 31, 2027 · **EU-27 National Portals** (BZSt, DGFiP, ACD, Revenue, AEAT): Q1–Q3 2027 · **Inter-State Exchange:** Sep 30, 2027 |
| **EU DAC7 (Digital Platforms)** | `<DPI_OECD>` | `urn:oecd:ties:dpi:v1` | `version="1.0"` | **EU-27 Member States:** January 31, 2027 (annual seller consideration return) |

**Common Namespace Rejection (`CARF-NS-001` / `DAC7-NS-001`):**
National tax portals reject files immediately if `<CARF_OECD>` omits `xmlns="urn:oecd:ties:carf:v2"` or accidentally retains draft CARF v1.x namespaces (`urn:oecd:ties:carf:v1`).

```xml
<!-- CORRECT OECD CARF v2.0 / EU DAC8 root element -->
<CARF_OECD xmlns="urn:oecd:ties:carf:v2" version="2.0">
```

---

## 2. Complete Error Code & Diagnostic Remediation Matrix

### 2.1 XML Security, Structure & Envelope Rules

| Rule ID | Severity | Trigger Condition | Portal Impact & Fix |
| :--- | :---: | :--- | :--- |
| `XML-SEC-001` | `ERROR` | Document contains `<!DOCTYPE>` or `<!ENTITY>` declaration | Rejected for XXE security. Strip all DTD/entity declarations before transmission. |
| `XML-SYNTAX` | `ERROR` | Malformed XML tags, unescaped `&` / `<`, or broken UTF-8 | Escape special characters (`&amp;`, `&lt;`) in legal names and street addresses; ensure UTF-8 encoding without BOM. |
| `AEOI-ROOT-001` | `ERROR` | Root tag is neither `<CARF_OECD>` nor `<DPI_OECD>` | Wrap submission in `<CARF_OECD xmlns="urn:oecd:ties:carf:v2" version="2.0">` (or `<DPI_OECD>` for DAC7). |
| `CARF-NS-001` | `ERROR` | Missing `urn:oecd:ties:carf:v2` namespace on `<CARF_OECD>` | Add `xmlns="urn:oecd:ties:carf:v2"` on root element. |
| `CARF-NS-002` | `WARNING` | `version` attribute is not `"2.0"` | Set `version="2.0"` on `<CARF_OECD>`. |
| `CARF-BODY-001` | `ERROR` | Missing `<CARFBody>` | Include at least one `<CARFBody>` containing `<ReportingRCASP>` and `<ReportingGroup>`. |
| `CARF-BODY-002` | `WARNING` | `<CryptoUser>` placed directly under `<CARFBody>` without `<ReportingGroup>` | Wrap all `<CryptoUser>` elements inside `<ReportingGroup>`. |
| `CARF-BODY-003` | `ERROR` | Nil/Void message (`CARF703`) contains `<CryptoUser>` records | Remove all `<CryptoUser>` elements for a nil return, or switch `<MessageTypeIndic>` to `CARF701` / `CARF702`. |

### 2.2 `<MessageSpec>` Header Rules

| Rule ID | Severity | Element | Requirement & Remediation |
| :--- | :---: | :--- | :--- |
| `CARF-MSG-001` | `ERROR` | `<MessageSpec>` | Required first child of `<CARF_OECD>` (or `<DPI_OECD>` for `DAC7-MSG-001`). |
| `CARF-MSG-002` / `003` | `ERROR` | `<TransmittingCountry>`, `<ReceivingCountry>` | Must be 2-letter uppercase ISO 3166-1 alpha-2 codes (e.g., `DE`, `NL`, `GB`, `LU`). |
| `CARF-MSG-004` | `ERROR` | `<MessageType>` | Must be literally `CARF` for CARF v2.0 / DAC8 (or `DPI` for EU DAC7). |
| `CARF-MSG-005` | `ERROR` | `<MessageTypeIndic>` | Must be `CARF701` (New Data), `CARF702` (Corrections/Deletions), or `CARF703` (No Data / Nil). For DAC7: `DPI401`, `DPI402`, `DPI403`. |
| `CARF-MSG-006` | `ERROR` | `<MessageRefId>` | Required, globally unique string `<= 170` characters (recommended format: `{CC}{YEAR}{RCASP_IN}_{UUID}`). |
| `CARF-MSG-007` / `008` | `ERROR` / `WARN` | `<ReportingPeriod>` | Strict ISO date `YYYY-MM-DD` (use `2026-12-31` for the inaugural 2026 reportable year; dates before 2026 emit `CARF-MSG-008`). |
| `CARF-MSG-009` | `ERROR` | `<Timestamp>` | ISO 8601 UTC datetime `YYYY-MM-DDTHH:MM:SSZ` (e.g., `2027-01-15T10:30:00Z`). |
| `CARF-MSG-010` | `WARNING` | `<SendingEntityIN>` | Strongly expected by EU-27 DAC8 national portals (e.g., BZSt, Belastingdienst, ACD); include your national RCASP registration ID. |

### 2.3 `<DocSpec>` Indicator & `DocRefId` Pairing Rules (Most Common Portal Rejections)

| Rule ID | Severity | Failure Mode | Exact Remediation |
| :--- | :---: | :--- | :--- |
| `CARF-DOC-001` | `ERROR` | Invalid `<DocTypeIndic>` | Use production codes `OECD0`–`OECD3` or test-portal codes `OECD10`–`OECD13`. |
| `CARF-DOC-002` | `ERROR` | `MessageTypeIndic` contradicts `DocTypeIndic` | Never put `OECD2`/`OECD3` (or `OECD12`/`OECD13`) inside a `CARF701` new-data message, and never put `OECD1`/`OECD11` inside a `CARF702` correction message. |
| `CARF-DOC-003` | `ERROR` | Missing or forbidden `<CorrDocRefId>` | Corrections (`OECD2`, `OECD12`) and deletions (`OECD3`, `OECD13`) **require** `<CorrDocRefId>` referencing the exact prior `<DocRefId>`. New records (`OECD1`, `OECD11`) **must omit** `<CorrDocRefId>`. |
| `CARF-DOC-004` | `ERROR` | Mixed production (`OECD0`–`3`) and test (`OECD10`–`13`) indicators in one file | Keep all `<DocSpec>` elements in a single transmission uniformly production OR uniformly test. |
| `CARF-DOC-005` | `ERROR` | Missing, `>200`-char, or **duplicate `<DocRefId>`** | Every `<DocSpec>` (`ReportingRCASP` AND every `CryptoUser`) must have a globally unique `<DocRefId>` `<= 200` chars. Collisions trigger immediate portal rejection. |

#### Allowed `MessageTypeIndic` × `DocTypeIndic` Matrix

| `MessageTypeIndic` | Purpose | Production `DocTypeIndic` | Test-Portal `DocTypeIndic` | `<CorrDocRefId>` |
| :--- | :--- | :--- | :--- | :---: |
| `CARF701` / `DPI401` | New Data | `OECD1` *(+ `OECD0` for resend of fixed RCASP)* | `OECD11` *(+ `OECD10`)* | **Forbidden** on `OECD1`/`11` |
| `CARF702` / `DPI402` | Corrections / Deletions | `OECD2` (Correct), `OECD3` (Delete), `OECD0` (Resend) | `OECD12`, `OECD13`, `OECD10` | **Mandatory** on `OECD2/3/12/13` |
| `CARF703` / `DPI403` | Nil / Zero Reportable Users | `OECD1` on `<ReportingRCASP>` only | `OECD11` on `<ReportingRCASP>` only | **Forbidden** |

### 2.4 `<ReportingRCASP>` Nexus & Party Rules

| Rule ID | Severity | Element | Allowed Values & Notes |
| :--- | :---: | :--- | :--- |
| `CARF-RCASP-001` | `ERROR` | `<ReportingRCASP>` | Required inside every `<CARFBody>`. |
| `CARF-RCASP-002` | `ERROR` | `<ResCountryCode>` | Valid 2-letter ISO 3166-1 alpha-2 country code. |
| `CARF-RCASP-003` | `ERROR` | `<IN>`, `<Name>` | RCASP identification number and legal name cannot be blank. |
| `CARF-RCASP-004` | `ERROR` | `<Nexus>` | Must be one of the 5 OECD statutory nexus codes: `CARF801` (Tax resident), `CARF802` (Incorporated/organized under laws), `CARF803` (Managed from jurisdiction), `CARF804` (Regular place of business), `CARF805` (EU DAC8 Non-EU RCASP single-Member-State registration). |
| `CARF-USER-001`..`004` | `ERROR` / `WARN` | `<Individual>`, `<Entity>`, `<BirthDate>` | Each `<CryptoUser>` must identify `<Individual>` or `<Entity>` with a valid `<ResCountryCode>`. Individuals require ISO `YYYY-MM-DD` `<BirthDate>` inside `<BirthInfo>`. |

### 2.5 Relevant Crypto-Asset Transaction Codes (`CARF-TXN-*`)

| Rule ID | Severity | Trigger & Valid OECD CARF v2.0 Enumerations |
| :--- | :---: | :--- |
| `CARF-TXN-001` | `WARNING` | `<CryptoUser>` has zero `<RelevantTransactions>` blocks inside a non-nil (`CARF701`/`702`) filing. |
| `CARF-TXN-002` | `ERROR` | Invalid `<TransactionType>` / `<ExchangeType>` / `<TransferType>`. Must be an official code: **Exchanges:** `CARF401` (Crypto-to-Fiat Acquisition), `CARF402` (Crypto-to-Fiat Disposal), `CARF403` (Crypto-to-Crypto Acquisition), `CARF404` (Crypto-to-Crypto Disposal); **Transfers-In:** `CARF501`–`CARF509` (Airdrop, Staking, Mining, Loan, Collateral, Transfer from another RCASP, Self-hosted wallet in, Hard fork, Unknown); **Transfers-Out & Retail Payments:** `CARF601`–`CARF607` (Transfer to another RCASP, Self-hosted wallet out, Retail Payment Transaction `>$50,000 USD` equivalent, Loan, Collateral, Unknown, Other). |
| `CARF-TXN-003` | `ERROR` | Missing `<AssetType>` (e.g., `BTC`, `ETH`, `USDC`). |
| `CARF-TXN-004` | `ERROR` | `<NumberOfTransactions>` must be a positive integer `>= 1`. |
| `CARF-TXN-005` | `ERROR` | `<NumberOfUnits>` must be a non-negative period-separated decimal (never use European commas like `1,25`). |
| `CARF-TXN-006` | `ERROR` | `<AggregateValue>` / `<FairMarketValue>` must be a non-negative period-separated decimal. |
| `CARF-TXN-007` | `ERROR` | Missing or malformed ISO 4217 `currCode` attribute (e.g., `currCode="EUR"`, never `EURO` or `€`). |

---

## 3. 35-Jurisdiction TIN Checksum Rules (`CARF-TIN-001` / `DAC7-TIN-001`)

`carf-xml` validates Tax Identification Numbers across **all 27 EU Member States** plus **`GB, CH, NO, US, CA, AU, JP, SG`**. Common national checksum traps that trigger downstream tax-authority error notifications:

| Country | TIN Format | Algorithm Checked | Valid Example |
| :--- | :--- | :--- | :--- |
| **Germany (`DE`)** | 11-digit Steuer-IdNr | ISO/IEC 7064 Mod 11,10 + digit frequency rule | `86095742719` |
| **Netherlands (`NL`)** | 9-digit BSN / RSIN | Dutch `11-proef` weighted sum (`9..2, -1`) | `111222333` |
| **Spain (`ES`)** | 8 digits + letter (DNI/NIE) | Modulo 23 lookup (`TRWAGMYFPDXBNJZSQVHLCKE`) | `12345678Z` |
| **Italy (`IT`)** | 16-char Codice Fiscale | Odd/even positional character checksum | `RSSMRA85M01H501Q` |
| **Poland (`PL`)** | 11-digit PESEL / 10-digit NIP | Official weighted Mod 10 / Mod 11 check digit | `44051401359` |
| **Belgium (`BE`)** | 11-digit Rijksregisternummer | Modulo 97 (`97 - (n % 97)`) | `85073003328` |
| **Switzerland (`CH`)** | 13-digit AHV13 (`756...`) / CHE UID | EAN-13 Mod 10 / Mod 11 | `7561234567897` |
| **Ireland (`IE`)** | 7 digits + 1–2 letters | Weighted Mod 23 | `1234567T` |
| **United Kingdom (`GB`)** | 9-char NINO / 10-digit UTR | Prefix exclusions (`BG`, `GB`, `NK`, `KN`, `TN`, `NT`, `ZZ`) / Mod 11 | `AB123456C` |
| **Sweden (`SE`) / Canada (`CA`)** | 10-digit Personnummer / 9-digit SIN | Luhn Mod 10 | `8112189876` / `130692544` |

Always set `issuedBy="XX"` on `<TIN>` (matching the issuing jurisdiction, even if different from `<ResCountryCode>`). If a user legitimately has no TIN, set `<TIN unknown="true"/>` (or `NOTIN` — putting a real string with `unknown="true"` emits `CARF-TIN-002`).

---

## 4. Before & After CLI Remediation Workflow

```bash
# 1. Install zero-dependency validator
pip install carf-xml

# 2. Validate XML and emit actionable JSON + GitHub Code Scanning SARIF 2.1.0
carf-xml validate filings/2026/rcasp-de.xml \
  --strict \
  --sarif carf-results.sarif \
  --json-out carf-report.json \
  --summary-out carf-summary.md

# 3. Spot-check failing customer TINs offline before patching your ledger
carf-xml check-tin DE 86095742710   # -> [INVALID] exit 1 (check digit mismatch)
carf-xml check-tin DE 86095742719   # -> [VALID] exit 0

# 4. Regenerate clean CARF v2.0 XML directly from an RFC-4180 CSV extract
carf-xml convert users-2026.csv -o filings/2026/rcasp-de-fixed.xml \
  --tx-country DE --rx-country DE --period 2026-12-31 \
  --rcasp-in DE-RCASP-2026-0041 --rcasp-nexus CARF801

# 5. Re-verify readiness score = 100/100 (exit 0)
carf-xml validate filings/2026/rcasp-de-fixed.xml --strict
```

### Example Broken vs. Fixed `<DocSpec>` & `<RelevantTransactions>`

```xml
<!-- BROKEN: triggers CARF-DOC-002, CARF-DOC-003, CARF-TXN-002, CARF-TXN-007 -->
<DocSpec>
  <DocTypeIndic>OECD2</DocTypeIndic>
  <DocRefId>DE2026-DUPLICATE-01</DocRefId>
</DocSpec>
<RelevantTransactions>
  <TransactionType>CRYPTO_SWAP</TransactionType>
  <AssetType>BTC</AssetType>
  <NumberOfTransactions>3</NumberOfTransactions>
  <NumberOfUnits>0.25</NumberOfUnits>
  <AggregateValue currCode="EURO">18500.00</AggregateValue>
</RelevantTransactions>

<!-- FIXED: passes CARF v2.0 / EU DAC8 pre-flight (100/100 READY) -->
<DocSpec>
  <DocTypeIndic>OECD1</DocTypeIndic>
  <DocRefId>DE2026-RCASP0041-USER-00001</DocRefId>
</DocSpec>
<RelevantTransactions>
  <TransactionType>CARF404</TransactionType>
  <AssetType>BTC</AssetType>
  <NumberOfTransactions>3</NumberOfTransactions>
  <NumberOfUnits>0.25</NumberOfUnits>
  <AggregateValue currCode="EUR">18500.00</AggregateValue>
</RelevantTransactions>
```

---

## 5. Browser-Local XML Studio (`0` Bytes Uploaded)

For tax teams and advisors who prefer a visual interface over CLI flags — including interactive XPath diagnostics, bulk 35-country TIN verification, RFC-4180 CSV-to-CARF v2.0 XML generation, and printable pre-flight audit reports — use **[CARF XML Studio](https://carfxml.cuhuuhoang.com/)**:

- **100% browser-local privacy:** Strict `CSP: connect-src 'self'` with zero server file uploads (`POST /api/upload` returns `404`).
- **Transparent one-time passes:** `$0` unlimited local validator, **`$99` Single-Entity 2027 Filing Pass**, and **`$249` Multi-Entity Tax Advisor Pass** (25 activations).
