from pathlib import Path

from frpc.core import build_url, calendar, canonical, report, save


def record(number="2026-00001", title="Child Care Rule", deadline="2026-12-01"):
    return {
        "document_number": number,
        "title": title,
        "type": "Proposed Rule",
        "publication_date": "2026-08-01",
        "comments_close_on": deadline,
        "html_url": f"https://www.federalregister.gov/d/{number}",
        "pdf_url": f"https://www.govinfo.gov/{number}.pdf",
    }


def test_canonical_stable():
    assert canonical({"b": 1, "a": 2}) == canonical({"a": 2, "b": 1})


def test_url_is_official_get_search():
    url = build_url("child care", ["PRORULE"], 5000)
    assert (
        url.startswith("https://www.federalregister.gov/api/v1/documents.json?")
        and "per_page=1000" in url
    )


def test_invalid_type_rejected():
    import pytest

    with pytest.raises(ValueError):
        build_url("x", ["COMMENT"], 10)


def test_save_detects_changes(tmp_path: Path):
    first = save(tmp_path, "q", {"results": [record()]})
    second = save(tmp_path, "q", {"results": [record(title="Changed")]})
    assert first["new"] == ["2026-00001"] and second["changed"] == ["2026-00001"]


def test_outputs_warn_and_link(tmp_path: Path):
    save(tmp_path, "q", {"results": [record()]})
    assert "Verify the official Federal Register PDF" in report(tmp_path)
    output = calendar(tmp_path)
    assert "BEGIN:VEVENT" in output and "VERIFY deadline" in output and "20261201" in output


def test_missing_deadline_not_calendar_event(tmp_path: Path):
    save(tmp_path, "q", {"results": [record(deadline=None)]})
    assert "BEGIN:VEVENT" not in calendar(tmp_path)


def test_past_deadline_not_calendar_event(tmp_path: Path):
    save(tmp_path, "q", {"results": [record(deadline="2000-01-01")]})
    assert "BEGIN:VEVENT" not in calendar(tmp_path)
