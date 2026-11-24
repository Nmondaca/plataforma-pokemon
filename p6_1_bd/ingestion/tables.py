"""Mapeo de los CSV de PokéAPI a las tablas de las migraciones (migrations/sql/).

El orden de TABLES respeta las claves foráneas: cada tabla aparece después de las que referencia.
Solo se toman las columnas que usa el modelo de P6.1; el resto del CSV se ignora.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass


def to_int(value: str) -> int | None:
    return int(value) if value != "" else None


def to_int_zero_as_null(value: str) -> int | None:
    """Para power/accuracy de movimientos: PokéAPI usa NULL ("sin potencia fija", "nunca falla")
    en los movimientos antiguos, pero 0 para lo mismo en varios de Gen 8-9 (p. ej. tachyon-cutter,
    hard-press). Se unifica a NULL para que el significado no dependa de la generación."""
    number = to_int(value)
    return None if number == 0 else number


def to_text(value: str) -> str | None:
    return value if value != "" else None


def to_bool(value: str) -> bool | None:
    if value == "":
        return None
    if value not in ("0", "1"):
        raise ValueError(f"valor booleano inesperado: {value!r}")
    return value == "1"


_WHITESPACE = re.compile(r"\s+")
_SOFT_HYPHEN = chr(0xAD)


def to_clean_text(value: str) -> str | None:
    """Para textos de los juegos: quita guiones blandos y reemplaza todo salto de línea,
    salto de página u otra secuencia de espacios en blanco por un solo espacio. "" -> NULL."""
    if value == "":
        return None
    return _WHITESPACE.sub(" ", value.replace(_SOFT_HYPHEN, "")).strip()


def lang_in(
    column: str = "local_language_id", ids: frozenset[str] = frozenset({"7", "9"})
) -> Callable[[dict[str, str]], bool]:
    """Filtro de filas: conserva solo los idiomas indicados (por defecto es = 7 y en = 9)."""
    return lambda row: row[column] in ids


def lang_in_with_text(
    text_column: str, column: str = "language_id"
) -> Callable[[dict[str, str]], bool]:
    """Como lang_in, pero además omite las filas cuyo texto queda vacío (la fuente trae algunas)."""
    keep_lang = lang_in(column)
    return lambda row: keep_lang(row) and to_clean_text(row[text_column]) is not None


@dataclass(frozen=True)
class Col:
    source: str  # columna en el CSV
    target: str | None = None  # columna en la tabla (None = mismo nombre)
    convert: Callable[[str], object] = to_int

    @property
    def db_name(self) -> str:
        return self.target or self.source


@dataclass(frozen=True)
class TableSpec:
    table: str
    csv: str
    columns: tuple[Col, ...]
    keep: Callable[[dict[str, str]], bool] | None = None  # False = la fila se omite
    # Columnas del CSV que deben ser únicas: ante una fila repetida se conserva la primera
    # (la fuente trae algún duplicado exacto, p. ej. move_effect_prose 443).
    dedupe_on: tuple[str, ...] = ()


def T(source: str, target: str | None = None) -> Col:
    return Col(source, target, to_text)


def TC(source: str, target: str | None = None) -> Col:
    return Col(source, target, to_clean_text)


def B(source: str, target: str | None = None) -> Col:
    return Col(source, target, to_bool)


TABLES: tuple[TableSpec, ...] = (
    # --- Catálogos ---
    TableSpec("languages", "languages", (
        Col("id"), T("iso639"), T("iso3166"), T("identifier"), B("official"),
        Col("order", "sort_order"),
    )),
    TableSpec("generations", "generations", (Col("id"), T("identifier"))),
    TableSpec("version_groups", "version_groups", (
        Col("id"), T("identifier"), Col("generation_id"), Col("order", "sort_order"),
    )),
    TableSpec("stats", "stats", (Col("id"), T("identifier"), B("is_battle_only"))),
    TableSpec("natures", "natures", (
        Col("id"), T("identifier"), Col("decreased_stat_id"), Col("increased_stat_id"),
    )),
    TableSpec("nature_names", "nature_names", (
        Col("nature_id"), Col("local_language_id", "language_id"), T("name"),
    ), keep=lang_in()),
    TableSpec("item_categories", "item_categories", (Col("id"), T("identifier"))),
    # La fuente repite el identifier roseli-berry: el id 2279 es un duplicado sin nombres ni textos
    # (el real es el 723), y items.identifier es UNIQUE.
    TableSpec("items", "items", (Col("id"), T("identifier"), Col("category_id")),
              keep=lambda row: row["id"] != "2279"),
    TableSpec("item_names", "item_names", (
        Col("item_id"), Col("local_language_id", "language_id"), T("name"),
    ), keep=lang_in()),
    TableSpec("move_damage_classes", "move_damage_classes", (Col("id"), T("identifier"))),
    TableSpec("move_targets", "move_targets", (Col("id"), T("identifier"))),
    TableSpec("move_learn_methods", "pokemon_move_methods", (Col("id"), T("identifier"))),
    # --- Tipos ---
    TableSpec("types", "types", (Col("id"), T("identifier"), Col("generation_id"))),
    TableSpec("type_names", "type_names", (
        Col("type_id"), Col("local_language_id", "language_id"), T("name"),
    )),
    TableSpec("type_efficacy", "type_efficacy", (
        Col("damage_type_id"), Col("target_type_id"), Col("damage_factor"),
    )),
    # --- Especies y Pokémon ---
    TableSpec("evolution_chains", "evolution_chains", (Col("id"),)),
    TableSpec("pokemon_species", "pokemon_species", (
        Col("id"), T("identifier"), Col("generation_id"), Col("evolves_from_species_id"),
        Col("evolution_chain_id"), Col("gender_rate"), Col("capture_rate"),
        Col("base_happiness"), B("is_baby"), B("is_legendary"), B("is_mythical"),
        Col("hatch_counter"), B("has_gender_differences"), B("forms_switchable"),
        Col("order", "sort_order"),
    )),
    TableSpec("pokemon_species_names", "pokemon_species_names", (
        Col("pokemon_species_id", "species_id"), Col("local_language_id", "language_id"),
        T("name"), T("genus"),
    )),
    TableSpec("pokedexes", "pokedexes", (Col("id"), T("identifier"), B("is_main_series"))),
    TableSpec("pokemon_dex_numbers", "pokemon_dex_numbers", (
        Col("species_id"), Col("pokedex_id"), Col("pokedex_number"),
    )),
    TableSpec("pokemon", "pokemon", (
        Col("id"), T("identifier"), Col("species_id"), Col("height", "height_dm"),
        Col("weight", "weight_hg"), Col("base_experience"), Col("order", "sort_order"),
        B("is_default"),
    )),
    TableSpec("pokemon_forms", "pokemon_forms", (
        Col("id"), T("identifier"), T("form_identifier"), Col("pokemon_id"), B("is_default"),
        B("is_battle_only"), B("is_mega"), Col("form_order"), Col("order", "sort_order"),
    )),
    TableSpec("pokemon_form_names", "pokemon_form_names", (
        Col("pokemon_form_id", "form_id"), Col("local_language_id", "language_id"),
        T("form_name"), T("pokemon_name"),
    ), keep=lang_in()),
    TableSpec("pokemon_types", "pokemon_types", (Col("pokemon_id"), Col("type_id"), Col("slot"))),
    TableSpec("pokemon_stats", "pokemon_stats", (
        Col("pokemon_id"), Col("stat_id"), Col("base_stat"), Col("effort"),
    )),
    # --- Habilidades ---
    TableSpec("abilities", "abilities", (
        Col("id"), T("identifier"), Col("generation_id"), B("is_main_series"),
    )),
    TableSpec("ability_names", "ability_names", (
        Col("ability_id"), Col("local_language_id", "language_id"), T("name"),
    )),
    TableSpec("pokemon_abilities", "pokemon_abilities", (
        Col("pokemon_id"), Col("ability_id"), B("is_hidden"), Col("slot"),
    )),
    # --- Movimientos ---
    TableSpec("moves", "moves", (
        Col("id"), T("identifier"), Col("generation_id"), Col("type_id"),
        Col("power", convert=to_int_zero_as_null), Col("pp"),
        Col("accuracy", convert=to_int_zero_as_null), Col("priority"), Col("target_id"),
        Col("damage_class_id"), Col("effect_id"), Col("effect_chance"),
    )),
    TableSpec("move_names", "move_names", (
        Col("move_id"), Col("local_language_id", "language_id"), T("name"),
    )),
    TableSpec("pokemon_moves", "pokemon_moves", (
        Col("pokemon_id"), Col("version_group_id"), Col("move_id"),
        Col("pokemon_move_method_id", "learn_method_id"), Col("level"),
        Col("order", "sort_order"), Col("mastery"),
    )),
    # --- Descripciones: flavor text de los juegos (es/en) y efecto corto de PokéAPI (solo en) ---
    TableSpec("item_flavor_text", "item_flavor_text", (
        Col("item_id"), Col("version_group_id"), Col("language_id"), TC("flavor_text"),
    ), keep=lang_in_with_text("flavor_text")),
    TableSpec("move_flavor_text", "move_flavor_text", (
        Col("move_id"), Col("version_group_id"), Col("language_id"), TC("flavor_text"),
    ), keep=lang_in_with_text("flavor_text")),
    TableSpec("ability_flavor_text", "ability_flavor_text", (
        Col("ability_id"), Col("version_group_id"), Col("language_id"), TC("flavor_text"),
    ), keep=lang_in_with_text("flavor_text")),
    TableSpec("item_prose", "item_prose", (
        Col("item_id"), Col("local_language_id", "language_id"), TC("short_effect"),
    ), keep=lang_in()),
    TableSpec("ability_prose", "ability_prose", (
        Col("ability_id"), Col("local_language_id", "language_id"), TC("short_effect"),
    ), keep=lang_in()),
    TableSpec("move_effect_prose", "move_effect_prose", (
        Col("move_effect_id", "effect_id"), Col("local_language_id", "language_id"),
        TC("short_effect"),
    ), keep=lang_in(), dedupe_on=("move_effect_id", "local_language_id")),
)
