-- P6.1b · Catálogo nuevo: naturalezas, objetos, formas, pokédex, descripciones e ids de Showdown.
-- Migración 0002. Solo es/en (language_id 7 y 9) en las tablas de texto.

-- ===================================================================== Naturalezas

CREATE TABLE natures (
    id                 integer PRIMARY KEY,
    identifier         text    NOT NULL UNIQUE,
    decreased_stat_id  integer NOT NULL REFERENCES stats,
    increased_stat_id  integer NOT NULL REFERENCES stats  -- igual a la anterior = neutra
);

CREATE TABLE nature_names (
    nature_id    integer NOT NULL REFERENCES natures,
    language_id  integer NOT NULL REFERENCES languages,
    name         text    NOT NULL,
    PRIMARY KEY (nature_id, language_id)
);

-- ===================================================================== Objetos

CREATE TABLE item_categories (
    id          integer PRIMARY KEY,
    identifier  text    NOT NULL UNIQUE
);

CREATE TABLE items (
    id           integer PRIMARY KEY,
    identifier   text    NOT NULL UNIQUE,
    category_id  integer NOT NULL REFERENCES item_categories
);
CREATE INDEX ON items (category_id);

CREATE TABLE item_names (
    item_id      integer NOT NULL REFERENCES items,
    language_id  integer NOT NULL REFERENCES languages,
    name         text    NOT NULL,
    PRIMARY KEY (item_id, language_id)
);

-- ===================================================================== Formas

-- Formas de un Pokémon (megas, regionales, ...). Una forma "de combate" (is_battle_only) solo
-- existe durante el combate y no puede equiparse en un equipo.
CREATE TABLE pokemon_forms (
    id               integer PRIMARY KEY,
    identifier       text    NOT NULL UNIQUE,
    form_identifier  text,                       -- NULL = forma base
    pokemon_id       integer NOT NULL REFERENCES pokemon,
    is_default       boolean NOT NULL,
    is_battle_only   boolean NOT NULL,
    is_mega          boolean NOT NULL,
    form_order       integer NOT NULL,
    sort_order       integer NOT NULL
);
CREATE INDEX ON pokemon_forms (pokemon_id);
-- Cada Pokémon tiene a lo más una forma por defecto.
CREATE UNIQUE INDEX pokemon_forms_one_default ON pokemon_forms (pokemon_id) WHERE is_default;

CREATE TABLE pokemon_form_names (
    form_id       integer NOT NULL REFERENCES pokemon_forms,
    language_id   integer NOT NULL REFERENCES languages,
    form_name     text,   -- p. ej. "Mega-Charizard X"
    pokemon_name  text,   -- nombre completo cuando la fuente lo trae
    PRIMARY KEY (form_id, language_id)
);

-- ===================================================================== Pokédex

CREATE TABLE pokedexes (
    id              integer PRIMARY KEY,
    identifier      text    NOT NULL UNIQUE,
    is_main_series  boolean NOT NULL
);

CREATE TABLE pokemon_dex_numbers (
    species_id      integer NOT NULL REFERENCES pokemon_species,
    pokedex_id      integer NOT NULL REFERENCES pokedexes,
    pokedex_number  integer NOT NULL,
    PRIMARY KEY (species_id, pokedex_id)
);
CREATE INDEX ON pokemon_dex_numbers (pokedex_id, pokedex_number);

-- ===================================================================== Descripciones

-- Texto de los juegos por versión (ya sin saltos de línea ni guiones blandos).
CREATE TABLE item_flavor_text (
    item_id           integer NOT NULL REFERENCES items,
    version_group_id  integer NOT NULL REFERENCES version_groups,
    language_id       integer NOT NULL REFERENCES languages,
    flavor_text       text    NOT NULL,
    PRIMARY KEY (item_id, version_group_id, language_id)
);

CREATE TABLE move_flavor_text (
    move_id           integer NOT NULL REFERENCES moves,
    version_group_id  integer NOT NULL REFERENCES version_groups,
    language_id       integer NOT NULL REFERENCES languages,
    flavor_text       text    NOT NULL,
    PRIMARY KEY (move_id, version_group_id, language_id)
);

CREATE TABLE ability_flavor_text (
    ability_id        integer NOT NULL REFERENCES abilities,
    version_group_id  integer NOT NULL REFERENCES version_groups,
    language_id       integer NOT NULL REFERENCES languages,
    flavor_text       text    NOT NULL,
    PRIMARY KEY (ability_id, version_group_id, language_id)
);

-- Efecto corto de PokéAPI: en la práctica solo existe en inglés (language_id 9).
CREATE TABLE item_prose (
    item_id       integer NOT NULL REFERENCES items,
    language_id   integer NOT NULL REFERENCES languages,
    short_effect  text,
    PRIMARY KEY (item_id, language_id)
);

CREATE TABLE ability_prose (
    ability_id    integer NOT NULL REFERENCES abilities,
    language_id   integer NOT NULL REFERENCES languages,
    short_effect  text,
    PRIMARY KEY (ability_id, language_id)
);

-- Sin FK a moves: moves.effect_id no es clave foránea (varios movimientos comparten efecto).
CREATE TABLE move_effect_prose (
    effect_id     integer NOT NULL,
    language_id   integer NOT NULL REFERENCES languages,
    short_effect  text,
    PRIMARY KEY (effect_id, language_id)
);

-- Descripción única por idioma. es: flavor text del juego más reciente que lo tenga en español.
-- en: efecto corto de PokéAPI si existe; si no, el flavor text en inglés más reciente.
CREATE VIEW v_item_description AS
SELECT item_id, language_id, description FROM (
    SELECT DISTINCT ON (f.item_id) f.item_id, f.language_id, f.flavor_text AS description
    FROM item_flavor_text f JOIN version_groups vg ON vg.id = f.version_group_id
    WHERE f.language_id = 7
    ORDER BY f.item_id, vg.sort_order DESC
) es
UNION ALL
SELECT i.id, 9, coalesce(p.short_effect, fb.description)
FROM items i
LEFT JOIN item_prose p ON p.item_id = i.id AND p.language_id = 9
LEFT JOIN (
    SELECT DISTINCT ON (f.item_id) f.item_id, f.flavor_text AS description
    FROM item_flavor_text f JOIN version_groups vg ON vg.id = f.version_group_id
    WHERE f.language_id = 9
    ORDER BY f.item_id, vg.sort_order DESC
) fb ON fb.item_id = i.id
WHERE coalesce(p.short_effect, fb.description) IS NOT NULL;

CREATE VIEW v_ability_description AS
SELECT ability_id, language_id, description FROM (
    SELECT DISTINCT ON (f.ability_id) f.ability_id, f.language_id, f.flavor_text AS description
    FROM ability_flavor_text f JOIN version_groups vg ON vg.id = f.version_group_id
    WHERE f.language_id = 7
    ORDER BY f.ability_id, vg.sort_order DESC
) es
UNION ALL
SELECT a.id, 9, coalesce(p.short_effect, fb.description)
FROM abilities a
LEFT JOIN ability_prose p ON p.ability_id = a.id AND p.language_id = 9
LEFT JOIN (
    SELECT DISTINCT ON (f.ability_id) f.ability_id, f.flavor_text AS description
    FROM ability_flavor_text f JOIN version_groups vg ON vg.id = f.version_group_id
    WHERE f.language_id = 9
    ORDER BY f.ability_id, vg.sort_order DESC
) fb ON fb.ability_id = a.id
WHERE coalesce(p.short_effect, fb.description) IS NOT NULL;

-- Para movimientos la prose se une por moves.effect_id.
CREATE VIEW v_move_description AS
SELECT move_id, language_id, description FROM (
    SELECT DISTINCT ON (f.move_id) f.move_id, f.language_id, f.flavor_text AS description
    FROM move_flavor_text f JOIN version_groups vg ON vg.id = f.version_group_id
    WHERE f.language_id = 7
    ORDER BY f.move_id, vg.sort_order DESC
) es
UNION ALL
SELECT m.id, 9, coalesce(p.short_effect, fb.description)
FROM moves m
LEFT JOIN move_effect_prose p ON p.effect_id = m.effect_id AND p.language_id = 9
LEFT JOIN (
    SELECT DISTINCT ON (f.move_id) f.move_id, f.flavor_text AS description
    FROM move_flavor_text f JOIN version_groups vg ON vg.id = f.version_group_id
    WHERE f.language_id = 9
    ORDER BY f.move_id, vg.sort_order DESC
) fb ON fb.move_id = m.id
WHERE coalesce(p.short_effect, fb.description) IS NOT NULL;

-- ===================================================================== Ids de Showdown

-- Showdown ignora todo lo que no sea a-z0-9 del slug: mr-mime -> mrmime. No es único: varias
-- formas pueden colapsar al mismo id (se reporta como advertencia en ingestion/validate.py).
ALTER TABLE pokemon   ADD COLUMN showdown_id text GENERATED ALWAYS AS
    (regexp_replace(identifier, '[^a-z0-9]', '', 'g')) STORED;
ALTER TABLE moves     ADD COLUMN showdown_id text GENERATED ALWAYS AS
    (regexp_replace(identifier, '[^a-z0-9]', '', 'g')) STORED;
ALTER TABLE abilities ADD COLUMN showdown_id text GENERATED ALWAYS AS
    (regexp_replace(identifier, '[^a-z0-9]', '', 'g')) STORED;
ALTER TABLE items     ADD COLUMN showdown_id text GENERATED ALWAYS AS
    (regexp_replace(identifier, '[^a-z0-9]', '', 'g')) STORED;
ALTER TABLE natures   ADD COLUMN showdown_id text GENERATED ALWAYS AS
    (regexp_replace(identifier, '[^a-z0-9]', '', 'g')) STORED;
CREATE INDEX pokemon_showdown_id ON pokemon (showdown_id);
CREATE INDEX moves_showdown_id ON moves (showdown_id);
CREATE INDEX abilities_showdown_id ON abilities (showdown_id);
CREATE INDEX items_showdown_id ON items (showdown_id);
CREATE INDEX natures_showdown_id ON natures (showdown_id);
