"""Tests for REST Countries flattening, crosswalk and sample-mode isolation."""

import json

import pandas as pd
import pytest

import src.fetch_restcountries as frc

PAYLOAD = [
    {"name": {"common": "Egypt", "official": "Arab Republic of Egypt"}, "cca2": "EG", "cca3": "EGY",
     "cioc": "EGY", "region": "Africa", "subregion": "Northern Africa"},
    {"name": {"common": "Kosovo", "official": "Republic of Kosovo"}, "cca2": "XK", "cca3": "UNK",
     "region": "Europe", "subregion": "Southeast Europe"},
    {"name": {"common": "Aruba", "official": "Aruba"}, "cca2": "AW", "cca3": "ABW", "cioc": "ARU",
     "region": "Americas", "subregion": "Caribbean"},
]


def test_flatten_contract_columns_and_missing_cioc() -> None:
    frame = frc.flatten_countries(PAYLOAD)
    assert list(frame.columns) == frc.CONTRACT_COLUMNS
    assert frame["cca3"].is_unique
    assert frame.loc[frame["cca3"] == "UNK", "cioc"].isna().all()
    assert frame.loc[frame["cca3"] == "EGY", "name_official"].iloc[0] == "Arab Republic of Egypt"


def test_flatten_v5_country_objects() -> None:
    payload = {
        "data": {
            "objects": [
                {
                    "names": {"common": "Egypt", "official": "Arab Republic of Egypt"},
                    "codes": {"alpha_2": "EG", "alpha_3": "EGY", "cioc": "EGY"},
                    "region": "Africa",
                    "subregion": "Northern Africa",
                }
            ],
            "meta": {"total": 1, "count": 1, "limit": 100, "offset": 0, "more": False},
        }
    }

    frame = frc.flatten_countries(payload)

    assert frame.loc[0, "cca3"] == "EGY"
    assert frame.loc[0, "name_common"] == "Egypt"


def test_duplicate_cca3_rejected() -> None:
    with pytest.raises(ValueError, match="not unique"):
        frc.flatten_countries(PAYLOAD + [PAYLOAD[0]])


def test_flatten_drops_records_without_real_cca3() -> None:
    payload = PAYLOAD + [
        {"name": {"common": "Abkhazia"}, "codes": {"alpha_2": "", "alpha_3": "", "cioc": ""},
         "region": "", "subregion": ""}
    ]

    frame = frc.flatten_countries(payload)

    assert len(frame) == len(PAYLOAD)
    assert "Abkhazia" not in set(frame["name_common"])


def test_crosswalk_flags_missing_and_duplicate_cioc() -> None:
    frame = frc.flatten_countries(PAYLOAD)
    frame.loc[frame["cca3"] == "ABW", "cioc"] = "EGY"
    table = frc.build_crosswalk(frame)
    status = dict(zip(table["cca3"], table["status"]))
    assert status == {"EGY": "duplicate_cioc", "ABW": "duplicate_cioc", "UNK": "missing_cioc"}
    assert frc.unresolved_codes(pd.Series(["EGY", "XXX", None]), frame) == ["XXX"]


def test_crosswalk_report_lists_scraped_codes_absent_from_cioc(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(frc, "PROJECT_ROOT", tmp_path)
    parsed_dir = tmp_path / "data" / "interim" / "medals_parsed"
    parsed_dir.mkdir(parents=True)
    pd.DataFrame({
        "games_year": [2020, 2024, 2024],
        "noc_code": ["ZZZ", "ZZZ", "EGY"],
    }).to_csv(parsed_dir / "games_2024.csv", index=False)
    countries = frc.flatten_countries(PAYLOAD)
    report_path = frc.write_crosswalk_report(
        frc.build_crosswalk(countries), tmp_path / "crosswalk.md"
    )
    report = report_path.read_text(encoding="utf-8")
    assert "## Scraped NOC codes not found in cioc" in report
    assert "- ZZZ: 2020, 2024" in report
    assert "- EGY:" not in report


def test_crosswalk_report_skips_noc_check_without_parsed_directory(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setattr(frc, "PROJECT_ROOT", tmp_path)
    report_path = frc.write_crosswalk_report(
        frc.build_crosswalk(frc.flatten_countries(PAYLOAD)), tmp_path / "crosswalk.md"
    )
    report = report_path.read_text(encoding="utf-8")
    assert "Cross-check unavailable" in report


def test_sample_mode_does_not_touch_production_file(monkeypatch, tmp_path) -> None:
    raw = tmp_path / "raw.json"
    raw.write_text(json.dumps(PAYLOAD), encoding="utf-8")
    monkeypatch.setattr(frc, "RAW_PATH", raw)
    monkeypatch.setattr(frc, "INTERIM", tmp_path)
    production = tmp_path / "countries_api.csv"
    production.write_text("sentinel", encoding="utf-8")
    result = frc.fetch_restcountries(offline=True, sample_n=2)
    assert len(result) == 2
    assert production.read_text(encoding="utf-8") == "sentinel"
    assert (tmp_path / "countries_api_sample.csv").exists()


def test_offline_without_raw_fails_clearly(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(frc, "RAW_PATH", tmp_path / "missing.json")
    monkeypatch.setattr(frc, "RAW_V5_PATH", tmp_path / "missing_v5.json")
    with pytest.raises(frc.MissingRawDataError):
        frc.fetch_restcountries(offline=True)


def test_url_uses_config_fields() -> None:
    url, params = frc.countries_url()
    assert url == "https://api.restcountries.com/countries/v5"
    assert params["response_fields"] == (
        "names.common,names.official,codes.alpha_2,codes.alpha_3,"
        "codes.cioc,region,subregion"
    )
    assert params["limit"] == 100


def test_v5_download_paginates_and_registers_only_new_raw_file(
    monkeypatch, tmp_path
) -> None:
    raw_path = tmp_path / "raw" / "restcountries_v5_all.json"
    monkeypatch.setattr(frc, "RAW_V5_PATH", raw_path)
    monkeypatch.setattr(frc, "RAW_PATH", tmp_path / "raw" / "restcountries_all.json")
    monkeypatch.setattr(frc, "INTERIM", tmp_path / "interim")
    monkeypatch.setenv("RESTCOUNTRIES_API_KEY", "unit-test-key")
    pages = [
        {
            "data": {
                "objects": [
                    {"names": {"common": "Egypt", "official": "Egypt"},
                     "codes": {"alpha_2": "EG", "alpha_3": "EGY", "cioc": "EGY"},
                     "region": "Africa", "subregion": "North Africa"}
                ],
                "meta": {"total": 2, "count": 1, "limit": 100, "offset": 0, "more": True},
            }
        },
        {
            "data": {
                "objects": [
                    {"names": {"common": "France", "official": "France"},
                     "codes": {"alpha_2": "FR", "alpha_3": "FRA", "cioc": "FRA"},
                     "region": "Europe", "subregion": "Western Europe"}
                ],
                "meta": {"total": 2, "count": 1, "limit": 100, "offset": 1, "more": False},
            }
        },
    ]
    requests = []

    def fake_get_json(url, params, headers):
        requests.append((url, params, headers))
        return pages[len(requests) - 1]

    registrations = []
    import src.manifest as manifest

    monkeypatch.setattr(frc, "get_json", fake_get_json)
    monkeypatch.setattr(manifest, "register_file", lambda *args: registrations.append(args))

    result = frc.fetch_restcountries(download=True)

    assert result["cca3"].tolist() == ["EGY", "FRA"]
    assert requests[0][2] == {"Authorization": "Bearer unit-test-key"}
    assert requests[1][1]["offset"] == 1
    assert raw_path.exists()
    assert registrations and registrations[0][0] == raw_path
