"""CLI entry point for carf-xml (pure Python stdlib, offline)."""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
import sys

from . import __version__
from .converter import (
    SAMPLE_CARF_BROKEN_XML,
    SAMPLE_CARF_VALID_XML,
    SAMPLE_CSV,
    SAMPLE_DAC7_VALID_XML,
    csv_to_carf_xml,
)
from .sarif import to_markdown_summary, to_sarif
from .tin import validate_tin
from .validator import ValidationResult, validate_aeoi_xml


def _expand_files(patterns: list[str]) -> list[Path]:
    resolved: list[Path] = []
    seen: set[str] = set()
    for pat in patterns:
        matches = sorted(glob.glob(pat, recursive=True))
        candidates = matches if matches else [pat]
        for c in candidates:
            p = Path(c)
            key = str(p)
            if key not in seen:
                seen.add(key)
                resolved.append(p)
    return resolved


def _cmd_validate(args: argparse.Namespace) -> int:
    paths = _expand_files(args.files)
    if not paths:
        print("Error: no input XML files specified.", file=sys.stderr)
        return 2

    results: list[ValidationResult] = []
    for p in paths:
        if not p.is_file():
            print(f"Error: file not found: {p}", file=sys.stderr)
            return 2
        xml_text = p.read_text(encoding="utf-8")
        results.append(validate_aeoi_xml(xml_text, mode=args.schema, file_path=str(p)))

    if args.sarif:
        sarif_doc = to_sarif(results, tool_version=__version__)
        Path(args.sarif).write_text(json.dumps(sarif_doc, indent=2) + "\n", encoding="utf-8")

    if args.json_out:
        payload = {
            "version": __version__,
            "files": [r.to_dict() for r in results],
            "totalErrors": sum(int(r.summary["errors"]) for r in results),
            "totalWarnings": sum(int(r.summary["warnings"]) for r in results),
            "minReadinessScore": min((r.readiness_score for r in results), default=0),
        }
        Path(args.json_out).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.summary_out:
        Path(args.summary_out).write_text(to_markdown_summary(results), encoding="utf-8")

    for r in results:
        s = r.summary
        print(
            f"[{r.status}] {r.file_path} | schema={r.schema} score={r.readiness_score}/100 "
            f"errors={s['errors']} warnings={s['warnings']} tins={s['tinsValid']}/{s['tinsChecked']} "
            f"docs={s['uniqueDocRefIds']}/{s['totalDocs']}"
        )
        for d in r.diagnostics:
            print(f"  - {d.severity.upper()} {d.rule_id} L{d.line} {d.xpath}: {d.message}")

    total_errors = sum(int(r.summary["errors"]) for r in results)
    total_warnings = sum(int(r.summary["warnings"]) for r in results)
    if total_errors > 0 or (args.strict and total_warnings > 0):
        return 1
    return 0


def _cmd_convert(args: argparse.Namespace) -> int:
    in_path = Path(args.csv_file)
    if not in_path.is_file():
        print(f"Error: CSV file not found: {in_path}", file=sys.stderr)
        return 2

    xml = csv_to_carf_xml(
        in_path.read_text(encoding="utf-8"),
        tx_country=args.tx_country,
        rx_country=args.rx_country,
        reporting_period=args.period,
        message_type_indic=args.msg_indic,
        doc_type_indic=args.doc_indic,
        rcasp_name=args.rcasp_name,
        rcasp_in=args.rcasp_in,
        rcasp_country=args.rcasp_country,
        rcasp_city=args.rcasp_city,
        rcasp_nexus=args.rcasp_nexus,
    )

    if args.output:
        Path(args.output).write_text(xml, encoding="utf-8")
        res = validate_aeoi_xml(xml, mode="carf", file_path=args.output)
        print(f"Wrote {args.output} ({res.status}, score={res.readiness_score}/100, errors={res.summary['errors']})")
    else:
        sys.stdout.write(xml)
    return 0


def _cmd_sample(args: argparse.Namespace) -> int:
    fixtures = {
        "carf-valid": SAMPLE_CARF_VALID_XML,
        "carf-broken": SAMPLE_CARF_BROKEN_XML,
        "dac7-valid": SAMPLE_DAC7_VALID_XML,
        "csv": SAMPLE_CSV,
    }
    content = fixtures[args.kind]
    if args.output:
        Path(args.output).write_text(content, encoding="utf-8")
        print(f"Wrote sample fixture '{args.kind}' -> {args.output}")
    else:
        sys.stdout.write(content)
    return 0


def _cmd_check_tin(args: argparse.Namespace) -> int:
    res = validate_tin(args.country, args.tin)
    if args.json:
        print(json.dumps(res.to_dict(), indent=2))
    else:
        state = "VALID" if res.valid else "INVALID"
        mode = "checksum-verified" if res.checksum_verified else "format-only"
        detail = f" ({res.reason})" if res.reason else ""
        print(f"[{state}] {res.country} {res.tin_label} normalized={res.normalized} [{mode}]{detail}")
    return 0 if res.valid else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="carf-xml",
        description="Local-first OECD CARF v2.0, EU DAC8, and EU DAC7 AEOI XML validator & CSV converter.",
    )
    parser.add_argument("--version", action="version", version=f"carf-xml {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate one or more AEOI XML files (CARF v2.0 / EU DAC8 / EU DAC7).")
    p_val.add_argument("files", nargs="+", help="XML file paths or glob patterns.")
    p_val.add_argument("--schema", choices=["auto", "carf", "dac7"], default="auto")
    p_val.add_argument("--strict", action="store_true", help="Fail with exit code 1 on warnings as well as errors.")
    p_val.add_argument("--sarif", help="Write SARIF 2.1.0 report to path.")
    p_val.add_argument("--json-out", help="Write JSON validation report to path.")
    p_val.add_argument("--summary-out", help="Write Markdown summary table to path.")
    p_val.set_defaults(func=_cmd_validate)

    p_conv = sub.add_parser("convert", help="Convert an RFC-4180 CSV extract to OECD CARF v2.0 XML.")
    p_conv.add_argument("csv_file", help="Path to input CSV file.")
    p_conv.add_argument("-o", "--output", help="Destination XML path (defaults to stdout).")
    p_conv.add_argument("--tx-country", default="DE")
    p_conv.add_argument("--rx-country", default="DE")
    p_conv.add_argument("--period", default="2026-12-31")
    p_conv.add_argument("--msg-indic", choices=["CARF701", "CARF702", "CARF703"], default="CARF701")
    p_conv.add_argument("--doc-indic", choices=["OECD1", "OECD2", "OECD3", "OECD11"], default="OECD1")
    p_conv.add_argument("--rcasp-name", default="Nordic Digital Asset Custody GmbH")
    p_conv.add_argument("--rcasp-in", default="DE-RCASP-2026-0041")
    p_conv.add_argument("--rcasp-country", default="DE")
    p_conv.add_argument("--rcasp-city", default="Frankfurt am Main")
    p_conv.add_argument("--rcasp-nexus", choices=["CARF801", "CARF802", "CARF803", "CARF804", "CARF805"], default="CARF801")
    p_conv.set_defaults(func=_cmd_convert)

    p_samp = sub.add_parser("sample", help="Emit a built-in sample XML or CSV fixture.")
    p_samp.add_argument("kind", choices=["carf-valid", "carf-broken", "dac7-valid", "csv"])
    p_samp.add_argument("-o", "--output", help="Destination file path (defaults to stdout).")
    p_samp.set_defaults(func=_cmd_sample)

    p_tin = sub.add_parser("check-tin", help="Validate a taxpayer TIN against 35 EU-27 + OECD country rules.")
    p_tin.add_argument("country", help="ISO 3166-1 alpha-2 country code (e.g., DE, NL, ES, GB, CH).")
    p_tin.add_argument("tin", help="Tax Identification Number to verify.")
    p_tin.add_argument("--json", action="store_true", help="Output JSON result.")
    p_tin.set_defaults(func=_cmd_check_tin)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
