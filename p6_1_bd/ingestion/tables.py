"""Mapeo de los CSV de PokéAPI a las tablas de db/schema.sql.

El orden de TABLES respeta las claves foráneas: cada tabla aparece después de las que referencia.
Solo se toman las columnas que usa el modelo de P6.1; el resto del CSV se ignora.
"""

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


def T(source: str, target: str | None = None) -> Col:
    return Col(source, target, to_text)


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
    TableSpec("pokemon", "pokemon", (
        Col("id"), T("identifier"), Col("species_id"), Col("height", "height_dm"),
        Col("weight", "weight_hg"), Col("base_experience"), Col("order", "sort_order"),
        B("is_default"),
    )),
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
)
