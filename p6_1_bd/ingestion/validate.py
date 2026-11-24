"""Validaciones de la base ya cargada.

Las FK, PK y CHECK del esquema cubren la integridad básica. Aquí van las reglas que no se pueden
expresar como restricción de una tabla, más algunos hechos conocidos del juego que sirven de
prueba de humo (si fallan, la carga mezcló columnas o ids).

Cada chequeo es una consulta que devuelve las filas que lo INCUMPLEN: vacío = OK.
Los de WARNINGS señalan vacíos de la fuente que se toleran (se informan, pero no fallan).

Uso: python -m ingestion.validate   (sale con código 1 si algún chequeo de CHECKS falla)
"""

import sys

import psycopg

from ingestion.config import conninfo

CHECKS: dict[str, str] = {
    "cada Pokémon tiene las 6 stats base": """
        SELECT p.identifier, count(ps.stat_id) AS n
        FROM pokemon p LEFT JOIN pokemon_stats ps ON ps.pokemon_id = p.id
        GROUP BY p.identifier HAVING count(ps.stat_id) <> 6
    """,
    "cada Pokémon tiene tipo en el slot 1": """
        SELECT p.identifier FROM pokemon p
        WHERE NOT EXISTS (SELECT 1 FROM pokemon_types pt
                          WHERE pt.pokemon_id = p.id AND pt.slot = 1)
    """,
    "cada especie tiene una variedad por defecto": """
        SELECT s.identifier FROM pokemon_species s
        WHERE NOT EXISTS (SELECT 1 FROM pokemon p WHERE p.species_id = s.id AND p.is_default)
    """,
    "una evolución comparte cadena evolutiva con su preevolución": """
        SELECT s.identifier FROM pokemon_species s
        JOIN pokemon_species pre ON pre.id = s.evolves_from_species_id
        WHERE pre.evolution_chain_id <> s.evolution_chain_id
    """,
    "tabla de tipos completa (18 x 18)": """
        SELECT a.identifier, b.identifier FROM types a CROSS JOIN types b
        WHERE a.id <= 18 AND b.id <= 18
          AND NOT EXISTS (SELECT 1 FROM type_efficacy e
                          WHERE e.damage_type_id = a.id AND e.target_type_id = b.id)
    """,
    "la vista resumen tiene una fila por Pokémon": """
        SELECT (SELECT count(*) FROM pokemon) AS pokemon,
               (SELECT count(*) FROM v_pokemon_summary) AS vista
        WHERE (SELECT count(*) FROM pokemon) <> (SELECT count(*) FROM v_pokemon_summary)
    """,
    # --- Hechos conocidos (prueba de humo) ---
    "Pikachu: velocidad base 90, total 320": """
        SELECT speed, base_total FROM v_pokemon_summary
        WHERE identifier = 'pikachu' AND (speed, base_total) <> (90, 320)
    """,
    "Charizard: fuego/volador": """
        SELECT type_1, type_2 FROM v_pokemon_summary
        WHERE identifier = 'charizard' AND (type_1, type_2) <> ('fire', 'flying')
    """,
    "Eficacias: fuego→planta x2, tierra→volador x0, normal→fantasma x0": """
        SELECT a.identifier, b.identifier, e.damage_factor
        FROM type_efficacy e
        JOIN types a ON a.id = e.damage_type_id JOIN types b ON b.id = e.target_type_id
        WHERE (a.identifier, b.identifier, e.damage_factor) IN
              (('fire','grass',200), ('ground','flying',0), ('normal','ghost',0)) IS NOT TRUE
          AND (a.identifier, b.identifier) IN
              (('fire','grass'), ('ground','flying'), ('normal','ghost'))
    """,
    "Garchomp aprende Terremoto en Escarlata/Púrpura": """
        SELECT 'falta' WHERE NOT EXISTS (
            SELECT 1 FROM pokemon_moves pm
            JOIN pokemon p ON p.id = pm.pokemon_id
            JOIN moves m ON m.id = pm.move_id
            JOIN version_groups vg ON vg.id = pm.version_group_id
            WHERE p.identifier = 'garchomp' AND m.identifier = 'earthquake'
              AND vg.identifier = 'scarlet-violet')
    """,
    "25 naturalezas, 5 neutras": """
        SELECT count(*), count(*) FILTER (WHERE decreased_stat_id = increased_stat_id)
        FROM natures
        HAVING (count(*), count(*) FILTER (WHERE decreased_stat_id = increased_stat_id))
               <> (25, 5)
    """,
    "Firme (adamant): sube ataque, baja ataque especial": """
        SELECT 'falta' WHERE NOT EXISTS (
            SELECT 1 FROM natures n
            JOIN stats up ON up.id = n.increased_stat_id
            JOIN stats down ON down.id = n.decreased_stat_id
            WHERE n.identifier = 'adamant'
              AND up.identifier = 'attack' AND down.identifier = 'special-attack')
    """,
    "toda Mega tiene nombre de forma en es o en": """
        SELECT f.identifier FROM pokemon_forms f
        WHERE f.is_mega AND NOT EXISTS (
            SELECT 1 FROM pokemon_form_names n
            WHERE n.form_id = f.id AND n.language_id IN (7, 9)
              AND coalesce(n.form_name, n.pokemon_name) IS NOT NULL)
    """,
    "Mega-Charizard X se llama así en español": """
        SELECT 'falta' WHERE NOT EXISTS (
            SELECT 1 FROM pokemon_form_names n
            JOIN pokemon_forms f ON f.id = n.form_id
            WHERE f.identifier = 'charizard-mega-x' AND n.language_id = 7
              AND n.form_name = 'Mega-Charizard X')
    """,
    "showdown_id no vacío": """
        SELECT 'pokemon', identifier FROM pokemon WHERE showdown_id = ''
        UNION ALL SELECT 'moves', identifier FROM moves WHERE showdown_id = ''
        UNION ALL SELECT 'abilities', identifier FROM abilities WHERE showdown_id = ''
        UNION ALL SELECT 'items', identifier FROM items WHERE showdown_id = ''
        UNION ALL SELECT 'natures', identifier FROM natures WHERE showdown_id = ''
    """,
    "ningún miembro de un equipo es una forma solo de combate": """
        SELECT m.team_id, m.slot, p.identifier
        FROM teams.member m
        JOIN pokemon p ON p.id = m.pokemon_id
        JOIN pokemon_forms f ON f.pokemon_id = p.id AND f.is_default
        WHERE f.is_battle_only
        ORDER BY 1, 2
    """,
    "todo Pokémon con movimientos en champions está en la Pokédex champions": """
        SELECT DISTINCT p.identifier
        FROM pokemon_moves pm
        JOIN version_groups vg ON vg.id = pm.version_group_id AND vg.identifier = 'champions'
        JOIN pokemon p ON p.id = pm.pokemon_id
        WHERE NOT EXISTS (
            SELECT 1 FROM pokemon_dex_numbers dn
            JOIN pokedexes d ON d.id = dn.pokedex_id AND d.identifier = 'champions'
            WHERE dn.species_id = p.species_id)
        ORDER BY 1
    """,
}

# Vacíos conocidos de la fuente: contenido reciente (p. ej. habilidades de megas nuevas) que
# PokéAPI aún no traduce. Los clientes deben caer al nombre en inglés.
WARNINGS: dict[str, str] = {
    "toda especie, movimiento, tipo y habilidad tiene nombre en español": """
        SELECT 'species', identifier FROM pokemon_species x
         WHERE NOT EXISTS (SELECT 1 FROM pokemon_species_names n
                           WHERE n.species_id = x.id AND n.language_id = 7)
        UNION ALL
        SELECT 'move', identifier FROM moves x
         WHERE x.id < 10000 AND NOT EXISTS (SELECT 1 FROM move_names n
                           WHERE n.move_id = x.id AND n.language_id = 7)
        UNION ALL
        SELECT 'type', identifier FROM types x
         WHERE x.id <= 18 AND NOT EXISTS (SELECT 1 FROM type_names n
                           WHERE n.type_id = x.id AND n.language_id = 7)
        UNION ALL
        SELECT 'ability', identifier FROM abilities x
         WHERE x.is_main_series AND NOT EXISTS (SELECT 1 FROM ability_names n
                           WHERE n.ability_id = x.id AND n.language_id = 7)
    """,
    "showdown_id repetido dentro de una tabla": """
        SELECT t, showdown_id, string_agg(identifier, ', ' ORDER BY identifier)
        FROM (
            SELECT 'pokemon' AS t, showdown_id, identifier FROM pokemon
            UNION ALL SELECT 'moves', showdown_id, identifier FROM moves
            UNION ALL SELECT 'abilities', showdown_id, identifier FROM abilities
            UNION ALL SELECT 'items', showdown_id, identifier FROM items
            UNION ALL SELECT 'natures', showdown_id, identifier FROM natures
        ) x
        GROUP BY t, showdown_id HAVING count(*) > 1
    """,
    "especies de la Pokédex champions sin movimientos (ni propios ni heredados)": """
        SELECT DISTINCT s.identifier
        FROM pokemon_dex_numbers dn
        JOIN pokedexes d ON d.id = dn.pokedex_id AND d.identifier = 'champions'
        JOIN pokemon_species s ON s.id = dn.species_id
        WHERE NOT EXISTS (
            SELECT 1 FROM v_champions_pokemon r
            JOIN v_champions_learnset l ON l.pokemon_id = r.pokemon_id
            WHERE r.species_id = s.id)
        ORDER BY 1
    """,
}


def run_checks(
    conn: psycopg.Connection, checks: dict[str, str] = CHECKS
) -> dict[str, list[tuple]]:
    """Devuelve {chequeo: filas que lo incumplen}."""
    return {name: conn.execute(query).fetchall() for name, query in checks.items()}


def _report(results: dict[str, list[tuple]], fail_label: str) -> int:
    failed = 0
    for name, bad_rows in results.items():
        print(f"[{'OK  ' if not bad_rows else fail_label}] {name}")
        if bad_rows:
            failed += 1
            for row in bad_rows[:5]:
                print(f"         {row}")
            if len(bad_rows) > 5:
                print(f"         ... y {len(bad_rows) - 5} más")
    return failed


def main() -> int:
    with psycopg.connect(conninfo()) as conn:
        errors = _report(run_checks(conn), "FAIL")
        warnings = _report(run_checks(conn, WARNINGS), "WARN")
    print(f"\n{len(CHECKS) - errors}/{len(CHECKS)} chequeos OK, {warnings} advertencia(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
