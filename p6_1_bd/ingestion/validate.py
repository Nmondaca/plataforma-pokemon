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
