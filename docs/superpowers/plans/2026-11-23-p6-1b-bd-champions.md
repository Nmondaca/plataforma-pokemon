# P6.1b: base lista para Champions — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migraciones con Alembic, catálogo nuevo (naturalezas, objetos, formas, descripciones), lista de Champions, identificadores de Showdown y tablas de equipos que sobreviven a la recarga; más el arreglo del "atrás" en Android.

**Architecture:** Alembic con migraciones en SQL explícito (archivos `.sql` ejecutados por cada revisión). La ingesta existente (`ingestion/tables.py` + `load.py`) se extiende con filtro de filas por idioma y limpieza de texto; la recarga pasa de `TRUNCATE` a `DELETE` en orden inverso con las FK de `teams` diferidas. La lista de Champions son vistas.

**Tech Stack:** Python 3.12, uv, psycopg 3, Alembic (+ SQLAlchemy como dependencia de Alembic, sin modelos ORM), PostgreSQL 18 (Docker, puerto 5434), pytest. Android: Kotlin + Navigation Compose.

**Spec:** [docs/superpowers/specs/2026-11-23-p6-1b-bd-champions-design.md](../specs/2026-11-23-p6-1b-bd-champions-design.md)

## Global Constraints

- Todo comando Python se corre desde `p6_1_bd/` con `uv run ...`.
- Postgres 18-alpine en `localhost:5434`, credenciales desde `../.env` (`PGUSER/PGPASSWORD/PGDATABASE`, por defecto `pokedex`). Ordenar nombres con `COLLATE "es-x-icu"`.
- Se conservan los id de PokéAPI; `identifier` en inglés; textos por idioma con `language_id` (es = 7, en = 9); `order` → `sort_order`.
- Tablas de texto nuevas: solo `language_id IN (7, 9)`.
- CSV del commit fijado `POKEAPI_REF` (ya en `.env`); `download.py` baja automáticamente todo CSV nombrado en `TABLES`.
- Sin datos de mecánica (efectos numéricos, `move_meta`, banderas). Sin cambios en `p6_2_api`, `p6_3_web`, `p6_4_desktop` ni el snapshot.
- La suite de `p6_2_api` (`cd ../p6_2_api && uv run pytest`) debe pasar sin cambios al final.
- Consola cp1252: sin caracteres no ASCII en `print`, o correr con `PYTHONIOENCODING=utf-8`.
- Ruff (`uv run ruff check .`) limpio, línea ≤ 100.
- Tests que borran/recargan/inyectan datos: solo en base desechable (fixture `scratch_db`), nunca en `pokedex`.
- Commits terminan con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Requiere Docker Desktop encendido para los tests `db`.

**Desviación menor del spec (decisión del plan):** en vez de una sola migración 0002 se hacen tres (0002 catálogo, 0003 vistas Champions, 0004 equipos), una por tarea; el resultado en `head` es el mismo.

## Review Focus

1. **Base ya cargada con el `schema.sql` viejo** (la del usuario): correr `ingestion.load` o `alembic upgrade head` sin `stamp` debe dar un mensaje claro ("ejecuta `alembic stamp 0001`"), no un error críptico de "relation already exists". → test en Tarea 1.
2. **Texto de los juegos con saltos de línea, `\f` y guiones blandos** (`­`): debe quedar en una línea limpia. → test en Tarea 2.
3. **Recargar dos veces seguidas con equipos guardados**: ambas cargas terminan bien y el equipo queda intacto. → test en Tarea 4.
4. **`--reset-schema` sin terminal interactiva (stdin no es tty) y con equipos**: aborta sin borrar nada salvo `--yes`. → test en Tarea 4.
5. **Cambiar (UPDATE) un miembro a una forma solo de combate**: rechazado igual que en INSERT. → test en Tarea 4.

---

## File Structure

```
p6_1_bd/
  alembic.ini                         (nuevo) script_location = migrations
  migrations/
    env.py                            (nuevo) online only; url desde config.sqlalchemy_url()
    script.py.mako                    (nuevo, el de `alembic init`)
    sql/0001_base.up.sql              (git mv de db/schema.sql, sin cambios de contenido)
    sql/0002_catalogo.{up,down}.sql   (nuevo)
    sql/0003_champions.{up,down}.sql  (nuevo)
    sql/0004_equipos.{up,down}.sql    (nuevo)
    versions/0001_base.py ... 0004_equipos.py
  ingestion/
    config.py      conninfo(dbname=None), sqlalchemy_url(dbname=None); se quita SCHEMA_FILE
    schema.py      (nuevo) helpers de Alembic usados por load y tests
    tables.py      TableSpec.keep, lang_in(), to_clean_text(), tablas nuevas
    load.py        filtro de filas, DELETE + SET CONSTRAINTS, reset vía Alembic con confirmación
    validate.py    chequeos nuevos
  tests/
    conftest.py    (nuevo) fixtures scratch_db, loaded_scratch_db
    test_migrations.py, test_reload_teams.py (nuevos); test_tables.py, test_db.py (amplían)
  docs/modelo_datos.md
../docker-compose.yaml   se quita el montaje de schema.sql en initdb
../PLAN.md
../p6_5_android/app/src/main/java/cl/p6/pokedex/MainActivity.kt
```

---

### Task 1: Alembic con el esquema actual como base

**Files:**
- Create: `p6_1_bd/alembic.ini`, `p6_1_bd/migrations/env.py`, `p6_1_bd/migrations/script.py.mako`, `p6_1_bd/migrations/versions/0001_base.py`, `p6_1_bd/ingestion/schema.py`, `p6_1_bd/tests/conftest.py`, `p6_1_bd/tests/test_migrations.py`
- Move: `p6_1_bd/db/schema.sql` → `p6_1_bd/migrations/sql/0001_base.up.sql` (`git mv`; actualizar el comentario de cabecera que dice "Los cambios de esquema posteriores (P6.1b) se harán con migraciones" por "Migración 0001 (base). Cambios posteriores: migrations/versions/").
- Modify: `p6_1_bd/ingestion/config.py`, `p6_1_bd/ingestion/load.py`, `p6_1_bd/pyproject.toml`, `docker-compose.yaml` (raíz)

**Interfaces:**
- Produces (`ingestion/config.py`):
  - `conninfo(dbname: str | None = None) -> str` (dbname por defecto `PGDATABASE`).
  - `sqlalchemy_url(dbname: str | None = None) -> str` → `postgresql+psycopg://user:pass@host:port/db`.
- Produces (`ingestion/schema.py`):
  - `MIGRATIONS_DIR: Path` (= `ROOT / "migrations"`).
  - `alembic_config(dbname: str | None = None) -> alembic.config.Config` (script_location y `sqlalchemy.url` fijados por código).
  - `upgrade(dbname: str | None = None, revision: str = "head") -> None`, `downgrade(dbname: str | None, revision: str) -> None`.
  - `head_revision() -> str`; `current_revision(conn: psycopg.Connection) -> str | None` (None si no existe `alembic_version`).
  - `ensure_at_head(conn: psycopg.Connection) -> None`: lanza `SchemaNotReady(RuntimeError)` con mensaje en español. Si no hay `alembic_version` pero existe la tabla `pokemon` → el mensaje indica `uv run alembic stamp 0001` y luego `uv run alembic upgrade head`; si hay versión distinta de head → indica `uv run alembic upgrade head`.
  - `run_sql_file(name: str) -> None`: para usar dentro de una revisión; lee `migrations/sql/<name>` y lo ejecuta con `op.get_bind().connection.driver_connection.execute(text)` (psycopg sin parámetros, para que `%` y `:` del SQL no se interpreten).
- Produces (`tests/conftest.py`):
  - fixture de sesión `scratch_db -> str`: conecta a la base principal en autocommit, `CREATE DATABASE p6_test_<uuid8>`, hace `yield` del nombre y al final `DROP DATABASE ... WITH (FORCE)`. Hace `pytest.skip` si Postgres no responde (timeout 3 s).
- Revisiones: ids `"0001"`, `"0002"`, ... (`revision = "0001"`, `down_revision = None`). Cada revisión `upgrade()` = `run_sql_file("000N_x.up.sql")`, `downgrade()` = `run_sql_file("000N_x.down.sql")`. 0001 `downgrade()` = `DROP SCHEMA public CASCADE; CREATE SCHEMA public;`.

- [ ] **Step 1: Agregar dependencia** `uv add alembic` (en `p6_1_bd/`). Esperado: `pyproject.toml` y `uv.lock` actualizados.

- [ ] **Step 2: Escribir los tests que fallan** en `tests/test_migrations.py` (marcados `pytestmark = pytest.mark.db`):

```python
def test_upgrade_from_empty_reaches_head(scratch_db):
    upgrade(scratch_db)
    with psycopg.connect(conninfo(scratch_db)) as conn:
        assert current_revision(conn) == head_revision()
        assert conn.execute("SELECT to_regclass('public.pokemon')").fetchone()[0] is not None
        ensure_at_head(conn)  # no lanza

def test_ensure_at_head_explains_stamp_for_legacy_db(scratch_db):
    downgrade(scratch_db, "base")
    with psycopg.connect(conninfo(scratch_db), autocommit=True) as conn:
        conn.execute((MIGRATIONS_DIR / "sql" / "0001_base.up.sql").read_text(encoding="utf-8"))
        with pytest.raises(SchemaNotReady, match="alembic stamp 0001"):
            ensure_at_head(conn)
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    upgrade(scratch_db)  # deja la base desechable en head para los siguientes tests
```

- [ ] **Step 3: Correr y ver que fallan**: `uv run pytest tests/test_migrations.py -v` → FAIL por `ImportError` (`ingestion.schema` no existe).

- [ ] **Step 4: Implementar** config, `schema.py`, `alembic.ini`, `env.py` (solo modo online; `connectable = create_engine(config.get_main_option("sqlalchemy.url"))`; `context.configure(connection=..., target_metadata=None)`; si `alembic.ini` se usa desde la CLI sin url, `env.py` toma `sqlalchemy_url()`), `0001_base.py` y el `git mv`.

- [ ] **Step 5: Correr y ver que pasan**: `uv run pytest tests/test_migrations.py -v` → 2 passed.

- [ ] **Step 6: `load.py` usa Alembic.** `load_all` llama `ensure_at_head(conn)` antes de cargar. `reset_schema(conn)` pasa a `DROP SCHEMA public CASCADE; CREATE SCHEMA public` (commit) y luego `upgrade()` (la confirmación con equipos llega en la Tarea 4). Se elimina `SCHEMA_FILE` de config y su uso.

- [ ] **Step 7: `docker-compose.yaml`**: quitar el volumen `./p6_1_bd/db/schema.sql:/docker-entrypoint-initdb.d/01_schema.sql:ro` y actualizar el comentario de cabecera: base nueva → `uv run alembic upgrade head` y luego `ingestion.download` + `ingestion.load`.

- [ ] **Step 8: Suite completa**: `uv run pytest -v && uv run ruff check .` → todo pasa (los tests `db` existentes siguen contra `pokedex`, que aún no está estampada: esos tests no llaman a `load`).

- [ ] **Step 9: Commit** `git add -A p6_1_bd docker-compose.yaml && git commit -m "P6.1b: Alembic con el esquema actual como migración base"`

---

### Task 2: Catálogo nuevo (migración 0002 + ingesta)

**Files:**
- Create: `p6_1_bd/migrations/sql/0002_catalogo.up.sql`, `0002_catalogo.down.sql`, `p6_1_bd/migrations/versions/0002_catalogo.py`
- Modify: `p6_1_bd/ingestion/tables.py`, `p6_1_bd/ingestion/load.py` (`read_rows`), `p6_1_bd/ingestion/validate.py`, `p6_1_bd/tests/test_tables.py`, `p6_1_bd/tests/test_migrations.py`

**Interfaces:**
- Consumes: `run_sql_file`, `upgrade`, `downgrade`, `scratch_db` (Tarea 1).
- Produces (`tables.py`):
  - `TableSpec.keep: Callable[[dict[str, str]], bool] | None = None` — `read_rows` omite las filas para las que devuelve False.
  - `lang_in(column: str = "local_language_id", ids: frozenset[str] = frozenset({"7", "9"})) -> Callable[[dict[str, str]], bool]`.
  - `to_clean_text(value: str) -> str | None`: `""` → None; quita `­`; reemplaza toda secuencia de espacios en blanco (incluye `\n`, `\f`, `\r`) por un espacio; `strip()`.
  - Constructor `TC(source, target=None) -> Col` con `to_clean_text`.
- Produces (tablas, todas en `public`; la columna generada en todas las del punto 6):
  1. `natures(id PK, identifier UNIQUE, decreased_stat_id → stats, increased_stat_id → stats)` ← `natures.csv`; `nature_names(nature_id, language_id, name, PK(nature_id, language_id))` ← `nature_names.csv` (es/en).
  2. `item_categories(id PK, identifier UNIQUE)` ← `item_categories.csv`; `items(id PK, identifier UNIQUE, category_id → item_categories)` ← `items.csv`; `item_names(item_id, language_id, name)` (es/en).
  3. `pokemon_forms(id PK, identifier UNIQUE, form_identifier NULL, pokemon_id → pokemon, is_default, is_battle_only, is_mega, form_order, sort_order)` ← `pokemon_forms.csv` (`order`→`sort_order`; se ignora `introduced_in_version_group_id`); `pokemon_form_names(form_id, language_id, form_name NULL, pokemon_name NULL)` (es/en). Índice parcial `UNIQUE (pokemon_id) WHERE is_default`.
  4. `pokedexes(id PK, identifier UNIQUE, is_main_series)` ← `pokedexes.csv`; `pokemon_dex_numbers(species_id → pokemon_species, pokedex_id → pokedexes, pokedex_number, PK(species_id, pokedex_id))`.
  5. Descripciones (texto limpio con `TC`):
     - `item_flavor_text(item_id → items, version_group_id → version_groups, language_id, flavor_text)`, `move_flavor_text(move_id → moves, ...)`, `ability_flavor_text(ability_id → abilities, ...)` ← `*_flavor_text.csv`, filtro `lang_in("language_id")`. PK `(x_id, version_group_id, language_id)`.
     - `item_prose(item_id, language_id, short_effect)`, `ability_prose(ability_id, ...)`, `move_effect_prose(effect_id, language_id, short_effect)` (sin FK a moves: `moves.effect_id` no es FK hoy) ← `*_prose.csv`, filtro `lang_in()` (en la práctica solo en = 9).
     - Vistas `v_item_description(item_id, language_id, description)`, `v_move_description`, `v_ability_description`: es = flavor text del version group de mayor `sort_order` con texto en es; en = `short_effect` de prose si existe, si no el flavor text en más reciente. (Para movimientos, la prose se une por `moves.effect_id`.)
  6. `showdown_id text GENERATED ALWAYS AS (regexp_replace(identifier, '[^a-z0-9]', '', 'g')) STORED` en `pokemon`, `moves`, `abilities`, `items`, `natures` (en 0002 vía `ALTER TABLE ... ADD COLUMN` para las existentes) + índice no único en cada una.
- Orden en `TABLES`: `natures` y `nature_names` tras `stats`; `item_categories`, `items`, `item_names` tras `languages`; `pokemon_forms`, `pokemon_form_names` tras `pokemon`; `pokedexes`, `pokemon_dex_numbers` tras `pokemon_species`; flavor/prose al final.
- `0002_catalogo.down.sql`: elimina vistas, tablas y columnas `showdown_id` agregadas.

- [ ] **Step 1: Tests unitarios que fallan** en `tests/test_tables.py`:

```python
def test_clean_text_collapses_whitespace_and_soft_hyphens():
    assert to_clean_text("Sube el\nataque\f de un­Pokémon. ") == "Sube el ataque de unPokémon."
    assert to_clean_text("") is None

def test_lang_in_keeps_only_es_en():
    keep = lang_in("language_id")
    assert keep({"language_id": "7"}) and keep({"language_id": "9"})
    assert not keep({"language_id": "5"})

def test_read_rows_applies_keep(tmp_path):
    (tmp_path / "x.csv").write_text("id,local_language_id,name\n1,7,Uno\n1,5,Un\n", encoding="utf-8")
    spec = TableSpec("x", "x", (Col("id"), Col("local_language_id"), T("name")), keep=lang_in())
    assert list(read_rows(tmp_path / "x.csv", spec)) == [(1, 7, "Uno")]

def test_new_tables_declared_after_their_dependencies():
    order = [s.table for s in TABLES]
    for before, after in [("stats", "natures"), ("pokemon", "pokemon_forms"),
                          ("items", "item_flavor_text"), ("pokedexes", "pokemon_dex_numbers")]:
        assert order.index(before) < order.index(after)
```

Y en `tests/test_migrations.py`:

```python
def test_0002_down_and_up_again(scratch_db):
    upgrade(scratch_db, "head"); downgrade(scratch_db, "0001")
    with psycopg.connect(conninfo(scratch_db)) as conn:
        assert conn.execute("SELECT to_regclass('public.natures')").fetchone()[0] is None
    upgrade(scratch_db, "head")
```

- [ ] **Step 2: Correr y ver que fallan**: `uv run pytest tests/test_tables.py tests/test_migrations.py -v` → FAIL (`to_clean_text`, `lang_in` no existen).

- [ ] **Step 3: Implementar** helpers en `tables.py`, filtro en `read_rows`, SQL y revisión 0002, specs nuevas en `TABLES`.

- [ ] **Step 4: Correr y ver que pasan**: mismo comando → PASS.

- [ ] **Step 5: Chequeos en `validate.py`** (en `CHECKS`, devuelven filas que incumplen):
  - "25 naturalezas, 5 neutras" (`count(*) = 25` y `count(*) FILTER (WHERE decreased_stat_id = increased_stat_id) = 5`).
  - "Firme (adamant): sube ataque, baja ataque especial".
  - "toda Mega tiene nombre de forma en es o en" (`pokemon_form_names.form_name` o `pokemon_name` no nulo en 7 o 9).
  - "Mega-Charizard X se llama así en español" (`form_name = 'Mega-Charizard X'`, language 7, form `charizard-mega-x`).
  - "showdown_id no vacío" en las 5 tablas.
  - En `WARNINGS`: "showdown_id repetido dentro de una tabla" (lista tabla, showdown_id, identifiers).

- [ ] **Step 6: Verificar con datos reales en la base desechable**: agregar a `tests/conftest.py` la fixture de sesión `loaded_scratch_db(scratch_db) -> str` que hace `upgrade(scratch_db)` y `load_all` desde `RAW_DIR` (skip si falta `RAW_DIR` o algún CSV de `TABLES`), y en `tests/test_db.py` un test parametrizado que corre `CHECKS` contra `loaded_scratch_db` (los existentes contra `pokedex` se mantienen). Antes: `uv run python -m ingestion.download`. Correr `uv run pytest -v -m db` → PASS. Anotar en el commit las filas y la duración que imprime la carga.

- [ ] **Step 7: Commit** `git commit -m "P6.1b: naturalezas, objetos, formas, descripciones e ids de Showdown"`

---

### Task 3: Lista de Champions (migración 0003, vistas)

**Files:**
- Create: `p6_1_bd/migrations/sql/0003_champions.{up,down}.sql`, `p6_1_bd/migrations/versions/0003_champions.py`
- Modify: `p6_1_bd/ingestion/validate.py`, `p6_1_bd/tests/test_db.py`

**Interfaces:**
- Consumes: `pokemon_forms`, `pokedexes`, `pokemon_dex_numbers` (Tarea 2); `loaded_scratch_db`.
- Produces (vistas; Champions = pokedex `identifier = 'champions'` y version group `identifier = 'champions'`, buscados por identifier, no por id):
  - `v_champions_pokemon(pokemon_id, identifier, species_id, is_default, is_mega, is_battle_only, has_own_learnset)`: Pokémon de especies en la Pokédex champions que cumplen `is_default OR is_mega OR has_own_learnset`. `is_mega`/`is_battle_only` salen de la forma por defecto del Pokémon (`pokemon_forms.is_default`).
  - `v_champions_learnset(pokemon_id, move_id, learn_method_id, level)`: `DISTINCT` de las filas propias en champions; si el Pokémon no tiene, las del Pokémon por defecto de su especie.
  - `v_champions_moves(move_id)`: `DISTINCT move_id` de `v_champions_learnset`.

- [ ] **Step 1: Tests que fallan** en `tests/test_db.py` contra `loaded_scratch_db`:

```python
def test_champions_roster_includes_megas_and_inherits_moves(champions):
    ids = champions.roster_identifiers()  # helper local: SELECT identifier FROM v_champions_pokemon
    assert {"charizard", "charizard-mega-x", "garchomp-mega-z", "salamence"} <= ids
    assert champions.move_count("garchomp-mega-z") == champions.move_count("garchomp")
    assert champions.move_count("charizard-mega-x") > 0

def test_champions_roster_covers_all_dex_species(champions):
    assert champions.scalar("SELECT count(DISTINCT species_id) FROM v_champions_pokemon") == 231
```

(`champions` es una fixture local sobre `loaded_scratch_db` con esos tres métodos.)

- [ ] **Step 2: Correr y ver que fallan**: `uv run pytest tests/test_db.py -v -k champions` → FAIL (`v_champions_pokemon` no existe).

- [ ] **Step 3: Implementar** 0003 up/down.

- [ ] **Step 4: Correr y ver que pasan**: mismo comando → PASS.

- [ ] **Step 5: Validaciones**: en `CHECKS`, "todo Pokémon con movimientos en champions está en la Pokédex champions" (error). En `WARNINGS`, "especies de la Pokédex champions sin movimientos (ni propios ni heredados)" (hoy 23; se informan con identifier). `uv run pytest -v -m db` → PASS.

- [ ] **Step 6: Commit** `git commit -m "P6.1b: vistas de la lista de Champions"`

---

### Task 4: Equipos que sobreviven a la recarga (migración 0004)

**Files:**
- Create: `p6_1_bd/migrations/sql/0004_equipos.{up,down}.sql`, `p6_1_bd/migrations/versions/0004_equipos.py`, `p6_1_bd/tests/test_reload_teams.py`
- Modify: `p6_1_bd/ingestion/load.py`

**Interfaces:**
- Consumes: `natures`, `items`, `pokemon_forms` (Tarea 2); `upgrade`, `scratch_db`, `loaded_scratch_db`.
- Produces (esquema `teams`):
  - `teams.team(id bigint identity PK, name text NOT NULL, format text NOT NULL DEFAULT 'champions', notes text, created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now())`.
  - `teams.member(team_id → teams.team ON DELETE CASCADE, slot smallint CHECK 1–6, pokemon_id → pokemon, ability_id → abilities, item_id → items NULL, nature_id → natures, nickname text NULL, level smallint NOT NULL DEFAULT 50 CHECK 1–100, PK(team_id, slot))`.
  - `teams.member_move(team_id, slot, move_slot smallint CHECK 1–4, move_id → moves, PK(team_id, slot, move_slot), FK (team_id, slot) → member ON DELETE CASCADE)`.
  - `teams.member_stat(team_id, slot, stat_id → stats, points integer NOT NULL CHECK >= 0, PK(team_id, slot, stat_id), FK → member ON DELETE CASCADE)`.
  - **Toda FK de `teams` hacia el catálogo: `NO ACTION DEFERRABLE INITIALLY IMMEDIATE`.**
  - Trigger `teams.reject_battle_only()` `BEFORE INSERT OR UPDATE OF pokemon_id ON teams.member`: si la forma por defecto del Pokémon tiene `is_battle_only`, `RAISE EXCEPTION 'forma solo de combate: %', identifier USING ERRCODE = 'check_violation'`.
- Produces (`load.py`):
  - `load_all(conn, raw_dir=RAW_DIR)`: misma firma. Dentro de la transacción: `SET CONSTRAINTS ALL DEFERRED`, `DELETE FROM` cada tabla de `TABLES` en orden inverso, `COPY` en orden, `ANALYZE`, `load_log`. Nunca toca `teams`.
  - `reset_schema(conn, *, assume_yes: bool = False, confirm: Callable[[str], bool] = _ask) -> bool`: si existe `teams.team` con filas, arma el mensaje "Se borrarán N equipos guardados. ¿Continuar? [s/N]"; si `assume_yes` es False y (`sys.stdin` no es tty o `confirm` devuelve False) → no borra nada y devuelve False. Si sigue: `DROP SCHEMA IF EXISTS teams CASCADE`, `DROP SCHEMA public CASCADE`, `CREATE SCHEMA public`, `upgrade()`, devuelve True.
  - CLI: `--reset-schema` + nuevo `--yes`. Si `reset_schema` devuelve False, sale con código 1 y el mensaje "cancelado: no se borró nada".

- [ ] **Step 1: Tests que fallan** en `tests/test_reload_teams.py` (en los ejemplos, `conn` es una conexión psycopg a la base de la fixture; todos sobre `loaded_scratch_db`; helper local `save_team(conn) -> int` que crea un equipo con charizard (id 6), Mar Llamas (`blaze`), Charizardita X (`charizardite-x`), Firme (`adamant`), lanzallamas (`flamethrower`) y 4 stats con puntos):

```python
def test_team_survives_two_reloads(loaded_scratch_db):
    team_id = save_team(conn)
    load_all(conn); load_all(conn)
    assert team_snapshot(conn, team_id) == expected  # mismas filas en member/member_move/member_stat

def test_reload_that_orphans_a_team_rolls_back(loaded_scratch_db, tmp_path):
    team_id = save_team(conn)
    raw = copy_raw_without(tmp_path, nature_id=adamant_id)  # quita la fila de natures.csv y sus nature_names
    before = conn.execute("SELECT row_counts FROM load_log ORDER BY id DESC LIMIT 1").fetchone()
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        load_all(conn, raw)
    assert team_snapshot(conn, team_id) == expected
    assert conn.execute("SELECT count(*) FROM natures").fetchone()[0] == 25
    assert conn.execute("SELECT row_counts FROM load_log ORDER BY id DESC LIMIT 1").fetchone() == before

def test_battle_only_form_rejected_on_insert_and_update(loaded_scratch_db):
    team_id = save_team(conn)
    with pytest.raises(psycopg.errors.CheckViolation, match="solo de combate"):
        set_member_pokemon(conn, team_id, slot=1, identifier="charizard-mega-x")  # UPDATE
    with pytest.raises(psycopg.errors.CheckViolation):
        add_member(conn, team_id, slot=2, identifier="aegislash-blade")           # INSERT

def test_reset_schema_without_tty_keeps_teams(loaded_scratch_db, monkeypatch):
    save_team(conn)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    assert reset_schema(conn) is False
    assert conn.execute("SELECT count(*) FROM teams.team").fetchone()[0] == 1

def test_reset_schema_with_yes_wipes_everything(scratch_db_disposable):
    # usa su propia base desechable (no la compartida): reset deja la base vacía en head
    assert reset_schema(conn, assume_yes=True) is True
    assert conn.execute("SELECT count(*) FROM teams.team").fetchone()[0] == 0
    ensure_at_head(conn)
```

(`scratch_db_disposable` = fixture de función con la misma lógica que `scratch_db`; se agrega a `conftest.py`. Cada test que guarda un equipo lo borra al final para no afectar a los demás.)

- [ ] **Step 2: Correr y ver que fallan**: `uv run pytest tests/test_reload_teams.py -v` → FAIL (`teams.team` no existe).

- [ ] **Step 3: Implementar** 0004 up/down y los cambios de `load.py`.

- [ ] **Step 4: Correr y ver que pasan**: mismo comando → PASS.

- [ ] **Step 5: Medir la recarga** (`uv run python -m ingestion.load` sobre la base desechable o vía el test, con el tiempo que imprime) y anotar los segundos en el mensaje del commit. Si supera 120 s, detenerse y avisar antes de seguir.

- [ ] **Step 6: Suite completa**: `uv run pytest -v && uv run ruff check .` → PASS.

- [ ] **Step 7: Commit** `git commit -m "P6.1b: equipos en el esquema teams; la recarga no los toca"`

---

### Task 5: Migrar la base real, verificar la API y documentar

**Files:**
- Modify: `PLAN.md` (sección 3 "Cómo levantar todo", tabla de fases: P6.1b hecho, nueva sección de P6.1b con decisiones, sección 9 pendientes), `p6_1_bd/docs/modelo_datos.md`, `docs/superpowers/specs/2026-11-23-p6-1b-bd-champions-design.md` (estado: implementado; nota de las 3 migraciones).

- [ ] **Step 1: Migrar la base `pokedex`** (desde `p6_1_bd/`):
  `uv run alembic stamp 0001 && uv run alembic upgrade head && uv run python -m ingestion.download && uv run python -m ingestion.load && uv run python -m ingestion.validate`
  Esperado: `validate` sale con código 0; advertencias esperadas: 3 habilidades sin nombre es, 23 especies de Champions sin movimientos, y los `showdown_id` repetidos que haya.

- [ ] **Step 2: Suite de la API sin cambios**: `cd ../p6_2_api && uv run pytest -v` → PASS (mismo número de tests que antes).

- [ ] **Step 3: Exportador del snapshot sigue funcionando**: `uv run python -m snapshot.export --out <scratchpad>/check.sqlite` → termina sin error (no se sobrescribe `data/pokedex_snapshot.sqlite`).

- [ ] **Step 4: Documentación**:
  - `PLAN.md` sección 3: base nueva = `docker compose up -d db` → `uv run alembic upgrade head` → download → load → validate; base existente previa a P6.1b = `alembic stamp 0001` primero; `--reset-schema [--yes]` borra también los equipos.
  - Decisiones técnicas: Alembic con SQL explícito; descripciones es desde el texto de los juegos (no hay prose en es); Pokédex decide la lista de Champions y las Megas heredan movimientos; `showdown_id` generado; Megas en equipos = base + Megapiedra con trigger; `DELETE` + FK diferidas en lugar de `TRUNCATE` (con el tiempo medido en la Tarea 4).
  - `modelo_datos.md`: tablas, vistas y esquema `teams` nuevos.

- [ ] **Step 5: Commit** `git commit -m "P6.1b: base migrada, documentación y estado"`

---

### Task 6: Android — "atrás" vuelve a la lista

**Files:**
- Modify: `p6_5_android/app/src/main/java/cl/p6/pokedex/MainActivity.kt:126`

**Interfaces:**
- Consumes: `Routes.DETAIL` (patrón de la ruta de detalle) y `Routes.detail(id: Int)`, ya existentes.

- [ ] **Step 1: Cambiar el `onOpen` de `DetailScreen`** para que navegue con `popUpTo(Routes.DETAIL) { inclusive = true }` (la nueva ficha reemplaza a la actual). El `onOpen` de `ListScreen` (línea 119) no cambia.

- [ ] **Step 2: Compilar y probar** (Git Bash, JDK 17, `ANDROID_HOME` del usuario): `cd p6_5_android && ./gradlew testDebugUnitTest assembleRelease assembleDebug` → BUILD SUCCESSFUL, 12 tests pasan.

- [ ] **Step 3: Copiar APKs a `dist/`** con los mismos nombres que ya usa esa carpeta (sobrescribir).

- [ ] **Step 4: Verificación manual (usuario, en el celular):** lista → Charizard → Mega X → Mega Y → Charmander (cadena) → "atrás" una vez → vuelve a la lista.

- [ ] **Step 5: Commit** `git add p6_5_android/app/src/main/java && git commit -m "Android: al pasar de una ficha a otra, atrás vuelve a la lista"`
