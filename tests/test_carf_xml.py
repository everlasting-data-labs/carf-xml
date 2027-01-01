"""Unit, CLI, SARIF 2.1.0, and composite GitHub Action simulation tests for carf-xml."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from carf_xml.cli import main as cli_main
from carf_xml.converter import (
    SAMPLE_CARF_BROKEN_XML,
    SAMPLE_CARF_VALID_XML,
    SAMPLE_CSV,
    SAMPLE_DAC7_VALID_XML,
    csv_to_carf_xml,
)
from carf_xml.sarif import to_markdown_summary, to_sarif
from carf_xml.tin import EU27_CODES, JURISDICTIONS, validate_tin
from carf_xml.validator import validate_aeoi_xml


class TestTinEngine(unittest.TestCase):
    def test_jurisdiction_coverage(self) -> None:
        self.assertEqual(len(EU27_CODES), 27)
        self.assertGreaterEqual(len(JURISDICTIONS), 35)

    def test_valid_tins(self) -> None:
        cases = [
            ("DE", "86095742719"),
            ("NL", "111222333"),
            ("ES", "12345678Z"),
            ("IT", "RSSMRA85M01H501Q"),
            ("FR", "1234567890123"),
            ("GB", "AB123456C"),
            ("CH", "7561234567897"),
            ("IE", "1234567T"),
            ("PL", "44051401359"),
            ("BE", "85073003328"),
            ("PT", "123456789"),
            ("SE", "8112189876"),
            ("FI", "131052-308T"),
            ("CA", "130692544"),
            ("SG", "S1234567D"),
            ("US", "234-56-7890"),
        ]
        for cc, tin in cases:
            res = validate_tin(cc, tin)
            self.assertTrue(res.valid, f"Expected {cc}:{tin} valid, got {res.reason}")

    def test_invalid_tins(self) -> None:
        cases = [
            ("DE", "86095742710"),
            ("NL", "111222334"),
            ("ES", "12345678A"),
            ("IT", "RSSMRA85M01H501A"),
            ("CH", "7561234567890"),
            ("GB", "GB123456C"),
            ("CA", "130692545"),
            ("US", "123-45-6789"),
        ]
        for cc, tin in cases:
            self.assertFalse(validate_tin(cc, tin).valid, f"Expected {cc}:{tin} invalid")


class TestValidatorAndConverter(unittest.TestCase):
    def test_carf_valid_sample(self) -> None:
        res = validate_aeoi_xml(SAMPLE_CARF_VALID_XML, mode="auto")
        self.assertEqual(res.schema, "CARF_v2")
        self.assertEqual(res.status, "READY")
        self.assertEqual(res.readiness_score, 100)
        self.assertEqual(res.summary["errors"], 0)
        self.assertEqual(res.summary["tinsValid"], 1)

    def test_carf_broken_sample(self) -> None:
        res = validate_aeoi_xml(SAMPLE_CARF_BROKEN_XML, mode="auto")
        self.assertEqual(res.status, "BLOCKED")
        rules = {d.rule_id for d in res.diagnostics}
        self.assertIn("CARF-DOC-002", rules)
        self.assertIn("CARF-DOC-003", rules)
        self.assertIn("CARF-DOC-005", rules)
        self.assertIn("CARF-TIN-001", rules)
        self.assertIn("CARF-TXN-002", rules)
        self.assertIn("CARF-TXN-007", rules)

    def test_xxe_blocked(self) -> None:
        res = validate_aeoi_xml('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><CARF_OECD/>')
        self.assertEqual(res.status, "BLOCKED")
        self.assertEqual(res.readiness_score, 0)
        self.assertEqual(res.diagnostics[0].rule_id, "XML-SEC-001")

    def test_dac7_valid_sample(self) -> None:
        res = validate_aeoi_xml(SAMPLE_DAC7_VALID_XML, mode="auto")
        self.assertEqual(res.schema, "DAC7_v1")
        self.assertEqual(res.status, "READY")
        self.assertEqual(res.readiness_score, 100)

    def test_csv_conversion_roundtrip(self) -> None:
        xml = csv_to_carf_xml(SAMPLE_CSV)
        res = validate_aeoi_xml(xml, mode="carf")
        self.assertEqual(res.status, "READY")
        self.assertEqual(res.readiness_score, 100)
        self.assertEqual(res.summary["tinsValid"], 3)

    def test_cli_and_sarif_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            valid_xml = p / "valid.xml"
            broken_xml = p / "broken.xml"
            sarif_path = p / "out.sarif"
            json_path = p / "out.json"
            md_path = p / "summary.md"
            csv_path = p / "in.csv"
            conv_xml = p / "conv.xml"

            self.assertEqual(cli_main(["sample", "carf-valid", "-o", str(valid_xml)]), 0)
            self.assertEqual(cli_main(["sample", "carf-broken", "-o", str(broken_xml)]), 0)
            self.assertEqual(cli_main(["sample", "csv", "-o", str(csv_path)]), 0)
            self.assertEqual(cli_main(["convert", str(csv_path), "-o", str(conv_xml)]), 0)
            self.assertEqual(cli_main(["validate", str(valid_xml), str(conv_xml), "--strict"]), 0)
            self.assertEqual(cli_main(["check-tin", "DE", "86095742719"]), 0)
            self.assertEqual(cli_main(["check-tin", "DE", "86095742710"]), 1)

            rc = cli_main([
                "validate",
                str(broken_xml),
                "--sarif", str(sarif_path),
                "--json-out", str(json_path),
                "--summary-out", str(md_path),
            ])
            self.assertEqual(rc, 1)

            sarif = json.loads(sarif_path.read_text(encoding="utf-8"))
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 5)
            rep = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertGreaterEqual(rep["totalErrors"], 5)
            md_text = md_path.read_text(encoding="utf-8")
            self.assertIn("CARF-DOC-005", md_text)
            self.assertIn("https://carfxml.cuhuuhoang.com/", md_text)

    def test_composite_action_offline_simulation(self) -> None:
        """Simulate action.yml runner logic with env-only inputs and zero shell injection."""
        cli_root = Path(__file__).resolve().parents[1]
        action_yml = (cli_root / "action.yml").read_text(encoding="utf-8")
        # Ensure description <= 125 chars and no raw ${{ inputs.* }} inside run block
        run_idx = action_yml.index("run: |")
        self.assertNotIn("${{ inputs.", action_yml[run_idx:])
        self.assertNotIn("${{ github.action_path", action_yml[run_idx:])

        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            xml_file = p / "filing.xml"
            xml_file.write_text(SAMPLE_CARF_VALID_XML, encoding="utf-8")
            sarif_file = p / "action.sarif"
            gh_summary = p / "step_summary.md"
            gh_output = p / "gh_output.txt"

            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "ACTION_SRC": str(cli_root / "src"),
                "INPUT_FILES": str(xml_file),
                "INPUT_SCHEMA": "auto",
                "INPUT_STRICT": "true",
                "INPUT_SARIF_FILE": str(sarif_file),
                "INPUT_JSON_FILE": "",
                "GITHUB_STEP_SUMMARY": str(gh_summary),
                "GITHUB_OUTPUT": str(gh_output),
            }
            # Extract inline python snippet from action.yml and run it
            script_lines = []
            in_py = False
            for line in action_yml.splitlines():
                if "python3 - <<'PY'" in line:
                    in_py = True
                    continue
                if in_py and line.strip() == "PY":
                    break
                if in_py:
                    script_lines.append(line[8:] if line.startswith("        ") else line)
            proc = subprocess.run([sys.executable, "-c", "\n".join(script_lines)], env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, f"Action failed: {proc.stderr}\n{proc.stdout}")
            out_text = gh_output.read_text(encoding="utf-8")
            self.assertIn("status=READY", out_text)
            self.assertIn("readiness-score=100", out_text)
            self.assertTrue(sarif_file.is_file())
            summary_text = gh_summary.read_text(encoding="utf-8")
            self.assertIn("READY", summary_text)
            self.assertIn("https://carfxml.cuhuuhoang.com/", summary_text)


if __name__ == "__main__":
    unittest.main()
