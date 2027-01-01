"""SARIF 2.1.0 and GitHub Step Summary Markdown emitters for carf-xml."""

from __future__ import annotations

from .validator import ValidationResult


def _sarif_level(severity: str) -> str:
    if severity == "error":
        return "error"
    if severity == "warning":
        return "warning"
    return "note"


def to_sarif(results: list[ValidationResult], tool_version: str = "0.1.1") -> dict[str, object]:
    rules_map: dict[str, dict[str, object]] = {}
    sarif_results: list[dict[str, object]] = []

    for res in results:
        uri = res.file_path.replace("\\", "/")
        for d in res.diagnostics:
            if d.rule_id not in rules_map:
                rules_map[d.rule_id] = {
                    "id": d.rule_id,
                    "shortDescription": {"text": f"OECD AEOI compliance check {d.rule_id}"},
                    "help": {"text": d.remediation},
                    "defaultConfiguration": {"level": _sarif_level(d.severity)},
                }
            sarif_results.append({
                "ruleId": d.rule_id,
                "level": _sarif_level(d.severity),
                "message": {"text": f"{d.message} (XPath: {d.xpath})"},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
                            "region": {"startLine": max(1, d.line)},
                        }
                    }
                ],
            })

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "carf-xml",
                        "version": tool_version,
                        "informationUri": "https://carfxml.cuhuuhoang.com/",
                        "rules": list(rules_map.values()),
                    }
                },
                "results": sarif_results,
            }
        ],
    }


def to_markdown_summary(results: list[ValidationResult]) -> str:
    lines = [
        "## OECD CARF v2.0 / EU DAC8 & DAC7 Pre-Flight Validation Summary",
        "",
        "| File | Schema | Status | Readiness | Errors | Warnings | TINs Valid | Unique DocRefIds |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in results:
        s = r.summary
        lines.append(
            f"| `{r.file_path}` | `{r.schema}` | **{r.status}** | `{r.readiness_score}/100` | {s['errors']} | {s['warnings']} | {s['tinsValid']}/{s['tinsChecked']} | {s['uniqueDocRefIds']}/{s['totalDocs']} |"
        )

    all_diags = [(r.file_path, d) for r in results for d in r.diagnostics]
    if all_diags:
        lines.extend([
            "",
            "### Diagnostic Findings",
            "",
            "| File | Rule | Severity | Location | Message |",
            "| :--- | :--- | :---: | :--- | :--- |",
        ])
        for fp, d in all_diags[:100]:
            msg = d.message.replace("|", "\\|")
            lines.append(f"| `{fp}` | `{d.rule_id}` | `{d.severity.upper()}` | `{d.xpath}` (L{d.line}) | {msg} |")
    else:
        lines.extend(["", "Zero schema, DocRefId, transaction code, or TIN checksum issues detected."])

    lines.extend([
        "",
        "> **Need interactive local-first XML repair, CSV-to-CARF v2.0 generation, 35-country TIN verification, or multi-jurisdiction audit reports (`0` bytes uploaded)?** "
        "Open **[CARF XML Studio](https://carfxml.cuhuuhoang.com/)** "
        "(`$0` validator · `$99` Single-Entity 2027 Pass · `$249` Multi-Entity Advisor Pass) · "
        "[2027 Filing Guide](https://carfxml.cuhuuhoang.com/dac8-carf-2027-filing-guide)",
        "",
    ])
    return "\n".join(lines)
