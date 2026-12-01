"""Tests for app/core/gnss.py and POST /api/gnss/parse."""

from fastapi.testclient import TestClient

from app.core.gnss import parse_nmea_sentence
from app.main import create_app


def _with_checksum(body: str) -> str:
    cs = 0
    for ch in body:
        cs ^= ord(ch)
    return f"${body}*{cs:02X}"


def test_parse_valid_navic_gga_and_rmc():
    gga = _with_checksum(
        "GIGGA,064210.00,1258.8000,N,08013.2000,E,1,08,1.1,18.5,M,0.0,M,,"
    )
    fix = parse_nmea_sentence(gga)
    assert fix.constellation == "NAVIC"
    assert fix.source == "nmea"
    assert abs(fix.lat - 12.98) < 1e-4
    assert abs(fix.lon - 80.22) < 1e-4
    assert fix.num_sats == 8

    rmc = _with_checksum(
        "GIRMC,064210.00,A,1258.8000,N,08013.2000,E,0.0,0.0,011226,,,A"
    )
    fix2 = parse_nmea_sentence(rmc)
    assert fix2.constellation == "NAVIC"
    assert fix2.source == "nmea"


def test_invalid_checksum_and_bad_talker():
    with TestClient(create_app()) as client:
        r_bad_cs = client.post(
            "/api/gnss/parse",
            json={
                "sentence": "$GIGGA,064210.00,1258.8000,N,08013.2000,E,1,08,1.1,18.5,M,0.0,M,,*00"
            },
        )
        assert r_bad_cs.status_code == 422

        bad_talker = _with_checksum(
            "XXGGA,064210.00,1258.8000,N,08013.2000,E,1,08,1.1,18.5,M,0.0,M,,"
        )
        r_bad_t = client.post("/api/gnss/parse", json={"sentence": bad_talker})
        assert r_bad_t.status_code == 422

        r_oversize = client.post("/api/gnss/parse", json={"sentence": "A" * 300})
        assert r_oversize.status_code == 422
