# `carf-xml` — OECD CARF v2.0, EU DAC8 & EU DAC7 AEOI XML Validator

Zero-dependency, pure Python standard-library CLI and offline Composite GitHub Action for pre-flight validation and generation of **OECD CARF v2.0 (`CARF_OECD`, `urn:oecd:ties:carf:v2`)**, **EU DAC8 (Directive 2023/2226)**, and **EU DAC7 (`DPI_OECD`, `urn:oecd:ties:dpi:v1`)** tax compliance XML submissions.

Browser-local web studio: **[https://carfxml.cuhuuhoang.com/](https://carfxml.cuhuuhoang.com/)** (0 bytes uploaded).

## Highlights

- **100% Offline & Zero Dependencies:** Uses Python 3.10+ standard library only (`xml.parsers.expat`, `csv`, `json`), with explicit XXE/DOCTYPE blocking (`XML-SEC-001`).
- **35-Jurisdiction TIN Checksum Engine:** Validates all 27 EU Member States plus `GB, CH, NO, US, CA, AU, JP, SG` (ISO 7064 Mod 11,10, Dutch 11-proef, Spanish Mod 23, Italian Codice Fiscale, Polish PESEL/NIP, Belgian Mod 97, Swiss AHV13/UID, etc.).
- **AEOI Semantic & Structural Rules:** Verifies `MessageSpec`, `MessageTypeIndic` (`CARF701/702/703` & `DPI401/402/403`) vs `DocTypeIndic` (`OECD0..3`/`OECD10..13`) consistency, `CorrDocRefId`, global `DocRefId` collision detection, `ReportingRCASP` nexus (`CARF801..805`), transaction codes (`CARF401..404`, `CARF501..509`, `CARF601..607`), numeric amounts/units, and ISO 4217 currency codes.
- **CI/CD Native:** Emits SARIF 2.1.0 for GitHub Code Scanning, structured JSON reports, and Markdown tables for `$GITHUB_STEP_SUMMARY`.

## CLI Usage

```bash
pip install carf-xml

# Emit built-in sample fixtures
carf-xml sample carf-valid -o filing-2026.xml
carf-xml sample dac7-valid -o dac7-2026.xml

# Validate with strict mode, SARIF 2.1.0, JSON, and Markdown summary
carf-xml validate filing-2026.xml --strict --sarif results.sarif --json-out report.json --summary-out summary.md

# Convert RFC-4180 CSV extract to OECD CARF v2.0 XML
carf-xml convert users-2026.csv -o filing-2026.xml --rcasp-in DE-RCASP-2026-0041

# Verify an individual jurisdiction TIN checksum
carf-xml check-tin DE 86095742719
```

## GitHub Action Usage

```yaml
- name: Validate OECD CARF v2.0 / EU DAC8 XML
  uses: everlasting-data-labs/carf-xml@v0.1.0
  with:
    files: "filings/2026/*.xml"
    strict: "true"
    sarif-file: "carf-results.sarif"
```

## License

MIT — Everlasting Data Labs.
