"""纯函数测试：接口解析与签到结果拼装，不触网、不碰数据库"""

from PPUID.ppuid_hyg.api import _as_int, _as_str, _as_bool, _parse_codex
from PPUID.ppuid_hyg.sign import _result, _parse_sign_info, _parse_sign_list


def test_as_str_only_accepts_str() -> None:
    assert _as_str("a") == "a"
    assert _as_str(1) == ""
    assert _as_str(None) == ""


def test_as_int_handles_bool_and_numeric_string() -> None:
    assert _as_int(3) == 3
    assert _as_int("42") == 42
    assert _as_int(True) == 1
    assert _as_int("abc") == 0
    assert _as_int(None) == 0


def test_as_bool_only_true_is_true() -> None:
    assert _as_bool(True) is True
    assert _as_bool(1) is False
    assert _as_bool("true") is False


def test_parse_codex_handles_missing_fields() -> None:
    codex = _parse_codex(None)
    assert codex["list"] == []
    assert codex["total_progress"]["percent"] == 0.0
    assert codex["codex_score"] == "0"


def test_parse_codex_reads_real_shape() -> None:
    raw = {
        "most_recent_score": "0",
        "list": [
            {"cur": "20", "total": "269", "codex_type": 1, "id": 1, "name": "动物"},
        ],
        "total_progress": {"cur": "61", "total": "2283", "percent": 2.6},
        "codex_score": "514",
    }
    codex = _parse_codex(raw)
    assert len(codex["list"]) == 1
    assert codex["list"][0]["name"] == "动物"
    assert codex["list"][0]["codex_type"] == 1
    assert codex["total_progress"]["percent"] == 2.6
    assert codex["codex_score"] == "514"


def test_parse_codex_skips_non_dict_items() -> None:
    raw = {"list": ["bad", None, {"cur": "1", "total": "2", "name": "A"}]}
    codex = _parse_codex(raw)
    assert len(codex["list"]) == 1
    assert codex["list"][0]["name"] == "A"


def test_parse_sign_info_returns_none_for_bad_input() -> None:
    assert _parse_sign_info(None) is None
    assert _parse_sign_info("x") is None


def test_parse_sign_info_reads_flags() -> None:
    info = _parse_sign_info(
        {
            "total_sign_day": 5,
            "today": "2026-12-08",
            "is_sign": True,
            "sign_cnt_missed": 2,
        }
    )
    assert info is not None
    assert info["total_sign_day"] == 5
    assert info["is_sign"] is True
    assert info["sign_cnt_missed"] == 2


def test_parse_sign_list_requires_awards() -> None:
    assert _parse_sign_list({}) is None
    parsed = _parse_sign_list({"month": 12, "awards": [{"name": "星尘", "cnt": 60}]})
    assert parsed is not None
    assert parsed["month"] == 12
    assert parsed["awards"][0]["name"] == "星尘"


def test_sign_result_defaults() -> None:
    ok = _result(True, "签到成功")
    assert ok["award"] == ""
    assert ok["total"] == 0
    assert ok["missed"] == 0
