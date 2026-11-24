"""Tests unitarios de la transformación CSV → filas (no requieren base de datos)."""

import pytest

from ingestion.load import read_rows
from ingestion.tables import (
    TABLES,
    Col,
    T,
    TableSpec,
    lang_in,
    to_bool,
    to_clean_text,
    to_int,
    to_int_zero_as_null,
    to_text,
)


def test_converters_empty_is_null():
    assert to_int("") is None
    assert to_text("") is None
    assert to_bool("") is None


def test_converters_values():
    assert to_int("42") == 42
    assert to_text("pikachu") == "pikachu"
    assert to_bool("1") is True
    assert to_bool("0") is False


def test_to_bool_rejects_unexpected_values():
    with pytest.raises(ValueError, match="booleano"):
        to_bool("yes")


def test_zero_as_null_only_affects_zero():
    assert to_int_zero_as_null("0") is None
    assert to_int_zero_as_null("") is None
    assert to_int_zero_as_null("90") == 90


def test_tables_respect_fk_order():
    """Cada tabla referenciada por una columna *_id debe cargarse antes que quien la referencia."""
    order = [t.table for t in TABLES]
    deps = {
        "pokemon": "pokemon_species",
        "pokemon_species": "evolution_chains",
        "pokemon_moves": "moves",
        "moves": "types",
        "type_efficacy": "types",
        "pokemon_abilities": "abilities",
        "version_groups": "generations",
    }
    for child, parent in deps.items():
        assert order.index(parent) < order.index(child), f"{parent} debe ir antes que {child}"


def test_table_names_unique():
    names = [t.table for t in TABLES]
    assert len(names) == len(set(names))


def test_read_rows_selects_renames_and_converts(tmp_path):
    (tmp_path / "demo.csv").write_text(
        "id,identifier,extra,order,is_default\n1,bulbasaur,x,1,1\n2,ivysaur,y,,0\n",
        encoding="utf-8",
    )
    spec = TableSpec("demo", "demo", (
        Col("id"), Col("identifier", convert=to_text), Col("order", "sort_order"),
        Col("is_default", convert=to_bool),
    ))
    assert list(read_rows(tmp_path / "demo.csv", spec)) == [
        (1, "bulbasaur", 1, True),
        (2, "ivysaur", None, False),
    ]


def test_read_rows_fails_on_missing_column(tmp_path):
    (tmp_path / "demo.csv").write_text("id\n1\n", encoding="utf-8")
    spec = TableSpec("demo", "demo", (Col("id"), Col("species_id")))
    with pytest.raises(ValueError, match="faltan columnas"):
        list(read_rows(tmp_path / "demo.csv", spec))


def test_read_rows_reports_line_on_bad_value(tmp_path):
    (tmp_path / "demo.csv").write_text("id\n1\nabc\n", encoding="utf-8")
    spec = TableSpec("demo", "demo", (Col("id"),))
    with pytest.raises(ValueError, match=r"demo\.csv:3"):
        list(read_rows(tmp_path / "demo.csv", spec))


def test_clean_text_collapses_whitespace_and_soft_hyphens():
    soft_hyphen = chr(0xAD)
    raw = "Sube el" + chr(10) + "ataque" + chr(12) + " de un" + soft_hyphen + "Pokémon. "
    assert to_clean_text(raw) == "Sube el ataque de unPokémon."
    assert to_clean_text("") is None


def test_lang_in_keeps_only_es_en():
    keep = lang_in("language_id")
    assert keep({"language_id": "7"}) and keep({"language_id": "9"})
    assert not keep({"language_id": "5"})


def test_read_rows_applies_keep(tmp_path):
    csv_text = "id,local_language_id,name" + chr(10) + "1,7,Uno" + chr(10) + "1,5,Un" + chr(10)
    (tmp_path / "x.csv").write_text(csv_text, encoding="utf-8")
    spec = TableSpec("x", "x", (Col("id"), Col("local_language_id"), T("name")), keep=lang_in())
    assert list(read_rows(tmp_path / "x.csv", spec)) == [(1, 7, "Uno")]


def test_new_tables_declared_after_their_dependencies():
    order = [s.table for s in TABLES]
    for before, after in [("stats", "natures"), ("pokemon", "pokemon_forms"),
                          ("items", "item_flavor_text"), ("pokedexes", "pokemon_dex_numbers")]:
        assert order.index(before) < order.index(after)


def test_read_rows_dedupes_on_key(tmp_path):
    csv_text = "id,name" + chr(10) + "1,Uno" + chr(10) + "1,Uno" + chr(10) + "2,Dos" + chr(10)
    (tmp_path / "x.csv").write_text(csv_text, encoding="utf-8")
    spec = TableSpec("x", "x", (Col("id"), T("name")), dedupe_on=("id",))
    assert list(read_rows(tmp_path / "x.csv", spec)) == [(1, "Uno"), (2, "Dos")]
