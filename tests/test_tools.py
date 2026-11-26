from app.tools import search_tickets


def test_search_tickets_is_case_insensitive():
    ids = {t["id"] for t in search_tickets("VPN")}
    assert ids == {"INC-1001", "INC-1007"}


def test_search_tickets_no_match():
    assert search_tickets("kubernetes") == []
