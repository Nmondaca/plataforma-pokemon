# Modelo de datos P6.1

Esquema completo en las migraciones de Alembic ([`migrations/sql/`](../migrations/sql): `0001` base, `0002` catálogo, `0003` vistas de Champions, `0004` equipos). Las tablas `*_names` (nombres por idioma) se omiten del diagrama: cuelgan de `types`, `pokemon_species`, `abilities` y `moves`, con `language_id` → `languages`.

```mermaid
erDiagram
    generations ||--o{ version_groups : ""
    generations ||--o{ pokemon_species : "introducida en"
    evolution_chains ||--|{ pokemon_species : ""
    pokemon_species |o--o{ pokemon_species : "evoluciona de"
    pokemon_species ||--|{ pokemon : "variedades (forma base, mega, gmax...)"

    pokemon ||--|{ pokemon_types : "slot 1-2"
    types ||--o{ pokemon_types : ""
    types ||--o{ type_efficacy : "atacante"
    types ||--o{ type_efficacy : "defensor"

    pokemon ||--|{ pokemon_stats : "6 stats"
    stats ||--o{ pokemon_stats : ""

    pokemon ||--|{ pokemon_abilities : "slot 1-3"
    abilities ||--o{ pokemon_abilities : ""

    pokemon ||--o{ pokemon_moves : ""
    moves ||--o{ pokemon_moves : ""
    version_groups ||--o{ pokemon_moves : "en qué juego"
    move_learn_methods ||--o{ pokemon_moves : "nivel, MT, huevo..."

    types ||--o{ moves : ""
    move_damage_classes ||--o{ moves : "físico, especial, estado"
    move_targets ||--o{ moves : ""
```

**Especie vs. Pokémon:** la especie es la entrada de la Pokédex (Charizard: número, cadena evolutiva, ratio de captura). El Pokémon es una variedad concreta con sus propios tipos, stats y habilidades (`charizard`, `charizard-mega-x`, `charizard-gmax`). Cada especie tiene exactamente una variedad `is_default` (lo garantiza un índice único parcial).

**Vista `v_pokemon_summary`:** una fila por Pokémon con nombres (es/en), tipos y las 6 stats en columnas más el total. Es la base de la ficha en la API.

## Ampliación P6.1b

```mermaid
erDiagram
    natures ||--o{ nature_names : ""
    item_categories ||--o{ items : ""
    items ||--o{ item_names : ""
    pokemon ||--o{ pokemon_forms : "formas (mega, combate...)"
    pokemon_forms ||--o{ pokemon_form_names : ""
    pokedexes ||--o{ pokemon_dex_numbers : ""
    pokemon_species ||--o{ pokemon_dex_numbers : ""

    teams_team ||--|{ teams_member : "slot 1-6"
    teams_member ||--o{ teams_member_move : "move_slot 1-4"
    teams_member ||--o{ teams_member_stat : "puntos por stat"
    pokemon ||--o{ teams_member : ""
    abilities ||--o{ teams_member : ""
    items |o--o{ teams_member : ""
    natures ||--o{ teams_member : ""
    moves ||--o{ teams_member_move : ""
    stats ||--o{ teams_member_stat : ""
```

(`teams_*` representa las tablas del esquema `teams`.)

**Tablas nuevas (esquema `public`):**
- `natures`, `nature_names`: 25 naturalezas con el stat que sube y el que baja.
- `item_categories`, `items`, `item_names`: objetos con categoría y nombre es/en.
- `pokemon_forms`, `pokemon_form_names`: formas con `is_mega`, `is_battle_only` y nombre propio (`charizard-mega-x` es "Mega-Charizard X").
- `pokedexes`, `pokemon_dex_numbers`: Pokédex regionales y la de `champions`.
- `item_flavor_text`, `move_flavor_text`, `ability_flavor_text`: texto de los juegos (es/en), en una línea.
- `item_prose`, `ability_prose`, `move_effect_prose`: descripción corta en inglés.
- Columna generada `showdown_id` (con índice) en `pokemon`, `moves`, `abilities`, `items` y `natures`.

**Vistas nuevas:**
- `v_item_description`, `v_ability_description`, `v_move_description`: descripción en español desde el texto de los juegos; si falta, la prosa en inglés.
- `v_champions_pokemon`: formas por defecto y Megas de las especies de la Pokédex `champions`, más las formas con movimientos propios.
- `v_champions_learnset`: movimientos válidos por Pokémon; las Megas sin learnset propio heredan el de la forma por defecto.
- `v_champions_moves`: los movimientos distintos de esa lista.

**Esquema `teams`** (la recarga del catálogo no lo toca): `team` (nombre, formato, notas), `member` (slot 1-6: Pokémon, habilidad, objeto, naturaleza, apodo, nivel), `member_move` (4 movimientos) y `member_stat` (puntos por stat). Las FK hacia `public` son `DEFERRABLE` y sin acción al borrar, para que la recarga pueda vaciar y rellenar el catálogo dentro de una transacción y se revierta si deja un equipo huérfano. Un trigger rechaza miembros con formas solo de combate (las Megas se guardan como forma base + Megapiedra).
