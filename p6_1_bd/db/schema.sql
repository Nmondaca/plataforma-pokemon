-- P6.1 · Esquema relacional base (OLTP normalizado) a partir del dump CSV de PokéAPI.
--
-- Convenciones:
--   * Los id se conservan desde PokéAPI (no son SERIAL): así los datos son trazables a la fuente
--     y las recargas mantienen los mismos id que usarán la API y los clientes.
--   * "identifier" es el slug en inglés (pikachu, thunderbolt); los nombres visibles van en las
--     tablas *_names por idioma (es = 7, en = 9).
--   * Las unidades originales se explicitan en el nombre de la columna (height_dm, weight_hg).
--   * La columna "order" de PokéAPI se renombra a sort_order (ORDER es palabra reservada).
--
-- La ingesta (python -m ingestion.load) vacía y recarga todas las tablas de datos en una
-- sola transacción. Los cambios de esquema posteriores (P6.1b) se harán con migraciones.

-- Búsqueda difusa por trigramas (P6.2): "pikachuu" o "garchom" encuentran el Pokémon.
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ===================================================================== Catálogos

CREATE TABLE languages (
    id          integer PRIMARY KEY,
    iso639      text    NOT NULL,
    iso3166     text    NOT NULL,
    identifier  text    NOT NULL UNIQUE,
    official    boolean NOT NULL,
    sort_order  integer NOT NULL
);

CREATE TABLE generations (
    id          integer PRIMARY KEY,
    identifier  text    NOT NULL UNIQUE
);

CREATE TABLE version_groups (
    id             integer PRIMARY KEY,
    identifier     text    NOT NULL UNIQUE,
    generation_id  integer NOT NULL REFERENCES generations,
    sort_order     integer NOT NULL
);

CREATE TABLE stats (
    id              integer PRIMARY KEY,
    identifier      text    NOT NULL UNIQUE,
    is_battle_only  boolean NOT NULL  -- accuracy/evasion: solo existen en combate
);

CREATE TABLE move_damage_classes (
    id          integer PRIMARY KEY,
    identifier  text NOT NULL UNIQUE   -- status, physical, special
);

CREATE TABLE move_targets (
    id          integer PRIMARY KEY,
    identifier  text NOT NULL UNIQUE
);

CREATE TABLE move_learn_methods (
    id          integer PRIMARY KEY,
    identifier  text NOT NULL UNIQUE   -- level-up, egg, tutor, machine, ...
);

-- ===================================================================== Tipos

CREATE TABLE types (
    id             integer PRIMARY KEY,
    identifier     text    NOT NULL UNIQUE,
    generation_id  integer NOT NULL REFERENCES generations
);
COMMENT ON TABLE types IS
    'Incluye tipos no jugables: stellar (19), unknown (10001) y shadow (10002).';

CREATE TABLE type_names (
    type_id      integer NOT NULL REFERENCES types,
    language_id  integer NOT NULL REFERENCES languages,
    name         text    NOT NULL,
    PRIMARY KEY (type_id, language_id)
);

CREATE TABLE type_efficacy (
    damage_type_id  integer  NOT NULL REFERENCES types,
    target_type_id  integer  NOT NULL REFERENCES types,
    damage_factor   smallint NOT NULL CHECK (damage_factor IN (0, 50, 100, 200)),
    PRIMARY KEY (damage_type_id, target_type_id)
);
COMMENT ON COLUMN type_efficacy.damage_factor IS
    'Multiplicador en porcentaje: 0 = inmune, 50 = poco eficaz, 100 = neutro, 200 = súper eficaz.';

-- ===================================================================== Especies y Pokémon

CREATE TABLE evolution_chains (
    id  integer PRIMARY KEY
);

-- Especie = la "entrada" de la Pokédex (Charizard). Un Pokémon = una variedad concreta con
-- sus propios tipos y stats (charizard, charizard-mega-x, charizard-gmax).
CREATE TABLE pokemon_species (
    id                       integer  PRIMARY KEY,
    identifier               text     NOT NULL UNIQUE,
    generation_id            integer  NOT NULL REFERENCES generations,
    evolves_from_species_id  integer  REFERENCES pokemon_species,
    evolution_chain_id       integer  NOT NULL REFERENCES evolution_chains,
    gender_rate              smallint NOT NULL CHECK (gender_rate BETWEEN -1 AND 8),
    capture_rate             smallint NOT NULL CHECK (capture_rate BETWEEN 0 AND 255),
    base_happiness           smallint,
    is_baby                  boolean  NOT NULL,
    is_legendary             boolean  NOT NULL,
    is_mythical              boolean  NOT NULL,
    hatch_counter            smallint,
    has_gender_differences   boolean  NOT NULL,
    forms_switchable         boolean  NOT NULL,
    sort_order               integer  NOT NULL
);
COMMENT ON COLUMN pokemon_species.gender_rate IS
    'Probabilidad de ser hembra en octavos (0 = siempre macho, 8 = siempre hembra); -1 = sin género.';
CREATE INDEX ON pokemon_species (evolution_chain_id);
CREATE INDEX ON pokemon_species (evolves_from_species_id);

CREATE TABLE pokemon_species_names (
    species_id   integer NOT NULL REFERENCES pokemon_species,
    language_id  integer NOT NULL REFERENCES languages,
    name         text    NOT NULL,
    genus        text,   -- "Pokémon Ratón"
    PRIMARY KEY (species_id, language_id)
);

CREATE TABLE pokemon (
    id               integer  PRIMARY KEY,
    identifier       text     NOT NULL UNIQUE,
    species_id       integer  NOT NULL REFERENCES pokemon_species,
    height_dm        smallint NOT NULL CHECK (height_dm > 0),
    weight_hg        integer  NOT NULL CHECK (weight_hg >= 0),  -- 0 en eternatus-eternamax
    base_experience  smallint,
    sort_order       integer,  -- vacío en algunas formas recientes
    is_default       boolean  NOT NULL
);
CREATE INDEX ON pokemon (species_id);
-- Cada especie tiene exactamente una variedad por defecto.
CREATE UNIQUE INDEX pokemon_one_default_per_species ON pokemon (species_id) WHERE is_default;

CREATE TABLE pokemon_types (
    pokemon_id  integer  NOT NULL REFERENCES pokemon,
    type_id     integer  NOT NULL REFERENCES types,
    slot        smallint NOT NULL CHECK (slot IN (1, 2)),
    PRIMARY KEY (pokemon_id, slot),
    UNIQUE (pokemon_id, type_id)
);
CREATE INDEX ON pokemon_types (type_id);

CREATE TABLE pokemon_stats (
    pokemon_id  integer  NOT NULL REFERENCES pokemon,
    stat_id     integer  NOT NULL REFERENCES stats,
    base_stat   smallint NOT NULL CHECK (base_stat > 0),
    effort      smallint NOT NULL CHECK (effort BETWEEN 0 AND 3),  -- EV que otorga al ser derrotado
    PRIMARY KEY (pokemon_id, stat_id)
);

-- ===================================================================== Habilidades

CREATE TABLE abilities (
    id              integer PRIMARY KEY,
    identifier      text    NOT NULL UNIQUE,
    generation_id   integer NOT NULL REFERENCES generations,
    is_main_series  boolean NOT NULL
);

CREATE TABLE ability_names (
    ability_id   integer NOT NULL REFERENCES abilities,
    language_id  integer NOT NULL REFERENCES languages,
    name         text    NOT NULL,
    PRIMARY KEY (ability_id, language_id)
);

CREATE TABLE pokemon_abilities (
    pokemon_id  integer  NOT NULL REFERENCES pokemon,
    ability_id  integer  NOT NULL REFERENCES abilities,
    is_hidden   boolean  NOT NULL,
    slot        smallint NOT NULL CHECK (slot BETWEEN 1 AND 3),
    PRIMARY KEY (pokemon_id, slot),
    UNIQUE (pokemon_id, ability_id)
);
CREATE INDEX ON pokemon_abilities (ability_id);

-- ===================================================================== Movimientos

CREATE TABLE moves (
    id               integer  PRIMARY KEY,
    identifier       text     NOT NULL UNIQUE,
    generation_id    integer  NOT NULL REFERENCES generations,
    type_id          integer  NOT NULL REFERENCES types,
    -- power/accuracy: la ingesta normaliza los 0 de la fuente a NULL (ver ingestion/tables.py)
    power            smallint CHECK (power > 0),        -- NULL = estado o potencia variable
    pp               smallint CHECK (pp > 0),           -- NULL en movimientos Z / Dinamax
    accuracy         smallint CHECK (accuracy BETWEEN 1 AND 100),  -- NULL = nunca falla
    priority         smallint NOT NULL CHECK (priority BETWEEN -7 AND 5),
    target_id        integer  NOT NULL REFERENCES move_targets,
    damage_class_id  integer  NOT NULL REFERENCES move_damage_classes,
    effect_id        integer,  -- FK a move_effects en P6.1b (textos de efecto)
    effect_chance    smallint CHECK (effect_chance BETWEEN 1 AND 100)
);
CREATE INDEX ON moves (type_id);

CREATE TABLE move_names (
    move_id      integer NOT NULL REFERENCES moves,
    language_id  integer NOT NULL REFERENCES languages,
    name         text    NOT NULL,
    PRIMARY KEY (move_id, language_id)
);

-- Qué movimientos aprende cada Pokémon, en qué juegos y cómo. Es la tabla grande (~640 mil filas).
-- Un mismo movimiento puede aprenderse a más de un nivel, por eso level forma parte de la clave.
CREATE TABLE pokemon_moves (
    pokemon_id        integer  NOT NULL REFERENCES pokemon,
    version_group_id  integer  NOT NULL REFERENCES version_groups,
    move_id           integer  NOT NULL REFERENCES moves,
    learn_method_id   integer  NOT NULL REFERENCES move_learn_methods,
    level             smallint NOT NULL CHECK (level >= 0),  -- 0 = no aplica (huevo, MT, tutor)
    sort_order        smallint,
    mastery           smallint,  -- nivel de maestría (solo Leyendas: Arceus)
    PRIMARY KEY (pokemon_id, version_group_id, move_id, learn_method_id, level)
);
-- La PK sirve para "movimientos de un Pokémon"; este índice, para "quién aprende este movimiento".
CREATE INDEX ON pokemon_moves (move_id, version_group_id);

-- ===================================================================== Búsqueda (P6.2)

-- Índices GIN de trigramas: sirven tanto para ILIKE '%texto%' como para similitud (operador %).
CREATE INDEX species_names_trgm ON pokemon_species_names USING gin (name gin_trgm_ops);
CREATE INDEX pokemon_identifier_trgm ON pokemon USING gin (identifier gin_trgm_ops);
CREATE INDEX move_names_trgm ON move_names USING gin (name gin_trgm_ops);
CREATE INDEX moves_identifier_trgm ON moves USING gin (identifier gin_trgm_ops);
CREATE INDEX ability_names_trgm ON ability_names USING gin (name gin_trgm_ops);

-- Términos por los que se puede encontrar un Pokémon: nombre de la especie en español e inglés
-- y su identificador (que distingue formas: charizard-mega-x).
CREATE VIEW v_pokemon_search_terms AS
SELECT p.id AS pokemon_id, n.name AS term
FROM pokemon p
JOIN pokemon_species_names n ON n.species_id = p.species_id
JOIN languages l ON l.id = n.language_id AND l.identifier IN ('es', 'en')
UNION ALL
SELECT id, identifier FROM pokemon;

-- ===================================================================== Trazabilidad de cargas

CREATE TABLE load_log (
    id           bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pokeapi_ref  text        NOT NULL,
    loaded_at    timestamptz NOT NULL DEFAULT now(),
    row_counts   jsonb       NOT NULL,
    duration_s   numeric(8, 2) NOT NULL
);

-- ===================================================================== Vistas

-- Ficha resumida: una fila por Pokémon con nombres, tipos y stats en columnas.
-- Base para la API (P6.2) y para revisar los datos a simple vista.
CREATE VIEW v_pokemon_summary AS
SELECT
    p.id,
    p.identifier,
    p.species_id,
    p.is_default,
    sn_es.name                                         AS name_es,
    sn_en.name                                         AS name_en,
    t1.identifier                                      AS type_1,
    t2.identifier                                      AS type_2,
    max(ps.base_stat) FILTER (WHERE s.identifier = 'hp')              AS hp,
    max(ps.base_stat) FILTER (WHERE s.identifier = 'attack')          AS attack,
    max(ps.base_stat) FILTER (WHERE s.identifier = 'defense')         AS defense,
    max(ps.base_stat) FILTER (WHERE s.identifier = 'special-attack')  AS sp_attack,
    max(ps.base_stat) FILTER (WHERE s.identifier = 'special-defense') AS sp_defense,
    max(ps.base_stat) FILTER (WHERE s.identifier = 'speed')           AS speed,
    sum(ps.base_stat)                                  AS base_total
FROM pokemon p
JOIN pokemon_stats ps ON ps.pokemon_id = p.id
JOIN stats s          ON s.id = ps.stat_id
JOIN pokemon_types pt1 ON pt1.pokemon_id = p.id AND pt1.slot = 1
JOIN types t1          ON t1.id = pt1.type_id
LEFT JOIN pokemon_types pt2 ON pt2.pokemon_id = p.id AND pt2.slot = 2
LEFT JOIN types t2          ON t2.id = pt2.type_id
LEFT JOIN pokemon_species_names sn_es
       ON sn_es.species_id = p.species_id
      AND sn_es.language_id = (SELECT id FROM languages WHERE identifier = 'es')
LEFT JOIN pokemon_species_names sn_en
       ON sn_en.species_id = p.species_id
      AND sn_en.language_id = (SELECT id FROM languages WHERE identifier = 'en')
GROUP BY p.id, sn_es.name, sn_en.name, t1.identifier, t2.identifier;
