"""Tests unitarios (sin base de datos): cálculo de efectividades y utilidades SQL."""

import pytest

from app.catalog import Catalog, TypeInfo
from app.sqlutil import key_filter, like_patterns

FIRE, WATER, GRASS, GROUND, FLYING = 10, 11, 12, 5, 3


@pytest.fixture
def catalog() -> Catalog:
    types = {
        i: TypeInfo(i, ident, {"es": es, "en": ident.title()})
        for i, ident, es in [(FIRE, "fire", "Fuego"), (WATER, "water", "Agua"),
                             (GRASS, "grass", "Planta"), (GROUND, "ground", "Tierra"),
                             (FLYING, "flying", "Volador")]
    }
    efficacy = {
        (WATER, FIRE): 200, (FIRE, GRASS): 200, (GROUND, FLYING): 0,
        (FIRE, FIRE): 50, (WATER, GRASS): 50, (GRASS, FLYING): 50, (GRASS, GRASS): 50,
    }
    return Catalog(types, efficacy)


def test_multiplier_single_type(catalog):
    assert catalog.multiplier(WATER, [FIRE]) == 2.0
    assert catalog.multiplier(FIRE, [FIRE]) == 0.5


def test_multiplier_combines_two_types(catalog):
    assert catalog.multiplier(GRASS, [GRASS, FLYING]) == 0.25
    assert catalog.multiplier(GROUND, [FIRE, FLYING]) == 0  # inmunidad anula todo


def test_missing_pair_is_neutral(catalog):
    assert catalog.multiplier(FLYING, [WATER]) == 1.0


def test_defensive_matchups_sorted_most_damaging_first(catalog):
    result = catalog.defensive_matchups([GRASS], "es")
    multipliers = [r["multiplier"] for r in result]
    assert multipliers == sorted(multipliers, reverse=True)
    assert result[0] == {"type": {"id": FIRE, "identifier": "fire", "name": "Fuego"},
                         "multiplier": 2.0}


def test_type_name_falls_back_to_english_then_identifier():
    assert TypeInfo(1, "normal", {"en": "Normal"}).name("es") == "Normal"
    assert TypeInfo(1, "normal", {}).name("es") == "normal"


def test_like_patterns_escape_wildcards():
    params = like_patterns(" 100%_ok ")
    assert params["q"] == "100%_ok"
    assert params["contains"] == "%100\\%\\_ok%"
    assert params["prefix"] == "100\\%\\_ok%"


def test_like_patterns_empty_is_no_search():
    assert like_patterns("   ") == {"q": None, "prefix": None, "contains": None}


def test_key_filter_by_id_or_identifier():
    assert key_filter("p", "25") == ("p.id = %(key)s", {"key": 25})
    assert key_filter("p", "Pikachu") == ("p.identifier = %(key)s", {"key": "pikachu"})
