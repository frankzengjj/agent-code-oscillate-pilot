import pytest
from pilot.preflight import check_credit

def test_credit_ok_and_fail(capsys):
    check_credit(None, 10)
    check_credit({"limit": None, "usage": 100.0, "limit_remaining": None}, 50)
    check_credit({"limit": 200.0, "usage": 100.0, "limit_remaining": 100.0}, 50)
    check_credit({"limit": 200.0, "usage": 100.0}, 50)  # remaining derived
    with pytest.raises(SystemExit):
        check_credit({"limit": 150.0, "usage": 100.0, "limit_remaining": 50.0}, 57.6)
    out = capsys.readouterr().out
    assert "no spending limit" in out and "has room" in out
