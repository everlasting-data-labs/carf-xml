"""Pure-stdlib CSV -> OECD CARF v2.0 XML builder and sample fixtures."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import re
from xml.sax.saxutils import escape as _xml_escape


def _esc(val: str) -> str:
    return _xml_escape(val, {'"': "&quot;", "'": "&apos;"})


def csv_to_carf_xml(
    csv_text: str,
    *,
    tx_country: str = "DE",
    rx_country: str = "DE",
    reporting_period: str = "2026-12-31",
    message_type_indic: str = "CARF701",
    doc_type_indic: str = "OECD1",
    rcasp_name: str = "Nordic Digital Asset Custody GmbH",
    rcasp_in: str = "DE-RCASP-2026-0041",
    rcasp_country: str = "DE",
    rcasp_city: str = "Frankfurt am Main",
    rcasp_street: str = "Taunusanlage 12",
    rcasp_nexus: str = "CARF801",
) -> str:
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    grouped: dict[tuple[str, str, str, str], dict[str, object]] = {}

    for raw_row in reader:
        r = {(k or "").strip().lower().replace(" ", "_"): (v or "").strip() for k, v in raw_row.items()}
        if not any(r.values()):
            continue
        utype = "entity" if (r.get("user_type", "").lower() == "entity" or (not r.get("first_name") and r.get("entity_name"))) else "individual"
        res_cc = (r.get("res_country") or rx_country).upper()
        tin = r.get("tin", "")
        tin_cc = (r.get("tin_country") or res_cc).upper()
        name_key = r.get("entity_name", "") if utype == "entity" else f"{r.get('first_name', '')}|{r.get('last_name', '')}"
        key = (utype, res_cc, tin, name_key)

        if key not in grouped:
            grouped[key] = {
                "user_type": utype,
                "first_name": r.get("first_name") or "Unknown",
                "last_name": r.get("last_name") or "Taxpayer",
                "entity_name": r.get("entity_name") or "Unnamed Entity",
                "res_country": res_cc,
                "tin": tin,
                "tin_country": tin_cc,
                "birth_date": r.get("birth_date", ""),
                "street": r.get("street", ""),
                "city": r.get("city") or "Berlin",
                "postal_code": r.get("postal_code", ""),
                "country": (r.get("country") or res_cc).upper(),
                "txns": [],
            }

        txns = grouped[key]["txns"]
        assert isinstance(txns, list)
        txns.append({
            "tx_type": (r.get("tx_type") or "CARF402").upper(),
            "asset_type": r.get("asset_type") or "BTC",
            "asset_name": r.get("asset_name") or r.get("asset_type") or "Bitcoin",
            "tx_count": r.get("tx_count") or "1",
            "units": r.get("units") or "0.00000000",
            "fiat_value": r.get("fiat_value") or "0.00",
            "currency": (r.get("currency") or "EUR").upper(),
        })

    year = reporting_period[:4]
    tx_cc = tx_country.upper()
    rx_cc = rx_country.upper()
    safe_in = re.sub(r"[^A-Za-z0-9_-]", "", rcasp_in)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    lines: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<CARF_OECD xmlns="urn:oecd:ties:carf:v2" version="2.0">',
        "  <MessageSpec>",
        f"    <SendingEntityIN>{_esc(rcasp_in)}</SendingEntityIN>",
        f"    <TransmittingCountry>{_esc(tx_cc)}</TransmittingCountry>",
        f"    <ReceivingCountry>{_esc(rx_cc)}</ReceivingCountry>",
        "    <MessageType>CARF</MessageType>",
        f"    <MessageRefId>{_esc(f'{tx_cc}{year}-{safe_in}-MSG001')}</MessageRefId>",
        f"    <MessageTypeIndic>{_esc(message_type_indic)}</MessageTypeIndic>",
        f"    <ReportingPeriod>{_esc(reporting_period)}</ReportingPeriod>",
        f"    <Timestamp>{_esc(now_iso)}</Timestamp>",
        "  </MessageSpec>",
        "  <CARFBody>",
        "    <ReportingRCASP>",
        f"      <ResCountryCode>{_esc(rcasp_country.upper())}</ResCountryCode>",
        f'      <IN issuedBy="{_esc(rcasp_country.upper())}">{_esc(rcasp_in)}</IN>',
        f"      <Name>{_esc(rcasp_name)}</Name>",
        "      <Address>",
        f"        <CountryCode>{_esc(rcasp_country.upper())}</CountryCode>",
        "        <AddressFix>",
        f"          <Street>{_esc(rcasp_street)}</Street>",
        f"          <City>{_esc(rcasp_city)}</City>",
        "        </AddressFix>",
        "      </Address>",
        f"      <Nexus>{_esc(rcasp_nexus)}</Nexus>",
        "      <DocSpec>",
        f"        <DocTypeIndic>{_esc(doc_type_indic)}</DocTypeIndic>",
        f"        <DocRefId>{_esc(f'{tx_cc}{year}-{safe_in}-RCASP-0001')}</DocRefId>",
        "      </DocSpec>",
        "    </ReportingRCASP>",
        "    <ReportingGroup>",
    ]

    for idx, u in enumerate(grouped.values(), start=1):
        seq = f"{idx:04d}"
        lines.extend([
            "      <CryptoUser>",
            "        <DocSpec>",
            f"          <DocTypeIndic>{_esc(doc_type_indic)}</DocTypeIndic>",
            f"          <DocRefId>{_esc(f'{tx_cc}{year}-{safe_in}-USR-{seq}')}</DocRefId>",
            "        </DocSpec>",
            "        <User>",
        ])
        if u["user_type"] == "individual":
            lines.append("          <Individual>")
            lines.append(f"            <ResCountryCode>{_esc(str(u['res_country']))}</ResCountryCode>")
            if u["tin"]:
                lines.append(f'            <TIN issuedBy="{_esc(str(u["tin_country"]))}">{_esc(str(u["tin"]))}</TIN>')
            else:
                lines.append('            <TIN unknown="true"/>')
            lines.extend([
                "            <Name>",
                f"              <FirstName>{_esc(str(u['first_name']))}</FirstName>",
                f"              <LastName>{_esc(str(u['last_name']))}</LastName>",
                "            </Name>",
                "            <Address>",
                f"              <CountryCode>{_esc(str(u['country']))}</CountryCode>",
                "              <AddressFix>",
            ])
            if u["street"]:
                lines.append(f"                <Street>{_esc(str(u['street']))}</Street>")
            if u["postal_code"]:
                lines.append(f"                <PostCode>{_esc(str(u['postal_code']))}</PostCode>")
            lines.extend([
                f"                <City>{_esc(str(u['city']))}</City>",
                "              </AddressFix>",
                "            </Address>",
            ])
            if u["birth_date"]:
                lines.extend([
                    "            <BirthInfo>",
                    f"              <BirthDate>{_esc(str(u['birth_date']))}</BirthDate>",
                    "            </BirthInfo>",
                ])
            lines.append("          </Individual>")
        else:
            lines.append("          <Entity>")
            lines.append(f"            <ResCountryCode>{_esc(str(u['res_country']))}</ResCountryCode>")
            if u["tin"]:
                lines.append(f'            <TIN issuedBy="{_esc(str(u["tin_country"]))}">{_esc(str(u["tin"]))}</TIN>')
            else:
                lines.append('            <TIN unknown="true"/>')
            lines.extend([
                f"            <Name>{_esc(str(u['entity_name']))}</Name>",
                "            <Address>",
                f"              <CountryCode>{_esc(str(u['country']))}</CountryCode>",
                "              <AddressFix>",
            ])
            if u["street"]:
                lines.append(f"                <Street>{_esc(str(u['street']))}</Street>")
            if u["postal_code"]:
                lines.append(f"                <PostCode>{_esc(str(u['postal_code']))}</PostCode>")
            lines.extend([
                f"                <City>{_esc(str(u['city']))}</City>",
                "              </AddressFix>",
                "            </Address>",
                "          </Entity>",
            ])
        lines.append("        </User>")

        txns = u["txns"]
        assert isinstance(txns, list)
        for t in txns:
            lines.extend([
                "        <RelevantTransactions>",
                f"          <TransactionType>{_esc(t['tx_type'])}</TransactionType>",
                f"          <AssetType>{_esc(t['asset_type'])}</AssetType>",
                f"          <AssetName>{_esc(t['asset_name'])}</AssetName>",
                f"          <NumberOfTransactions>{_esc(t['tx_count'])}</NumberOfTransactions>",
                f"          <NumberOfUnits>{_esc(t['units'])}</NumberOfUnits>",
                f'          <AggregateValue currCode="{_esc(t["currency"])}">{_esc(t["fiat_value"])}</AggregateValue>',
                "        </RelevantTransactions>",
            ])
        lines.append("      </CryptoUser>")

    lines.extend([
        "    </ReportingGroup>",
        "  </CARFBody>",
        "</CARF_OECD>",
        "",
    ])
    return "\n".join(lines)


SAMPLE_CARF_VALID_XML = """<?xml version="1.0" encoding="UTF-8"?>
<CARF_OECD xmlns="urn:oecd:ties:carf:v2" version="2.0">
  <MessageSpec>
    <SendingEntityIN>DE-RCASP-2026-0041</SendingEntityIN>
    <TransmittingCountry>DE</TransmittingCountry>
    <ReceivingCountry>DE</ReceivingCountry>
    <MessageType>CARF</MessageType>
    <MessageRefId>DE2026-DERCASP20260041-MSG001</MessageRefId>
    <MessageTypeIndic>CARF701</MessageTypeIndic>
    <ReportingPeriod>2026-12-31</ReportingPeriod>
    <Timestamp>2027-01-15T09:30:00Z</Timestamp>
  </MessageSpec>
  <CARFBody>
    <ReportingRCASP>
      <ResCountryCode>DE</ResCountryCode>
      <IN issuedBy="DE">DE-RCASP-2026-0041</IN>
      <Name>Nordic Digital Asset Custody GmbH</Name>
      <Nexus>CARF801</Nexus>
      <DocSpec>
        <DocTypeIndic>OECD1</DocTypeIndic>
        <DocRefId>DE2026-DERCASP20260041-RCASP-0001</DocRefId>
      </DocSpec>
    </ReportingRCASP>
    <ReportingGroup>
      <CryptoUser>
        <DocSpec>
          <DocTypeIndic>OECD1</DocTypeIndic>
          <DocRefId>DE2026-DERCASP20260041-USR-0001</DocRefId>
        </DocSpec>
        <User>
          <Individual>
            <ResCountryCode>DE</ResCountryCode>
            <TIN issuedBy="DE">86095742719</TIN>
            <Name><FirstName>Lukas</FirstName><LastName>Weber</LastName></Name>
            <BirthInfo><BirthDate>1987-04-19</BirthDate></BirthInfo>
          </Individual>
        </User>
        <RelevantTransactions>
          <TransactionType>CARF402</TransactionType>
          <AssetType>BTC</AssetType>
          <NumberOfTransactions>4</NumberOfTransactions>
          <NumberOfUnits>0.42500000</NumberOfUnits>
          <AggregateValue currCode="EUR">38450.00</AggregateValue>
        </RelevantTransactions>
      </CryptoUser>
    </ReportingGroup>
  </CARFBody>
</CARF_OECD>
"""

SAMPLE_CARF_BROKEN_XML = """<?xml version="1.0" encoding="UTF-8"?>
<CARF_OECD xmlns="urn:oecd:ties:carf:v2" version="2.0">
  <MessageSpec>
    <SendingEntityIN>DE-RCASP-2026-0041</SendingEntityIN>
    <TransmittingCountry>DE</TransmittingCountry>
    <ReceivingCountry>NL</ReceivingCountry>
    <MessageType>CARF</MessageType>
    <MessageRefId>DE2026-BROKEN-001</MessageRefId>
    <MessageTypeIndic>CARF701</MessageTypeIndic>
    <ReportingPeriod>2026-12-31</ReportingPeriod>
    <Timestamp>2027-01-15T10:00:00Z</Timestamp>
  </MessageSpec>
  <CARFBody>
    <ReportingRCASP>
      <ResCountryCode>DE</ResCountryCode>
      <IN issuedBy="DE">DE-RCASP-2026-0041</IN>
      <Name>Example Exchange AG</Name>
      <Nexus>CARF801</Nexus>
      <DocSpec>
        <DocTypeIndic>OECD1</DocTypeIndic>
        <DocRefId>DE2026-DUP-REF-001</DocRefId>
      </DocSpec>
    </ReportingRCASP>
    <ReportingGroup>
      <CryptoUser>
        <DocSpec>
          <DocTypeIndic>OECD2</DocTypeIndic>
          <DocRefId>DE2026-DUP-REF-001</DocRefId>
        </DocSpec>
        <User>
          <Individual>
            <ResCountryCode>DE</ResCountryCode>
            <TIN issuedBy="DE">86095742710</TIN>
            <BirthInfo><BirthDate>1985-06-12</BirthDate></BirthInfo>
          </Individual>
        </User>
        <RelevantTransactions>
          <TransactionType>CARF999</TransactionType>
          <AssetType>BTC</AssetType>
          <NumberOfTransactions>2</NumberOfTransactions>
          <NumberOfUnits>0.25</NumberOfUnits>
          <AggregateValue currCode="EURO">18200.00</AggregateValue>
        </RelevantTransactions>
      </CryptoUser>
    </ReportingGroup>
  </CARFBody>
</CARF_OECD>
"""

SAMPLE_DAC7_VALID_XML = """<?xml version="1.0" encoding="UTF-8"?>
<DPI_OECD xmlns="urn:oecd:ties:dpi:v1" version="1.0">
  <MessageSpec>
    <TransmittingCountry>IE</TransmittingCountry>
    <ReceivingCountry>DE</ReceivingCountry>
    <MessageType>DPI</MessageType>
    <MessageRefId>IE2026-DAC7-PO01-0001</MessageRefId>
    <MessageTypeIndic>DPI401</MessageTypeIndic>
    <ReportingPeriod>2026-12-31</ReportingPeriod>
    <Timestamp>2027-01-20T08:00:00Z</Timestamp>
  </MessageSpec>
  <DPIBody>
    <PlatformOperator>
      <ResCountryCode>IE</ResCountryCode>
      <TIN issuedBy="IE">1234567T</TIN>
      <Name>EuroMarket Digital Platforms Ltd</Name>
      <DocSpec><DocTypeIndic>OECD1</DocTypeIndic><DocRefId>IE2026-DAC7-PO-0001</DocRefId></DocSpec>
    </PlatformOperator>
    <ReportableSeller>
      <Identity>
        <IndividualSeller>
          <Standard><ResCountryCode>ES</ResCountryCode><TIN issuedBy="ES">12345678Z</TIN></Standard>
        </IndividualSeller>
      </Identity>
      <RelevantActivities>
        <SaleOfGoods>
          <Consideration>
            <ConsQ1 currCode="EUR">4200.00</ConsQ1>
            <ConsQ2 currCode="EUR">5150.00</ConsQ2>
          </Consideration>
        </SaleOfGoods>
      </RelevantActivities>
      <DocSpec><DocTypeIndic>OECD1</DocTypeIndic><DocRefId>IE2026-DAC7-SLR-0001</DocRefId></DocSpec>
    </ReportableSeller>
  </DPIBody>
</DPI_OECD>
"""

SAMPLE_CSV = """user_type,first_name,last_name,entity_name,res_country,tin,tin_country,birth_date,street,city,postal_code,country,tx_type,asset_type,asset_name,tx_count,units,fiat_value,currency
individual,Lukas,Weber,,DE,86095742719,DE,1987-04-19,Friedrichstrasse 88,Berlin,10117,DE,CARF402,BTC,Bitcoin,4,0.42500000,38450.00,EUR
individual,Sanne,de Vries,,NL,111222333,NL,1991-09-03,Herengracht 210,Amsterdam,1016 BS,NL,CARF601,USDC,USD Coin,3,12500.00,11420.00,EUR
entity,,,Alpen Treasury Holdings AG,CH,7561234567897,CH,,Bahnhofstrasse 31,Zurich,8001,CH,CARF404,BTC,Bitcoin,9,1.80000000,162900.00,CHF
"""
