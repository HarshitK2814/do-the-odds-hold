import polars as pl

from odds.categories import add_category, category_of

RULES = {"weather": ["^HIGH"], "sports": ["^NFL"], "crypto": ["^BTC"]}


def test_category_strips_kx_and_matches_first():
    assert category_of("KXHIGHNY", RULES) == "weather"
    assert category_of("HIGHCHI", RULES) == "weather"
    assert category_of("kxnflgame", RULES) == "sports"
    assert category_of("FOOBAR", RULES) == "other"


def test_add_category_column():
    df = pl.DataFrame({"series": ["KXBTCD", "KXNFLGAME", "ZZZ"]})
    assert add_category(df, RULES)["category"].to_list() == ["crypto", "sports", "other"]
