"""35-jurisdiction EU-27 + OECD Tax Identification Number (TIN) validator (pure stdlib)."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable


@dataclass(frozen=True)
class TinValidationResult:
    country: str
    country_name: str
    tin_label: str
    raw: str
    normalized: str
    valid: bool
    checksum_verified: bool
    supported: bool
    reason: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "country": self.country,
            "countryName": self.country_name,
            "tinLabel": self.tin_label,
            "raw": self.raw,
            "normalized": self.normalized,
            "valid": self.valid,
            "checksumVerified": self.checksum_verified,
            "supported": self.supported,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class JurisdictionSpec:
    code: str
    name: str
    eu: bool
    tin_label: str
    example_format: str
    validate: Callable[[str], tuple[bool, bool, str | None]]


def _wsum(digits: str, weights: tuple[int, ...]) -> int:
    return sum(int(digits[i]) * w for i, w in enumerate(weights))


def _luhn(digits: str) -> bool:
    total = 0
    dbl = False
    for ch in reversed(digits):
        n = int(ch)
        if dbl:
            n *= 2
            if n > 9:
                n -= 9
        total += n
        dbl = not dbl
    return total % 10 == 0


def _iso7064_mod11_10(digits11: str) -> bool:
    prod = 10
    for i in range(10):
        s = (int(digits11[i]) + prod) % 10
        if s == 0:
            s = 10
        prod = (2 * s) % 11
    return int(digits11[10]) == (11 - prod) % 10


def _val_de(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"[1-9]\d{10}", c):
        return False, False, "German Steuer-IdNr requires 11 digits and cannot start with 0."
    freq = [0] * 10
    for i in range(10):
        freq[int(c[i])] += 1
        if i >= 2 and c[i] == c[i - 1] == c[i - 2]:
            return False, True, "German Steuer-IdNr forbids three consecutive identical digits in positions 1-10."
    twos = sum(1 for f in freq if f == 2)
    threes = sum(1 for f in freq if f == 3)
    over = sum(1 for f in freq if f > 3)
    if not (over == 0 and ((twos == 1 and threes == 0) or (threes == 1 and twos == 0))):
        return False, True, "German Steuer-IdNr first 10 digits must repeat one digit twice or thrice."
    if not _iso7064_mod11_10(c):
        return False, True, "German Steuer-IdNr failed ISO 7064 Mod 11,10 check digit."
    return True, True, None


def _val_nl(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{9}", c) or c == "000000000":
        return False, False, "Dutch BSN/RSIN requires 9 non-zero digits."
    if _wsum(c, (9, 8, 7, 6, 5, 4, 3, 2, -1)) % 11 != 0:
        return False, True, "Dutch BSN failed 11-proef checksum."
    return True, True, None


def _val_es(c: str) -> tuple[bool, bool, str | None]:
    letters = "TRWAGMYFPDXBNJZSQVHLCKE"
    if re.fullmatch(r"\d{8}[A-Z]", c):
        expected = letters[int(c[:8]) % 23]
        return (True, True, None) if c[8] == expected else (False, True, f"Spanish DNI check letter mismatch (expected {expected}).")
    if re.fullmatch(r"[XYZ]\d{7}[A-Z]", c):
        prefix = {"X": "0", "Y": "1", "Z": "2"}[c[0]]
        expected = letters[int(prefix + c[1:8]) % 23]
        return (True, True, None) if c[8] == expected else (False, True, f"Spanish NIE check letter mismatch (expected {expected}).")
    if re.fullmatch(r"[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]", c):
        even_sum = sum(int(c[i]) for i in (2, 4, 6))
        odd_sum = sum((int(c[i]) * 2) // 10 + (int(c[i]) * 2) % 10 for i in (1, 3, 5, 7))
        ctrl = (10 - ((even_sum + odd_sum) % 10)) % 10
        ok = c[8] == str(ctrl) or c[8] == "JABCDEFGHI"[ctrl]
        return (True, True, None) if ok else (False, True, "Spanish CIF control character mismatch.")
    return False, False, "Spanish NIF/NIE/CIF format invalid."


_IT_ODD = {
    "0": 1, "1": 0, "2": 5, "3": 7, "4": 9, "5": 13, "6": 15, "7": 17, "8": 19, "9": 21,
    "A": 1, "B": 0, "C": 5, "D": 7, "E": 9, "F": 13, "G": 15, "H": 17, "I": 19, "J": 21,
    "K": 2, "L": 4, "M": 18, "N": 20, "O": 11, "P": 3, "Q": 6, "R": 8, "S": 12, "T": 14,
    "U": 16, "V": 10, "W": 22, "X": 25, "Y": 24, "Z": 23,
}


def _val_it(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"[A-Z]{6}[0-9LMNPQRSTUV]{2}[ABCDEHLMPRST][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]", c):
        total = 0
        for i in range(15):
            ch = c[i]
            if i % 2 == 0:
                total += _IT_ODD[ch]
            else:
                total += int(ch) if ch.isdigit() else ord(ch) - 65
        expected = chr(65 + (total % 26))
        return (True, True, None) if c[15] == expected else (False, True, f"Italian Codice Fiscale check character mismatch (expected {expected}).")
    if re.fullmatch(r"\d{11}", c) and c != "0" * 11:
        total = 0
        for i in range(10):
            n = int(c[i])
            if i % 2 == 0:
                total += n
            else:
                d = n * 2
                total += d - 9 if d > 9 else d
        expected = (10 - (total % 10)) % 10
        return (True, True, None) if int(c[10]) == expected else (False, True, "Italian 11-digit entity TIN check digit failed.")
    return False, False, "Italian TIN requires 16-char Codice Fiscale or 11-digit entity TIN."


def _val_pl(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"\d{11}", c):
        expected = (10 - (_wsum(c, (1, 3, 7, 9, 1, 3, 7, 9, 1, 3)) % 10)) % 10
        return (True, True, None) if int(c[10]) == expected else (False, True, "Polish PESEL check digit failed.")
    if re.fullmatch(r"\d{10}", c):
        rem = _wsum(c, (6, 5, 7, 2, 3, 4, 5, 6, 7)) % 11
        return (True, True, None) if rem < 10 and int(c[9]) == rem else (False, True, "Polish NIP check digit failed.")
    return False, False, "Polish TIN requires 11-digit PESEL or 10-digit NIP."


def _val_be(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{11}", c):
        return False, False, "Belgian NRN requires 11 digits."
    base = int(c[:9])
    chk = int(c[9:])
    if 97 - (base % 97) == chk or 97 - ((2_000_000_000 + base) % 97) == chk:
        return True, True, None
    return False, True, "Belgian NRN failed mod-97 checksum."


def _val_pt(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"[12356789]\d{8}", c):
        return False, False, "Portuguese NIF requires 9 digits with valid prefix."
    rem = _wsum(c, (9, 8, 7, 6, 5, 4, 3, 2)) % 11
    expected = 0 if rem < 2 else 11 - rem
    return (True, True, None) if int(c[8]) == expected else (False, True, "Portuguese NIF failed mod-11 checksum.")


def _val_at(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{9}", c):
        return False, False, "Austrian TIN requires 9 digits."
    total = 0
    for i in range(8):
        n = int(c[i])
        if i % 2 == 1:
            d = n * 2
            total += d // 10 + d % 10
        else:
            total += n
    expected = (10 - (total % 10)) % 10
    return (True, True, None) if int(c[8]) == expected else (False, True, "Austrian TIN check digit failed.")


def _val_se(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{10}|\d{12}", c):
        return False, False, "Swedish Personnummer/OrgNr requires 10 or 12 digits."
    ten = c[2:] if len(c) == 12 else c
    return (True, True, None) if _luhn(ten) else (False, True, "Swedish TIN failed Luhn checksum.")


def _val_fi(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"\d{6}[+\-A-FU-Y]\d{3}[0-9A-Y]", c):
        table = "0123456789ABCDEFHJKLMNPRSTUVWXY"
        expected = table[int(c[:6] + c[7:10]) % 31]
        return (True, True, None) if c[10] == expected else (False, True, f"Finnish HETU check char mismatch (expected {expected}).")
    if re.fullmatch(r"\d{8}", c):
        rem = _wsum(c, (7, 9, 10, 5, 8, 4, 2)) % 11
        if rem == 1:
            return False, True, "Finnish Business ID check remainder invalid."
        expected = 0 if rem == 0 else 11 - rem
        return (True, True, None) if int(c[7]) == expected else (False, True, "Finnish Business ID check digit failed.")
    return False, False, "Finnish TIN requires HETU or 8-digit Business ID."


def _val_ie(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{7}[A-W][A-IW]?", c):
        return False, False, "Irish PPSN requires 7 digits + 1-2 letters."
    total = _wsum(c, (8, 7, 6, 5, 4, 3, 2))
    if len(c) == 9 and c[8] != "W":
        total += (ord(c[8]) - 64) * 9
    expected = "WABCDEFGHIJKLMNOPQRSTUV"[total % 23]
    return (True, True, None) if c[7] == expected else (False, True, f"Irish PPSN check letter mismatch (expected {expected}).")


def _val_baltic(c: str, label: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"[1-6]\d{10}", c):
        return False, False, f"{label} requires 11 digits starting with 1-6."
    rem = _wsum(c, (1, 2, 3, 4, 5, 6, 7, 8, 9, 1)) % 11
    if rem == 10:
        rem = _wsum(c, (3, 4, 5, 6, 7, 8, 9, 1, 2, 3)) % 11
        if rem == 10:
            rem = 0
    return (True, True, None) if int(c[10]) == rem else (False, True, f"{label} failed mod-11 checksum.")


def _val_ch(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"756\d{10}", c):
        total = sum(int(c[i]) * (1 if i % 2 == 0 else 3) for i in range(12))
        expected = (10 - (total % 10)) % 10
        return (True, True, None) if int(c[12]) == expected else (False, True, "Swiss AHV13 failed EAN-13 check digit.")
    if re.fullmatch(r"CHE\d{9}", c):
        body = c[3:]
        rem = _wsum(body, (5, 4, 3, 2, 7, 6, 5, 4)) % 11
        expected = 0 if rem == 0 else 11 - rem
        return (True, True, None) if expected < 10 and int(body[8]) == expected else (False, True, "Swiss CHE UID failed mod-11 checksum.")
    return False, False, "Swiss TIN requires 13-digit AHV (756...) or CHE + 9 digits."


def _val_no(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"\d{11}", c):
        r1 = 11 - (_wsum(c, (3, 7, 6, 1, 8, 9, 4, 5, 2)) % 11)
        k1 = 0 if r1 == 11 else r1
        if k1 == 10 or int(c[9]) != k1:
            return False, True, "Norwegian Fodselsnummer first check digit failed."
        r2 = 11 - (_wsum(c, (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)) % 11)
        k2 = 0 if r2 == 11 else r2
        return (True, True, None) if k2 < 10 and int(c[10]) == k2 else (False, True, "Norwegian Fodselsnummer second check digit failed.")
    if re.fullmatch(r"\d{9}", c):
        r = 11 - (_wsum(c, (3, 2, 7, 6, 5, 4, 3, 2)) % 11)
        k = 0 if r == 11 else r
        return (True, True, None) if k < 10 and int(c[8]) == k else (False, True, "Norwegian OrgNr check digit failed.")
    return False, False, "Norwegian TIN requires 11-digit Fodselsnummer or 9-digit OrgNr."


def _val_gb(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"\d{10}", c) and c != "0" * 10:
        return True, False, None
    if re.fullmatch(r"[A-CEGHJ-PR-TW-Z]{2}\d{6}[A-D]", c):
        if c[:2] in {"BG", "GB", "NK", "KN", "TN", "NT", "ZZ"}:
            return False, False, f"UK NINO prefix '{c[:2]}' is disallowed by HMRC."
        return True, False, None
    return False, False, "UK TIN requires 10-digit UTR or 9-character NINO."


def _val_us(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{9}", c):
        return False, False, "US TIN requires 9 digits."
    if c[:3] in {"000", "666"} or c == "123456789" or len(set(c)) == 1:
        return False, False, "US TIN uses a reserved or placeholder pattern."
    return True, False, None


def _val_ca(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{9}", c) or c[0] in {"0", "8"}:
        return False, False, "Canadian SIN requires 9 digits (cannot start with 0 or 8)."
    return (True, True, None) if _luhn(c) else (False, True, "Canadian SIN failed Luhn checksum.")


def _val_au(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"\d{9}", c):
        return (True, True, None) if _wsum(c, (1, 4, 3, 7, 5, 8, 6, 9, 10)) % 11 == 0 else (False, True, "Australian TFN failed mod-11 checksum.")
    if re.fullmatch(r"\d{11}", c):
        first = int(c[0]) - 1
        if first < 0:
            return False, True, "Australian ABN cannot start with 0."
        weights = (10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19)
        total = first * weights[0] + sum(int(c[i]) * weights[i] for i in range(1, 11))
        return (True, True, None) if total % 89 == 0 else (False, True, "Australian ABN failed mod-89 checksum.")
    return False, False, "Australian TIN requires 9-digit TFN or 11-digit ABN."


def _val_jp(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"\d{12}", c):
        rem = _wsum(c, (6, 5, 4, 3, 2, 7, 6, 5, 4, 3, 2)) % 11
        expected = 0 if rem <= 1 else 11 - rem
        return (True, True, None) if int(c[11]) == expected else (False, True, "Japanese My Number check digit failed.")
    if re.fullmatch(r"\d{13}", c):
        total = sum(int(c[13 - i]) * (1 if i % 2 == 1 else 2) for i in range(1, 13))
        expected = 9 - (total % 9)
        return (True, True, None) if int(c[0]) == expected else (False, True, "Japanese Corporate Number check digit failed.")
    return False, False, "Japanese TIN requires 12-digit My Number or 13-digit Corporate Number."


def _val_sg(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"[STFGM]\d{7}[A-Z]", c):
        return False, False, "Singapore NRIC/FIN requires [STFGM] + 7 digits + check letter."
    offset = 4 if c[0] in {"T", "G"} else (3 if c[0] == "M" else 0)
    rem = (_wsum(c[1:8], (2, 7, 6, 5, 4, 3, 2)) + offset) % 11
    table = "JZIHGFEDCBA" if c[0] in {"S", "T"} else ("XWUTRQPNJLK" if c[0] == "M" else "XWUTRQPNMLK")
    expected = table[rem]
    return (True, True, None) if c[8] == expected else (False, True, f"Singapore NRIC/FIN check letter mismatch (expected {expected}).")


def _val_bg(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{10}", c):
        return False, False, "Bulgarian EGN requires 10 digits."
    rem = _wsum(c, (2, 4, 8, 5, 10, 9, 7, 3, 6)) % 11
    expected = 0 if rem == 10 else rem
    return (True, True, None) if int(c[9]) == expected else (False, True, "Bulgarian EGN check digit failed.")


def _val_dk(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])\d{6}", c):
        return True, False, None
    if re.fullmatch(r"\d{8}", c):
        return (True, True, None) if _wsum(c, (2, 7, 6, 5, 4, 3, 2, 1)) % 11 == 0 else (False, True, "Danish CVR failed mod-11 checksum.")
    return False, False, "Danish TIN requires 10-digit CPR or 8-digit CVR."


def _val_gr(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{9}", c) or c == "0" * 9:
        return False, False, "Greek AFM requires 9 digits."
    expected = (_wsum(c, (256, 128, 64, 32, 16, 8, 4, 2)) % 11) % 10
    return (True, True, None) if int(c[8]) == expected else (False, True, "Greek AFM check digit failed.")


def _val_hr(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"\d{11}", c):
        return False, False, "Croatian OIB requires 11 digits."
    return (True, True, None) if _iso7064_mod11_10(c) else (False, True, "Croatian OIB failed ISO 7064 Mod 11,10 checksum.")


def _val_hu(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"8\d{9}", c):
        rem = _wsum(c, (1, 2, 3, 4, 5, 6, 7, 8, 9)) % 11
        return (True, True, None) if rem < 10 and int(c[9]) == rem else (False, True, "Hungarian 10-digit tax ID failed mod-11 checksum.")
    if re.fullmatch(r"\d{8}", c):
        return True, False, None
    return False, False, "Hungarian TIN requires 10 digits starting with 8 or 8-digit entity ID."


def _val_ro(c: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"[1-9]\d{12}", c):
        rem = _wsum(c, (2, 7, 9, 1, 4, 6, 3, 5, 8, 2, 7, 9)) % 11
        expected = 1 if rem == 10 else rem
        return (True, True, None) if int(c[12]) == expected else (False, True, "Romanian CNP check digit failed.")
    if re.fullmatch(r"\d{2,10}", c):
        return True, False, None
    return False, False, "Romanian TIN requires 13-digit CNP or 2-10 digit CUI."


def _val_si(c: str) -> tuple[bool, bool, str | None]:
    if not re.fullmatch(r"[1-9]\d{7}", c):
        return False, False, "Slovenian Davcna stevilka requires 8 digits."
    rem = 11 - (_wsum(c, (8, 7, 6, 5, 4, 3, 2)) % 11)
    if rem == 11:
        return False, True, "Slovenian TIN check remainder invalid."
    expected = 0 if rem == 10 else rem
    return (True, True, None) if int(c[7]) == expected else (False, True, "Slovenian Davcna stevilka check digit failed.")


def _val_cz_sk(c: str, label: str) -> tuple[bool, bool, str | None]:
    if re.fullmatch(r"\d{10}", c):
        return (True, True, None) if int(c) % 11 == 0 else (False, True, f"{label} 10-digit ID must be divisible by 11.")
    if re.fullmatch(r"\d{8,9}", c):
        return True, False, None
    return False, False, f"{label} requires 8-10 digits."


JURISDICTIONS: dict[str, JurisdictionSpec] = {
    "AT": JurisdictionSpec("AT", "Austria", True, "Abgabenkontonummer", "9 digits", _val_at),
    "BE": JurisdictionSpec("BE", "Belgium", True, "National Register Number", "11 digits", _val_be),
    "BG": JurisdictionSpec("BG", "Bulgaria", True, "EGN / PNF", "10 digits", _val_bg),
    "CY": JurisdictionSpec("CY", "Cyprus", True, "TIC", "8 digits + letter", lambda c: (True, False, None) if re.fullmatch(r"\d{8}[A-Z]", c) else (False, False, "Cyprus TIC requires 8 digits + 1 letter.")),
    "CZ": JurisdictionSpec("CZ", "Czechia", True, "Rodne cislo / DIC", "9-10 digits", lambda c: _val_cz_sk(c, "Czech TIN")),
    "DE": JurisdictionSpec("DE", "Germany", True, "Steuer-IdNr", "11 digits", _val_de),
    "DK": JurisdictionSpec("DK", "Denmark", True, "CPR / CVR", "10-digit CPR or 8-digit CVR", _val_dk),
    "EE": JurisdictionSpec("EE", "Estonia", True, "Isikukood", "11 digits", lambda c: _val_baltic(c, "Estonian Isikukood")),
    "ES": JurisdictionSpec("ES", "Spain", True, "NIF / NIE / CIF", "8 digits + letter", _val_es),
    "FI": JurisdictionSpec("FI", "Finland", True, "HETU / Y-tunnus", "DDMMYYCZZZQ", _val_fi),
    "FR": JurisdictionSpec("FR", "France", True, "NIF (SPI) / SIREN", "13 digits starting 0-3", lambda c: (True, False, None) if re.fullmatch(r"[0-3]\d{12}|\d{9}", c) else (False, False, "French TIN requires 13 digits starting 0-3 or 9-digit SIREN.")),
    "GR": JurisdictionSpec("GR", "Greece", True, "AFM", "9 digits", _val_gr),
    "HR": JurisdictionSpec("HR", "Croatia", True, "OIB", "11 digits", _val_hr),
    "HU": JurisdictionSpec("HU", "Hungary", True, "Adoazonosito jel", "10 digits starting with 8", _val_hu),
    "IE": JurisdictionSpec("IE", "Ireland", True, "PPSN", "7 digits + 1-2 letters", _val_ie),
    "IT": JurisdictionSpec("IT", "Italy", True, "Codice Fiscale / P.IVA", "16 alphanumeric", _val_it),
    "LT": JurisdictionSpec("LT", "Lithuania", True, "Asmens kodas", "11 digits", lambda c: _val_baltic(c, "Lithuanian Asmens kodas")),
    "LU": JurisdictionSpec("LU", "Luxembourg", True, "Matricule", "13 digits", lambda c: (True, False, None) if re.fullmatch(r"(19|20)\d{11}|\d{11}", c) else (False, False, "Luxembourg TIN requires 13-digit Matricule or 11-digit entity ID.")),
    "LV": JurisdictionSpec("LV", "Latvia", True, "Personas kods", "11 digits", lambda c: (True, False, None) if re.fullmatch(r"\d{11}", c) else (False, False, "Latvian TIN requires 11 digits.")),
    "MT": JurisdictionSpec("MT", "Malta", True, "ID / Income Tax Reg", "4-7 digits + letter or 9 digits", lambda c: (True, False, None) if re.fullmatch(r"\d{4,7}[MGAPLHBZ]|\d{9}", c) else (False, False, "Maltese TIN format invalid.")),
    "NL": JurisdictionSpec("NL", "Netherlands", True, "BSN / RSIN", "9 digits", _val_nl),
    "PL": JurisdictionSpec("PL", "Poland", True, "PESEL / NIP", "11-digit PESEL or 10-digit NIP", _val_pl),
    "PT": JurisdictionSpec("PT", "Portugal", True, "NIF", "9 digits", _val_pt),
    "RO": JurisdictionSpec("RO", "Romania", True, "CNP / CUI", "13-digit CNP", _val_ro),
    "SE": JurisdictionSpec("SE", "Sweden", True, "Personnummer / OrgNr", "10 or 12 digits", _val_se),
    "SI": JurisdictionSpec("SI", "Slovenia", True, "Davcna stevilka", "8 digits", _val_si),
    "SK": JurisdictionSpec("SK", "Slovakia", True, "DIC / Rodne cislo", "10 digits", lambda c: _val_cz_sk(c, "Slovak TIN")),
    "GB": JurisdictionSpec("GB", "United Kingdom", False, "HMRC UTR / NINO", "10-digit UTR or NINO", _val_gb),
    "CH": JurisdictionSpec("CH", "Switzerland", False, "AHV13 / CHE UID", "756 + 10 digits or CHE + 9 digits", _val_ch),
    "NO": JurisdictionSpec("NO", "Norway", False, "Fodselsnummer / OrgNr", "11 digits or 9-digit OrgNr", _val_no),
    "US": JurisdictionSpec("US", "United States", False, "SSN / EIN / ITIN", "9 digits", _val_us),
    "CA": JurisdictionSpec("CA", "Canada", False, "SIN", "9 digits", _val_ca),
    "AU": JurisdictionSpec("AU", "Australia", False, "TFN / ABN", "9-digit TFN or 11-digit ABN", _val_au),
    "JP": JurisdictionSpec("JP", "Japan", False, "My Number / Corporate No.", "12 or 13 digits", _val_jp),
    "SG": JurisdictionSpec("SG", "Singapore", False, "NRIC / FIN", "S/T/F/G/M + 7 digits + letter", _val_sg),
}

EU27_CODES: frozenset[str] = frozenset(k for k, v in JURISDICTIONS.items() if v.eu)


def normalize_tin(country: str, raw: str) -> str:
    cc = country.strip().upper()
    s = raw.strip().upper()
    s = re.sub(r"[\s.]", "", s) if cc == "FI" else re.sub(r"[\s.\-/]", "", s)
    if cc != "CH" and s.startswith(cc) and len(s) > 8 and s[2:].isdigit():
        s = s[2:]
    return s


def validate_tin(country: str, raw: str) -> TinValidationResult:
    cc = country.strip().upper()
    trimmed = raw.strip()
    spec = JURISDICTIONS.get(cc)

    if not trimmed:
        return TinValidationResult(cc, spec.name if spec else cc, spec.tin_label if spec else "TIN", raw, "", False, False, spec is not None, "TIN value is empty.")
    if not re.fullmatch(r"[A-Z]{2}", cc):
        return TinValidationResult(cc, cc, "TIN", raw, trimmed.upper(), False, False, False, f"Invalid ISO 3166-1 alpha-2 country code '{cc}'.")

    normalized = normalize_tin(cc, trimmed)
    if not spec:
        ok = bool(re.fullmatch(r"[A-Z0-9][A-Z0-9\-/]{3,24}", normalized)) and not set(normalized) == {"0"}
        return TinValidationResult(
            cc, cc, "OECD Generic TIN", raw, normalized, ok, False, False,
            None if ok else "TIN must be 4-25 alphanumeric characters.",
        )

    valid, chk, reason = spec.validate(normalized)
    return TinValidationResult(cc, spec.name, spec.tin_label, raw, normalized, valid, chk, True, reason)
