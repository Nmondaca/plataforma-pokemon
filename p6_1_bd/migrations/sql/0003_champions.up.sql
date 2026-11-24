-- Lista de Champions: Pokédex y grupo de versiones 'champions' (buscados por identifier).

-- Pokémon con los que se puede jugar: las formas por defecto y las megas de las especies de la
-- Pokédex, más cualquier otra forma que tenga movimientos propios en Champions.
CREATE VIEW v_champions_pokemon AS
WITH dex AS (
    SELECT DISTINCT dn.species_id
    FROM pokemon_dex_numbers dn
    JOIN pokedexes d ON d.id = dn.pokedex_id
    WHERE d.identifier = 'champions'
),
own AS (
    SELECT DISTINCT pm.pokemon_id
    FROM pokemon_moves pm
    JOIN version_groups vg ON vg.id = pm.version_group_id
    WHERE vg.identifier = 'champions'
),
base AS (
    SELECT p.id AS pokemon_id, p.identifier, p.species_id, p.is_default,
           COALESCE(f.is_mega, false) AS is_mega,
           COALESCE(f.is_battle_only, false) AS is_battle_only,
           (own.pokemon_id IS NOT NULL) AS has_own_learnset
    FROM pokemon p
    JOIN dex ON dex.species_id = p.species_id
    LEFT JOIN pokemon_forms f ON f.pokemon_id = p.id AND f.is_default
    LEFT JOIN own ON own.pokemon_id = p.id
)
SELECT * FROM base WHERE is_default OR is_mega OR has_own_learnset;

-- Movimientos de cada Pokémon: los propios en Champions o, si no tiene, los de la forma por
-- defecto de su especie (las megas heredan los de su especie).
CREATE VIEW v_champions_learnset AS
WITH own AS (
    SELECT DISTINCT pm.pokemon_id, pm.move_id, pm.learn_method_id, pm.level
    FROM pokemon_moves pm
    JOIN version_groups vg ON vg.id = pm.version_group_id
    WHERE vg.identifier = 'champions'
)
SELECT r.pokemon_id, o.move_id, o.learn_method_id, o.level
FROM v_champions_pokemon r
JOIN own o ON o.pokemon_id = r.pokemon_id
UNION
SELECT r.pokemon_id, o.move_id, o.learn_method_id, o.level
FROM v_champions_pokemon r
JOIN pokemon base ON base.species_id = r.species_id AND base.is_default
JOIN own o ON o.pokemon_id = base.id
WHERE NOT r.has_own_learnset;

CREATE VIEW v_champions_moves AS
SELECT DISTINCT move_id FROM v_champions_learnset;
