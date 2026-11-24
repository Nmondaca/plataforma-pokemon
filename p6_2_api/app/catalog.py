"""Catálogo de tipos y tabla de efectividades, cargado una vez en memoria al iniciar la API.

Son datos estáticos (18 tipos, 324 combinaciones) que casi todos los endpoints necesitan:
tenerlos en memoria evita repetir joins y permite calcular debilidades en Python.
Si se recarga la base (P6.1), basta con reiniciar la API.
"""

from dataclasses import dataclass, field
from math import prod

import psycopg

PLAYABLE_TYPE_MAX_ID = 18  # 19 = stellar, 10001 = unknown, 10002 = shadow


@dataclass(frozen=True)
class TypeInfo:
    id: int
    identifier: str
    names: dict[str, str] = field(default_factory=dict)

    def name(self, lang: str) -> str:
        return self.names.get(lang) or self.names.get("en") or self.identifier

    def ref(self, lang: str) -> dict:
        return {"id": self.id, "identifier": self.identifier, "name": self.name(lang)}


@dataclass
class Catalog:
    types: dict[int, TypeInfo]
    efficacy: dict[tuple[int, int], int]  # (atacante, defensor) -> factor en % (0/50/100/200)

    @classmethod
    def load(cls, conn: psycopg.Connection) -> "Catalog":
        types = {
            r["id"]: TypeInfo(r["id"], r["identifier"], r["names"] or {})
            for r in conn.execute("""
                SELECT t.id, t.identifier,
                       jsonb_object_agg(l.identifier, n.name)
                           FILTER (WHERE l.identifier IN ('es', 'en')) AS names
                FROM types t
                LEFT JOIN type_names n ON n.type_id = t.id
                LEFT JOIN languages l ON l.id = n.language_id
                GROUP BY t.id
                ORDER BY t.id  -- orden estable para los clientes (normal, lucha, volador...)
            """)
        }
        efficacy = {
            (r["damage_type_id"], r["target_type_id"]): r["damage_factor"]
            for r in conn.execute("SELECT * FROM type_efficacy")
        }
        return cls(types, efficacy)

    @property
    def playable_types(self) -> list[TypeInfo]:
        return [t for t in self.types.values() if t.id <= PLAYABLE_TYPE_MAX_ID]

    def by_identifier(self, identifier: str) -> TypeInfo | None:
        return next((t for t in self.types.values() if t.identifier == identifier), None)

    def multiplier(self, attacking_id: int, defending_ids: list[int]) -> float:
        """Multiplicador de un ataque contra un Pokémon de 1 o 2 tipos (p. ej. 4.0, 0.25, 0)."""
        return prod(self.efficacy.get((attacking_id, d), 100) / 100 for d in defending_ids)

    def defensive_matchups(self, defending_ids: list[int], lang: str) -> list[dict]:
        """Multiplicador que recibe la combinación de tipos frente a cada tipo atacante,
        ordenado de más dañino a menos."""
        rows = [
            {"type": t.ref(lang), "multiplier": self.multiplier(t.id, defending_ids)}
            for t in self.playable_types
        ]
        return sorted(rows, key=lambda r: (-r["multiplier"], r["type"]["id"]))
