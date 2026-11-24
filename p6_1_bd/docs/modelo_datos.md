# Modelo de datos P6.1

Esquema completo en [`db/schema.sql`](../db/schema.sql). Las tablas `*_names` (nombres por idioma) se omiten del diagrama: cuelgan de `types`, `pokemon_species`, `abilities` y `moves`, con `language_id` → `languages`.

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
