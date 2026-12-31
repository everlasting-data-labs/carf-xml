"""CARF XML Studio open-core CLI: OECD CARF v2.0, EU DAC8, and EU DAC7 AEOI XML validator."""

__version__ = "0.1.0"

from .converter import (
    SAMPLE_CARF_BROKEN_XML,
    SAMPLE_CARF_VALID_XML,
    SAMPLE_CSV,
    SAMPLE_DAC7_VALID_XML,
    csv_to_carf_xml,
)
from .sarif import to_markdown_summary, to_sarif
from .tin import EU27_CODES, JURISDICTIONS, validate_tin
from .validator import validate_aeoi_xml

__all__ = [
    "__version__",
    "EU27_CODES",
    "JURISDICTIONS",
    "SAMPLE_CARF_BROKEN_XML",
    "SAMPLE_CARF_VALID_XML",
    "SAMPLE_CSV",
    "SAMPLE_DAC7_VALID_XML",
    "csv_to_carf_xml",
    "to_markdown_summary",
    "to_sarif",
    "validate_aeoi_xml",
    "validate_tin",
]
