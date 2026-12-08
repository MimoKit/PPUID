"""纯解析逻辑测试：parser.py 不依赖 gsuid_core，也不触网"""

from ppuid_parser import (
    as_int,
    as_str,
    as_bool,
    parse_npcs,
    empty_codex,
    parse_codex,
    parse_roles,
    parse_role_info,
    parse_sign_info,
    parse_sign_list,
    make_sign_result,
)


def test_as_str_only_accepts_str() -> None:
    assert as_str("a") == "a"
    assert as_str(1) == ""
    assert as_str(None) == ""


def test_as_int_handles_bool_and_numeric_string() -> None:
    assert as_int(3) == 3
    assert as_int("42") == 42
    assert as_int(True) == 1
    assert as_int("abc") == 0
    assert as_int(None) == 0


def test_as_bool_only_true_is_true() -> None:
    assert as_bool(True) is True
    assert as_bool(1) is False
    assert as_bool("true") is False


def test_empty_codex_has_safe_defaults() -> None:
    codex = empty_codex()
    assert codex["list"] == []
    assert codex["total_progress"]["percent"] == 0.0
    assert codex["codex_score"] == "0"


def test_parse_codex_handles_missing_fields() -> None:
    codex = parse_codex(None)
    assert codex["list"] == []
    assert codex["total_progress"]["percent"] == 0.0


def test_parse_codex_reads_real_shape() -> None:
    raw = {
        "most_recent_score": "0",
        "list": [
            {"cur": "20", "total": "269", "codex_type": 1, "id": 1, "name": "动物"},
        ],
        "total_progress": {"cur": "61", "total": "2283", "percent": 2.6},
        "codex_score": "514",
    }
    codex = parse_codex(raw)
    assert len(codex["list"]) == 1
    assert codex["list"][0]["name"] == "动物"
    assert codex["list"][0]["codex_type"] == 1
    assert codex["total_progress"]["percent"] == 2.6
    assert codex["codex_score"] == "514"


def test_parse_codex_skips_non_dict_items() -> None:
    raw = {"list": ["bad", None, {"cur": "1", "total": "2", "name": "A"}]}
    codex = parse_codex(raw)
    assert len(codex["list"]) == 1
    assert codex["list"][0]["name"] == "A"


def test_parse_role_info_returns_none_for_bad_input() -> None:
    assert parse_role_info(None) is None
    assert parse_role_info("x") is None


def test_parse_role_info_reads_real_shape() -> None:
    role = parse_role_info(
        {
            "avatar": "https://example.com/a.png",
            "nickname": "林林",
            "galaxy_name": "禾夏",
            "main_land_name": "home",
            "cumulative_login_days": 1,
            "planet_tree_level": 1,
            "is_online": False,
        }
    )
    assert role is not None
    assert role["nickname"] == "林林"
    assert role["galaxy_name"] == "禾夏"
    assert role["cumulative_login_days"] == 1
    assert role["is_online"] is False


def test_parse_role_info_falls_back_to_given_region() -> None:
    role = parse_role_info({"nickname": "A"}, region="prod_gf_cn")
    assert role is not None
    assert role["region"] == "prod_gf_cn"


def test_parse_roles_skips_bad_items() -> None:
    roles = parse_roles(["bad", {"game_uid": "104981843", "region": "prod_gf_cn", "level": "1"}])
    assert len(roles) == 1
    assert roles[0]["game_uid"] == "104981843"
    assert roles[0]["level"] == 1


def test_parse_roles_returns_empty_for_non_list() -> None:
    assert parse_roles(None) == []


def test_parse_npcs_reads_nap_list_shape() -> None:
    npcs = parse_npcs([{"id": 1010, "name_mi18n": "云果", "icon": "u", "favor_level": 3}])
    assert len(npcs) == 1
    assert npcs[0]["name_mi18n"] == "云果"
    assert npcs[0]["favor_level"] == 3


def test_parse_npcs_returns_empty_for_non_list() -> None:
    assert parse_npcs({}) == []


def test_parse_sign_info_returns_none_for_bad_input() -> None:
    assert parse_sign_info(None) is None
    assert parse_sign_info("x") is None


def test_parse_sign_info_reads_flags() -> None:
    info = parse_sign_info(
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


def test_parse_sign_info_defaults_missing_fields() -> None:
    info = parse_sign_info({})
    assert info is not None
    assert info["total_sign_day"] == 0
    assert info["is_sign"] is False
    assert info["today"] == ""


def test_parse_sign_list_requires_awards() -> None:
    assert parse_sign_list({}) is None
    parsed = parse_sign_list({"month": 12, "awards": [{"name": "星尘", "cnt": 60}]})
    assert parsed is not None
    assert parsed["month"] == 12
    assert parsed["awards"][0]["name"] == "星尘"


def test_parse_sign_list_skips_bad_awards() -> None:
    parsed = parse_sign_list({"awards": ["bad", {"name": "A", "cnt": 1}]})
    assert parsed is not None
    assert len(parsed["awards"]) == 1


def test_sign_result_defaults() -> None:
    ok = make_sign_result(True, "签到成功")
    assert ok["award"] == ""
    assert ok["total"] == 0
    assert ok["missed"] == 0
