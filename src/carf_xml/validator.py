"""Pure-stdlib OECD CARF v2.0 / EU DAC8 & EU DAC7 AEOI XML validator with XXE protection."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from xml.parsers import expat

from .tin import EU27_CODES, validate_tin

CARF_NS = "urn:oecd:ties:carf:v2"
DAC7_NS_PREFIX = "urn:oecd:ties:dpi:v1"

ISO_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
ISO_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
ISO_DATE_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
ISO_TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?(Z|[+-]\d{2}:\d{2})?$")
DECIMAL_RE = re.compile(r"^-?\d+(\.\d+)?$")

CARF_MSG_INDICS = {"CARF701", "CARF702", "CARF703"}
DAC7_MSG_INDICS = {"DPI401", "DPI402", "DPI403"}
LIVE_DOC_INDICS = {"OECD0", "OECD1", "OECD2", "OECD3"}
TEST_DOC_INDICS = {"OECD10", "OECD11", "OECD12", "OECD13"}
ALL_DOC_INDICS = LIVE_DOC_INDICS | TEST_DOC_INDICS
CORR_DOC_INDICS = {"OECD2", "OECD3", "OECD12", "OECD13"}
CARF_NEXUS_CODES = {"CARF801", "CARF802", "CARF803", "CARF804", "CARF805"}
ALL_CARF_TXN_CODES = {
    "CARF401", "CARF402", "CARF403", "CARF404",
    "CARF501", "CARF502", "CARF503", "CARF504", "CARF505", "CARF506", "CARF507", "CARF508", "CARF509",
    "CARF601", "CARF602", "CARF603", "CARF604", "CARF605", "CARF606", "CARF607",
}
MAJOR_CURRENCIES = {
    "EUR", "USD", "GBP", "CHF", "JPY", "CAD", "AUD", "NZD", "SEK", "NOK", "DKK",
    "PLN", "CZK", "HUF", "RON", "BGN", "SGD", "HKD", "KRW", "MXN", "BRL", "ZAR", "TRY", "INR", "CNY",
}


@dataclass
class XmlNode:
    tag: str
    local_name: str
    attributes: dict[str, str]
    line: int
    xpath: str
    children: list["XmlNode"] = field(default_factory=list)
    text: str = ""


@dataclass
class Diagnostic:
    rule_id: str
    severity: str  # error | warning | info
    category: str
    xpath: str
    line: int
    message: str
    remediation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "ruleId": self.rule_id,
            "severity": self.severity,
            "category": self.category,
            "xpath": self.xpath,
            "line": self.line,
            "message": self.message,
            "remediation": self.remediation,
        }


@dataclass
class ValidationResult:
    schema: str
    readiness_score: int
    status: str
    diagnostics: list[Diagnostic]
    summary: dict[str, object]
    file_path: str = "input.xml"

    def to_dict(self) -> dict[str, object]:
        return {
            "file": self.file_path,
            "schema": self.schema,
            "readinessScore": self.readiness_score,
            "status": self.status,
            "summary": self.summary,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
        }


def _parse_xml_safe(xml_text: str) -> tuple[XmlNode | None, list[Diagnostic]]:
    cleaned = xml_text.lstrip("\ufeff")
    if not cleaned.strip():
        return None, [Diagnostic("XML-EMPTY", "error", "xml", "/", 1, "Input XML document is empty.", "Provide a non-empty AEOI XML document.")]
    if re.search(r"<!(?:DOCTYPE|ENTITY)\b", cleaned, flags=re.IGNORECASE):
        return None, [Diagnostic("XML-SEC-001", "error", "xml", "/", 1, "DOCTYPE and ENTITY declarations are forbidden for XXE safety.", "Remove DOCTYPE/ENTITY declarations from AEOI XML files.")]

    stack: list[XmlNode] = []
    root: XmlNode | None = None
    parser = expat.ParserCreate()

    def on_start(name: str, attrs: dict[str, str]) -> None:
        nonlocal root
        local = name.split(":", 1)[1] if ":" in name else name
        parent = stack[-1] if stack else None
        idx = sum(1 for c in parent.children if c.local_name == local) + 1 if parent else 1
        xpath = f"{parent.xpath}/{local}[{idx}]" if parent else f"/{local}"
        node = XmlNode(tag=name, local_name=local, attributes=dict(attrs), line=parser.CurrentLineNumber, xpath=xpath)
        if parent:
            parent.children.append(node)
        elif root is None:
            root = node
        stack.append(node)

    def on_end(name: str) -> None:
        if stack:
            stack.pop()

    def on_data(data: str) -> None:
        if stack:
            stack[-1].text += data

    parser.StartElementHandler = on_start
    parser.EndElementHandler = on_end
    parser.CharacterDataHandler = on_data

    try:
        parser.Parse(cleaned.encode("utf-8"), True)
    except expat.ExpatError as exc:
        return None, [
            Diagnostic(
                "XML-SYNTAX",
                "error",
                "xml",
                "/",
                exc.lineno or 1,
                f"XML well-formedness error: {exc}",
                "Fix XML syntax errors before re-running AEOI validation.",
            )
        ]

    return root, []


def _child(node: XmlNode | None, local: str) -> XmlNode | None:
    if node is None:
        return None
    for c in node.children:
        if c.local_name == local:
            return c
    return None


def _children(node: XmlNode | None, local: str) -> list[XmlNode]:
    return [c for c in node.children if c.local_name == local] if node else []


def _descendants(node: XmlNode | None, local: str) -> list[XmlNode]:
    if node is None:
        return []
    out: list[XmlNode] = []

    def walk(cur: XmlNode) -> None:
        for c in cur.children:
            if c.local_name == local:
                out.append(c)
            walk(c)

    walk(node)
    return out


def _text(node: XmlNode | None, local: str | None = None) -> str:
    target = _child(node, local) if local else node
    return target.text.strip() if target else ""


def _validate_tin_node(tin_node: XmlNode, fallback_cc: str, tag: str, diags: list[Diagnostic], summary: dict[str, object]) -> None:
    unknown = tin_node.attributes.get("unknown", "").lower() in {"true", "1"}
    issued_by = (tin_node.attributes.get("issuedBy") or fallback_cc or "").strip().upper()
    val = tin_node.text.strip()
    if unknown:
        if val and val != "NOTIN":
            diags.append(Diagnostic(f"{tag}-TIN-002", "warning", "tin", tin_node.xpath, tin_node.line, "TIN marked unknown='true' should be empty or 'NOTIN'.", "Clear TIN value when unknown='true'."))
        return

    summary["tinsChecked"] = int(summary["tinsChecked"]) + 1
    if not issued_by:
        summary["tinsInvalid"] = int(summary["tinsInvalid"]) + 1
        diags.append(Diagnostic(f"{tag}-TIN-001", "error", "tin", tin_node.xpath, tin_node.line, f"TIN '{val}' missing issuedBy attribute and ResCountryCode.", "Add issuedBy='XX' to <TIN>."))
        return

    res = validate_tin(issued_by, val)
    if res.valid:
        summary["tinsValid"] = int(summary["tinsValid"]) + 1
    else:
        summary["tinsInvalid"] = int(summary["tinsInvalid"]) + 1
        diags.append(
            Diagnostic(
                f"{tag}-TIN-001",
                "error",
                "tin",
                tin_node.xpath,
                tin_node.line,
                f"Invalid {res.country_name} {res.tin_label} '{val}' (issuedBy={issued_by}): {res.reason}",
                f"Correct the {res.country_name} TIN format or check digit.",
            )
        )


def _validate_doc_specs(root: XmlNode, msg_indic: str, tag: str, diags: list[Diagnostic], summary: dict[str, object]) -> None:
    seen: dict[str, int] = {}
    live_count = 0
    test_count = 0
    is_new = msg_indic in {"CARF701", "DPI401"}
    is_corr = msg_indic in {"CARF702", "DPI402"}

    for ds in _descendants(root, "DocSpec"):
        summary["totalDocs"] = int(summary["totalDocs"]) + 1
        indic_node = _child(ds, "DocTypeIndic")
        indic = _text(indic_node)
        ref_node = _child(ds, "DocRefId")
        ref_id = _text(ref_node)
        corr_node = _child(ds, "CorrDocRefId")
        corr_id = _text(corr_node)

        if indic not in ALL_DOC_INDICS:
            diags.append(Diagnostic(f"{tag}-DOC-001", "error", "docspec", indic_node.xpath if indic_node else ds.xpath, indic_node.line if indic_node else ds.line, f"Invalid DocTypeIndic '{indic or '(empty)'}'.", "Use OECD0-3 (production) or OECD10-13 (test)."))
        else:
            if indic in LIVE_DOC_INDICS:
                live_count += 1
            if indic in TEST_DOC_INDICS:
                test_count += 1
            if is_new and indic in CORR_DOC_INDICS:
                diags.append(Diagnostic(f"{tag}-DOC-002", "error", "docspec", indic_node.xpath if indic_node else ds.xpath, indic_node.line if indic_node else ds.line, f"DocTypeIndic '{indic}' conflicts with new-data MessageTypeIndic '{msg_indic}'.", "Use OECD1/OECD11 for new-data messages or switch to correction MessageTypeIndic."))
            if is_corr and indic in {"OECD1", "OECD11"}:
                diags.append(Diagnostic(f"{tag}-DOC-002", "error", "docspec", indic_node.xpath if indic_node else ds.xpath, indic_node.line if indic_node else ds.line, f"DocTypeIndic '{indic}' cannot appear inside correction message '{msg_indic}'.", "Use OECD2/OECD3 or OECD12/OECD13."))
            if indic in CORR_DOC_INDICS and not corr_id:
                diags.append(Diagnostic(f"{tag}-DOC-003", "error", "docspec", ds.xpath, ds.line, f"DocTypeIndic '{indic}' requires <CorrDocRefId>.", "Provide <CorrDocRefId> pointing to the prior DocRefId."))
            if indic in {"OECD1", "OECD11"} and corr_id:
                diags.append(Diagnostic(f"{tag}-DOC-003", "error", "docspec", corr_node.xpath if corr_node else ds.xpath, corr_node.line if corr_node else ds.line, f"New record ({indic}) must not include <CorrDocRefId>.", "Remove <CorrDocRefId> for new submissions."))

        if not ref_id:
            diags.append(Diagnostic(f"{tag}-DOC-005", "error", "docspec", ref_node.xpath if ref_node else ds.xpath, ref_node.line if ref_node else ds.line, "Missing required <DocRefId>.", "Assign a globally unique DocRefId."))
        else:
            if len(ref_id) > 200:
                diags.append(Diagnostic(f"{tag}-DOC-005", "error", "docspec", ref_node.xpath if ref_node else ds.xpath, ref_node.line if ref_node else ds.line, f"DocRefId exceeds 200 characters ({len(ref_id)}).", "Shorten DocRefId to <= 200 characters."))
            if ref_id in seen:
                summary["duplicateDocRefIds"] = int(summary["duplicateDocRefIds"]) + 1
                diags.append(Diagnostic(f"{tag}-DOC-005", "error", "docspec", ref_node.xpath if ref_node else ds.xpath, ref_node.line if ref_node else ds.line, f"Duplicate DocRefId '{ref_id}' (first declared on line {seen[ref_id]}).", "Ensure every DocSpec has a unique DocRefId."))
            else:
                seen[ref_id] = ref_node.line if ref_node else ds.line

    summary["uniqueDocRefIds"] = len(seen)
    if live_count > 0 and test_count > 0:
        diags.append(Diagnostic(f"{tag}-DOC-004", "error", "docspec", root.xpath, root.line, "Mixed production (OECD0-3) and test (OECD10-13) DocTypeIndic values.", "Use production or test indicators consistently."))


def _validate_message_spec(root: XmlNode, schema: str, diags: list[Diagnostic], summary: dict[str, object]) -> None:
    tag = "CARF" if schema == "CARF_v2" else "DAC7"
    msg = _child(root, "MessageSpec")
    if msg is None:
        diags.append(Diagnostic(f"{tag}-MSG-001", "error", "message", root.xpath, root.line, "Missing required <MessageSpec> element.", "Add <MessageSpec> header."))
        return

    tx = _text(msg, "TransmittingCountry").upper()
    rx = _text(msg, "ReceivingCountry").upper()
    mtype = _text(msg, "MessageType")
    mindic = _text(msg, "MessageTypeIndic")
    mref = _text(msg, "MessageRefId")
    period = _text(msg, "ReportingPeriod")
    ts = _text(msg, "Timestamp")
    sending_in = _text(msg, "SendingEntityIN")

    summary.update({
        "transmittingCountry": tx,
        "receivingCountry": rx,
        "messageType": mtype,
        "messageTypeIndic": mindic,
        "messageRefId": mref,
        "reportingPeriod": period,
    })

    if not ISO_COUNTRY_RE.fullmatch(tx):
        diags.append(Diagnostic(f"{tag}-MSG-002", "error", "message", (_child(msg, "TransmittingCountry") or msg).xpath, (_child(msg, "TransmittingCountry") or msg).line, f"Invalid TransmittingCountry '{tx}'.", "Use ISO 3166-1 alpha-2 country code."))
    if not ISO_COUNTRY_RE.fullmatch(rx):
        diags.append(Diagnostic(f"{tag}-MSG-003", "error", "message", (_child(msg, "ReceivingCountry") or msg).xpath, (_child(msg, "ReceivingCountry") or msg).line, f"Invalid ReceivingCountry '{rx}'.", "Use ISO 3166-1 alpha-2 country code."))
    expected_type = "CARF" if schema == "CARF_v2" else "DPI"
    if mtype != expected_type:
        diags.append(Diagnostic(f"{tag}-MSG-004", "error", "message", (_child(msg, "MessageType") or msg).xpath, (_child(msg, "MessageType") or msg).line, f"MessageType must be '{expected_type}' (found '{mtype}').", f"Set <MessageType>{expected_type}</MessageType>."))
    allowed = CARF_MSG_INDICS if schema == "CARF_v2" else DAC7_MSG_INDICS
    if mindic not in allowed:
        diags.append(Diagnostic(f"{tag}-MSG-005", "error", "message", (_child(msg, "MessageTypeIndic") or msg).xpath, (_child(msg, "MessageTypeIndic") or msg).line, f"Invalid MessageTypeIndic '{mindic}'.", f"Use one of: {', '.join(sorted(allowed))}."))
    if not mref or len(mref) > 170:
        diags.append(Diagnostic(f"{tag}-MSG-006", "error", "message", (_child(msg, "MessageRefId") or msg).xpath, (_child(msg, "MessageRefId") or msg).line, "MessageRefId missing or >170 characters.", "Provide a unique MessageRefId."))
    if not ISO_DATE_RE.fullmatch(period):
        diags.append(Diagnostic(f"{tag}-MSG-007", "error", "message", (_child(msg, "ReportingPeriod") or msg).xpath, (_child(msg, "ReportingPeriod") or msg).line, f"Invalid ReportingPeriod '{period}'.", "Use YYYY-MM-DD (e.g., 2026-12-31)."))
    elif schema == "CARF_v2" and int(period[:4]) < 2026:
        diags.append(Diagnostic("CARF-MSG-008", "warning", "message", (_child(msg, "ReportingPeriod") or msg).xpath, (_child(msg, "ReportingPeriod") or msg).line, f"ReportingPeriod '{period}' precedes first mandatory CARF/DAC8 year (2026-12-31).", "Verify reporting year."))
    if not ISO_TIMESTAMP_RE.fullmatch(ts):
        diags.append(Diagnostic(f"{tag}-MSG-009", "error", "message", (_child(msg, "Timestamp") or msg).xpath, (_child(msg, "Timestamp") or msg).line, f"Invalid Timestamp '{ts}'.", "Use ISO 8601 datetime (YYYY-MM-DDTHH:MM:SSZ)."))
    if schema == "CARF_v2" and tx in EU27_CODES and not sending_in:
        diags.append(Diagnostic("CARF-MSG-010", "warning", "message", msg.xpath, msg.line, f"EU DAC8 filing from '{tx}' omits <SendingEntityIN>.", "Add <SendingEntityIN> for EU portal compatibility."))


def validate_aeoi_xml(xml_text: str, mode: str = "auto", file_path: str = "input.xml") -> ValidationResult:
    summary: dict[str, object] = {
        "transmittingCountry": "",
        "receivingCountry": "",
        "reportingPeriod": "",
        "messageType": "",
        "messageTypeIndic": "",
        "messageRefId": "",
        "totalDocs": 0,
        "uniqueDocRefIds": 0,
        "duplicateDocRefIds": 0,
        "reportingEntities": 0,
        "reportableRecords": 0,
        "transactions": 0,
        "tinsChecked": 0,
        "tinsValid": 0,
        "tinsInvalid": 0,
        "currencies": [],
        "transactionCodes": [],
        "errors": 0,
        "warnings": 0,
    }

    root, parse_errors = _parse_xml_safe(xml_text)
    if parse_errors or root is None:
        summary["errors"] = len(parse_errors)
        return ValidationResult("UNKNOWN", 0, "BLOCKED", parse_errors, summary, file_path)

    diags: list[Diagnostic] = []
    namespaces = [v.strip() for k, v in root.attributes.items() if k == "xmlns" or k.startswith("xmlns:")]

    detected = "UNKNOWN"
    if mode == "carf" or (mode == "auto" and root.local_name == "CARF_OECD"):
        detected = "CARF_v2"
    elif mode == "dac7" or (mode == "auto" and root.local_name == "DPI_OECD"):
        detected = "DAC7_v1"

    currencies: set[str] = set()
    codes: set[str] = set()

    if detected == "UNKNOWN":
        diags.append(Diagnostic("AEOI-ROOT-001", "error", "schema", root.xpath, root.line, f"Unrecognized root <{root.tag}>. Expected <CARF_OECD> or <DPI_OECD>.", "Use <CARF_OECD xmlns='urn:oecd:ties:carf:v2'> or <DPI_OECD xmlns='urn:oecd:ties:dpi:v1'>."))
    elif detected == "CARF_v2":
        if root.local_name != "CARF_OECD":
            diags.append(Diagnostic("CARF-NS-001", "error", "schema", root.xpath, root.line, f"Expected <CARF_OECD>, found <{root.tag}>.", "Rename root element to CARF_OECD."))
        if CARF_NS not in namespaces:
            diags.append(Diagnostic("CARF-NS-001", "error", "schema", root.xpath, root.line, f"Missing OECD CARF v2.0 namespace '{CARF_NS}'.", f"Add xmlns=\"{CARF_NS}\" to <CARF_OECD>."))
        if root.attributes.get("version") and root.attributes.get("version") != "2.0":
            diags.append(Diagnostic("CARF-NS-002", "warning", "schema", root.xpath, root.line, f"CARF_OECD version is '{root.attributes.get('version')}'; expected '2.0'.", 'Set version="2.0".'))
        _validate_message_spec(root, "CARF_v2", diags, summary)
        _validate_doc_specs(root, str(summary["messageTypeIndic"]), "CARF", diags, summary)

        bodies = _children(root, "CARFBody")
        if not bodies:
            diags.append(Diagnostic("CARF-BODY-001", "error", "schema", root.xpath, root.line, "Missing required <CARFBody> element.", "Add <CARFBody>."))
        for body in bodies:
            rcasp = _child(body, "ReportingRCASP")
            if rcasp is None:
                diags.append(Diagnostic("CARF-RCASP-001", "error", "rcasp", body.xpath, body.line, "Missing <ReportingRCASP> inside <CARFBody>.", "Add <ReportingRCASP>."))
            else:
                summary["reportingEntities"] = int(summary["reportingEntities"]) + 1
                rcc = _text(rcasp, "ResCountryCode").upper()
                if not ISO_COUNTRY_RE.fullmatch(rcc):
                    diags.append(Diagnostic("CARF-RCASP-002", "error", "rcasp", (_child(rcasp, "ResCountryCode") or rcasp).xpath, (_child(rcasp, "ResCountryCode") or rcasp).line, f"Invalid ReportingRCASP ResCountryCode '{rcc}'.", "Use ISO alpha-2 country code."))
                if not _text(rcasp, "IN"):
                    diags.append(Diagnostic("CARF-RCASP-003", "error", "rcasp", rcasp.xpath, rcasp.line, "ReportingRCASP missing <IN>.", "Add RCASP identification number."))
                if not _text(rcasp, "Name"):
                    diags.append(Diagnostic("CARF-RCASP-003", "error", "rcasp", rcasp.xpath, rcasp.line, "ReportingRCASP missing <Name>.", "Add legal RCASP name."))
                nexus = _text(rcasp, "Nexus")
                if nexus not in CARF_NEXUS_CODES:
                    diags.append(Diagnostic("CARF-RCASP-004", "error", "rcasp", (_child(rcasp, "Nexus") or rcasp).xpath, (_child(rcasp, "Nexus") or rcasp).line, f"Invalid ReportingRCASP Nexus '{nexus}'.", "Use CARF801-CARF805."))

            users: list[XmlNode] = []
            for grp in _children(body, "ReportingGroup"):
                users.extend(_children(grp, "CryptoUser"))
                users.extend(_children(grp, "ReportableUser"))
            direct = _children(body, "CryptoUser")
            if direct:
                diags.append(Diagnostic("CARF-BODY-002", "warning", "schema", direct[0].xpath, direct[0].line, "<CryptoUser> should be wrapped inside <ReportingGroup>.", "Place <CryptoUser> inside <ReportingGroup>."))
                users.extend(direct)
            if summary["messageTypeIndic"] == "CARF703" and users:
                diags.append(Diagnostic("CARF-BODY-003", "error", "message", users[0].xpath, users[0].line, f"Nil/Void message (CARF703) contains {len(users)} CryptoUser record(s).", "Remove CryptoUser records or switch to CARF701/CARF702."))

            for user in users:
                summary["reportableRecords"] = int(summary["reportableRecords"]) + 1
                acct = _child(user, "User") or user
                indiv = _child(acct, "Individual")
                entity = _child(acct, "Entity")
                if not indiv and not entity:
                    diags.append(Diagnostic("CARF-USER-001", "error", "schema", user.xpath, user.line, "<CryptoUser> missing <Individual> or <Entity>.", "Add party identification."))
                party = indiv or entity
                if party:
                    res_cc = _text(party, "ResCountryCode").upper()
                    if not ISO_COUNTRY_RE.fullmatch(res_cc):
                        diags.append(Diagnostic("CARF-USER-002", "error", "tin", (_child(party, "ResCountryCode") or party).xpath, (_child(party, "ResCountryCode") or party).line, f"Invalid user ResCountryCode '{res_cc}'.", "Provide valid ISO alpha-2 country code."))
                    tins = _children(party, "TIN")
                    if not tins:
                        diags.append(Diagnostic("CARF-USER-003", "warning", "tin", party.xpath, party.line, "User record has no <TIN> element.", "Add validated taxpayer <TIN>."))
                    for t in tins:
                        _validate_tin_node(t, res_cc, "CARF", diags, summary)
                    if indiv:
                        bdate = _text(_child(indiv, "BirthInfo"), "BirthDate")
                        if bdate and not ISO_DATE_RE.fullmatch(bdate):
                            diags.append(Diagnostic("CARF-USER-004", "error", "schema", indiv.xpath, indiv.line, f"Invalid BirthDate '{bdate}'.", "Format BirthDate as YYYY-MM-DD."))
                        elif not bdate:
                            diags.append(Diagnostic("CARF-USER-004", "warning", "schema", indiv.xpath, indiv.line, "Individual user omits BirthDate.", "Provide BirthDate for EU DAC8/CARF."))
                    for cp in _children(user, "ControllingPerson") + _children(acct, "ControllingPerson"):
                        cp_i = _child(cp, "Individual") or cp
                        cp_cc = _text(cp_i, "ResCountryCode").upper() or res_cc
                        for t in _children(cp_i, "TIN"):
                            _validate_tin_node(t, cp_cc, "CARF", diags, summary)

                txns = _children(user, "RelevantTransactions") + _children(user, "RelevantTransaction") + _children(user, "CryptoTransaction")
                if not txns and summary["messageTypeIndic"] != "CARF703":
                    diags.append(Diagnostic("CARF-TXN-001", "warning", "transaction", user.xpath, user.line, "CryptoUser has zero <RelevantTransactions> blocks.", "Confirm reportable activity."))
                for txn in txns:
                    summary["transactions"] = int(summary["transactions"]) + 1
                    cnode = _child(txn, "TransactionType") or _child(txn, "ExchangeType") or _child(txn, "TransferType")
                    tcode = _text(cnode)
                    if tcode not in ALL_CARF_TXN_CODES:
                        diags.append(Diagnostic("CARF-TXN-002", "error", "transaction", cnode.xpath if cnode else txn.xpath, cnode.line if cnode else txn.line, f"Invalid CARF transaction code '{tcode}'.", "Use CARF401-404, CARF501-509, or CARF601-607."))
                    else:
                        codes.add(tcode)
                    if not (_text(txn, "AssetType") or _text(txn, "CryptoAssetType")):
                        diags.append(Diagnostic("CARF-TXN-003", "error", "transaction", txn.xpath, txn.line, "Missing <AssetType>.", "Specify crypto-asset type."))
                    cnt = _text(txn, "NumberOfTransactions")
                    if not re.fullmatch(r"[1-9]\d*", cnt):
                        diags.append(Diagnostic("CARF-TXN-004", "error", "transaction", (_child(txn, "NumberOfTransactions") or txn).xpath, (_child(txn, "NumberOfTransactions") or txn).line, f"Invalid NumberOfTransactions '{cnt}'.", "Provide positive integer >= 1."))
                    units = _text(txn, "NumberOfUnits")
                    if not DECIMAL_RE.fullmatch(units) or float(units) < 0:
                        diags.append(Diagnostic("CARF-TXN-005", "error", "transaction", (_child(txn, "NumberOfUnits") or txn).xpath, (_child(txn, "NumberOfUnits") or txn).line, f"Invalid NumberOfUnits '{units}'.", "Provide non-negative decimal."))
                    vnode = _child(txn, "AggregateValue") or _child(txn, "FairMarketValue") or _child(txn, "Amount")
                    vstr = _text(vnode)
                    curr = (vnode.attributes.get("currCode", "") if vnode else "").strip().upper()
                    if vnode is None or not DECIMAL_RE.fullmatch(vstr) or float(vstr) < 0:
                        diags.append(Diagnostic("CARF-TXN-006", "error", "transaction", vnode.xpath if vnode else txn.xpath, vnode.line if vnode else txn.line, f"Invalid AggregateValue '{vstr}'.", "Provide non-negative fiat amount."))
                    if not ISO_CURRENCY_RE.fullmatch(curr):
                        diags.append(Diagnostic("CARF-TXN-007", "error", "transaction", vnode.xpath if vnode else txn.xpath, vnode.line if vnode else txn.line, f"Invalid ISO 4217 currCode '{curr}'.", "Set 3-letter ISO 4217 currCode (e.g. EUR)."))
                    else:
                        currencies.add(curr)
                        if curr not in MAJOR_CURRENCIES:
                            diags.append(Diagnostic("CARF-TXN-008", "info", "transaction", vnode.xpath if vnode else txn.xpath, vnode.line if vnode else txn.line, f"Non-major ISO 4217 currency '{curr}'.", "Confirm receiving authority accepts currency."))
    elif detected == "DAC7_v1":
        if root.local_name != "DPI_OECD":
            diags.append(Diagnostic("DAC7-NS-001", "error", "schema", root.xpath, root.line, f"Expected <DPI_OECD>, found <{root.tag}>.", "Use <DPI_OECD>."))
        if not any(ns.startswith(DAC7_NS_PREFIX) for ns in namespaces):
            diags.append(Diagnostic("DAC7-NS-001", "error", "schema", root.xpath, root.line, f"Missing OECD DPI/DAC7 namespace '{DAC7_NS_PREFIX}'.", 'Add xmlns="urn:oecd:ties:dpi:v1".'))
        _validate_message_spec(root, "DAC7_v1", diags, summary)
        _validate_doc_specs(root, str(summary["messageTypeIndic"]), "DAC7", diags, summary)

        bodies = _children(root, "DPIBody")
        if not bodies:
            diags.append(Diagnostic("DAC7-BODY-001", "error", "schema", root.xpath, root.line, "Missing required <DPIBody>.", "Add <DPIBody>."))
        for body in bodies:
            po = _child(body, "PlatformOperator")
            if po is None:
                diags.append(Diagnostic("DAC7-PO-001", "error", "rcasp", body.xpath, body.line, "Missing <PlatformOperator>.", "Add <PlatformOperator>."))
            else:
                summary["reportingEntities"] = int(summary["reportingEntities"]) + 1
                pcc = _text(po, "ResCountryCode").upper()
                if not ISO_COUNTRY_RE.fullmatch(pcc):
                    diags.append(Diagnostic("DAC7-PO-002", "error", "rcasp", (_child(po, "ResCountryCode") or po).xpath, (_child(po, "ResCountryCode") or po).line, f"Invalid PlatformOperator ResCountryCode '{pcc}'.", "Use ISO alpha-2 country code."))
                for t in _children(po, "TIN"):
                    _validate_tin_node(t, pcc, "DAC7", diags, summary)

            for seller in _children(body, "ReportableSeller"):
                summary["reportableRecords"] = int(summary["reportableRecords"]) + 1
                ident = _child(seller, "Identity") or seller
                party = _child(ident, "IndividualSeller") or _child(ident, "EntitySeller") or ident
                std = _child(party, "Standard") or party
                res_cc = _text(std, "ResCountryCode").upper() or _text(party, "ResCountryCode").upper()
                tins = _children(std, "TIN") + _children(party, "TIN")
                if not tins:
                    diags.append(Diagnostic("DAC7-SELLER-001", "warning", "seller", seller.xpath, seller.line, "ReportableSeller omits <TIN>.", "Add seller <TIN>."))
                for t in tins:
                    _validate_tin_node(t, res_cc, "DAC7", diags, summary)
                rel = _child(seller, "RelevantActivities")
                if rel is None:
                    diags.append(Diagnostic("DAC7-SELLER-002", "error", "seller", seller.xpath, seller.line, "ReportableSeller missing <RelevantActivities>.", "Add at least one DAC7 activity."))
                else:
                    known = {"ImmovableProperty", "PersonalServices", "SaleOfGoods", "TransportationRental"}
                    found = [c for c in rel.children if c.local_name in known]
                    if not found:
                        diags.append(Diagnostic("DAC7-SELLER-003", "error", "seller", rel.xpath, rel.line, "No recognized DAC7 activity block found.", "Add ImmovableProperty, PersonalServices, SaleOfGoods, or TransportationRental."))
                    for act in found:
                        codes.add(act.local_name)
                        summary["transactions"] = int(summary["transactions"]) + 1
                        for cons in _descendants(act, "Consideration"):
                            for q in ("ConsQ1", "ConsQ2", "ConsQ3", "ConsQ4"):
                                qn = _child(cons, q)
                                if qn is None:
                                    continue
                                amt = _text(qn)
                                cur = qn.attributes.get("currCode", "").strip().upper()
                                if not DECIMAL_RE.fullmatch(amt) or float(amt) < 0:
                                    diags.append(Diagnostic("DAC7-SELLER-004", "error", "transaction", qn.xpath, qn.line, f"Invalid amount '{amt}' in <{q}>.", "Use non-negative numeric amount."))
                                if not ISO_CURRENCY_RE.fullmatch(cur):
                                    diags.append(Diagnostic("DAC7-SELLER-004", "error", "transaction", qn.xpath, qn.line, f"Invalid currCode '{cur}' on <{q}>.", "Set 3-letter ISO 4217 currCode."))
                                else:
                                    currencies.add(cur)

    summary["currencies"] = sorted(currencies)
    summary["transactionCodes"] = sorted(codes)
    err_cnt = sum(1 for d in diags if d.severity == "error")
    warn_cnt = sum(1 for d in diags if d.severity == "warning")
    summary["errors"] = err_cnt
    summary["warnings"] = warn_cnt

    score = 100
    for d in diags:
        if d.severity == "error":
            score -= 15 if d.category in {"xml", "schema", "docspec"} else 8
        elif d.severity == "warning":
            score -= 3
    score = max(0, min(100, score))
    status = "BLOCKED" if err_cnt > 0 else ("NEEDS_REVIEW" if warn_cnt > 0 else "READY")

    return ValidationResult(detected, score, status, diags, summary, file_path)
