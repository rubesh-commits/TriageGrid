"""NavIC / GPS / Multi-GNSS NMEA 0183 (GGA & RMC) parser and PositionFix model."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TALKER_TO_CONSTELLATION: dict[str, Literal["NAVIC", "GPS", "MULTI"]] = {
    "GI": "NAVIC",  # NMEA 0183 v4.11+ standard talker ID for IRNSS / NavIC
    "GP": "GPS",
    "GN": "MULTI",
}


class PositionFix(BaseModel):
    """Validated GNSS position fix."""

    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    alt_msl: float = Field(0.0, ge=-500.0, le=50000.0)
    hdop: float = Field(1.0, ge=0.0, le=99.9)
    num_sats: int = Field(0, ge=0, le=100)
    timestamp: str
    constellation: Literal["NAVIC", "GPS", "MULTI"]
    source: Literal["simulated", "nmea"]


def verify_nmea_checksum(sentence: str) -> bool:
    """Verify the XOR checksum (*HH) of an NMEA 0183 sentence."""
    s = sentence.strip()
    if not s.startswith("$") or "*" not in s:
        return False
    body, _, cs_hex = s[1:].partition("*")
    if len(cs_hex) != 2:
        return False
    try:
        expected = int(cs_hex, 16)
    except ValueError:
        return False
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    return calc == expected


def _nmea_deg(raw: str, hemi: str, is_lon: bool) -> float:
    if not raw or "." not in raw:
        raise ValueError("Missing coordinate field")
    deg_len = 3 if is_lon else 2
    deg = float(raw[:deg_len])
    minutes = float(raw[deg_len:])
    val = deg + minutes / 60.0
    if hemi in ("S", "W"):
        val = -val
    elif hemi not in ("N", "E"):
        raise ValueError(f"Invalid hemisphere: {hemi}")
    return round(val, 7)


def parse_nmea_sentence(sentence: str) -> PositionFix:
    """Parse and validate an NMEA GGA or RMC sentence."""
    s = sentence.strip()
    if not verify_nmea_checksum(s):
        raise ValueError("Invalid NMEA checksum")

    body = s[1:].partition("*")[0]
    parts = body.split(",")
    header = parts[0]
    if len(header) != 5:
        raise ValueError("Invalid NMEA header")

    talker = header[:2]
    msg_type = header[2:]
    if talker not in TALKER_TO_CONSTELLATION:
        raise ValueError(
            f"Unsupported talker ID '{talker}'; expected GI (NavIC), GP (GPS), or GN (Multi)"
        )
    constellation = TALKER_TO_CONSTELLATION[talker]

    if msg_type == "GGA":
        if len(parts) < 10:
            raise ValueError("Incomplete GGA sentence")
        ts = parts[1] or "000000"
        lat = _nmea_deg(parts[2], parts[3], is_lon=False)
        lon = _nmea_deg(parts[4], parts[5], is_lon=True)
        fix_q = int(parts[6] or "0")
        if fix_q == 0:
            raise ValueError("GGA fix quality is 0 (invalid fix)")
        num_sats = int(parts[7] or "0")
        hdop = float(parts[8] or "1.0")
        alt_msl = float(parts[9] or "0.0")
        return PositionFix(
            lat=lat,
            lon=lon,
            alt_msl=alt_msl,
            hdop=hdop,
            num_sats=num_sats,
            timestamp=ts,
            constellation=constellation,
            source="nmea",
        )

    if msg_type == "RMC":
        if len(parts) < 7:
            raise ValueError("Incomplete RMC sentence")
        ts = parts[1] or "000000"
        if parts[2] != "A":
            raise ValueError("RMC status is not Active ('A')")
        lat = _nmea_deg(parts[3], parts[4], is_lon=False)
        lon = _nmea_deg(parts[5], parts[6], is_lon=True)
        return PositionFix(
            lat=lat,
            lon=lon,
            alt_msl=0.0,
            hdop=1.0,
            num_sats=0,
            timestamp=ts,
            constellation=constellation,
            source="nmea",
        )

    raise ValueError(
        f"Unsupported NMEA sentence type '{msg_type}'; expected GGA or RMC"
    )
