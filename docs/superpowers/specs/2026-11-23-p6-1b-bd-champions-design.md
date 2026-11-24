# P6.1b: base de datos lista para Champions (diseño)

Fecha: 2026-11-23 · Estado: implementado (2026-11-24). Nota: en vez de una sola migración 0002 se hicieron tres, `0002` catálogo, `0003` vistas de Champions y `0004` equipos, una por tarea; el resultado en `head` es el mismo.

## 1. Intención

Dejar la base de P6.1 lista para lo que viene en P6.6 (calculadora de daño y armado de equipos de Pokémon Champions), sin construir todavía P6.6. Esta fase no busca mostrar datos nuevos en las Pokédex.

Principio rector (opción 1, elegida por el usuario): **Postgres es el catálogo y las reglas; el motor (Showdown + `@smogon/calc`) pone los números de mecánica.** La base guarda lo que el motor no tiene: qué se puede usar en Champions, nombres y descripciones en español, la equivalencia de identificadores con Showdown y los equipos del usuario.

## 2. Objetivos

1. **Migraciones con Alembic** en `p6_1_bd`: el esquema actual pasa a ser la migración inicial y todo cambio posterior es una migración nueva.
2. **Catálogo nuevo** desde los CSV de PokéAPI (mismo commit fijado, `POKEAPI_REF`):
   - Naturalezas (qué stat sube y cuál baja) con nombres es/en.
   - Objetos con categoría, nombre es/en y descripción corta (es si existe, si no en).
   - Formas (`pokemon_forms` + nombres de forma), para que `charizard-mega-x` tenga nombre propio ("Mega-Charizard X") y quede marcado `is_mega` / `is_battle_only`.
   - Descripciones cortas de movimientos y habilidades (texto, para ayudar al armar equipos).
3. **Lista de Champions**: qué Pokémon (incluidas las Megas) y qué movimientos son válidos en Champions, a partir de lo que PokéAPI ya trae: Pokédex `champions` (id 36, 231 especies) y learnsets del version group `champions` (id 32, 319 Pokémon, 19.810 filas, ya cargados).
4. **Identificadores de Showdown** para Pokémon, movimientos, habilidades, objetos y naturalezas, para que P6.6 traduzca entre la base y el motor.
5. **Tablas de equipos** para guardar los equipos que arme el usuario.
6. La **recarga del catálogo no borra los equipos**.

## 3. No objetivos

- Números de mecánica: efectos de objetos, banderas de movimientos (contacto, sonido…), `move_meta`, efectos de habilidades. Los pone el motor.
- Qué objetos se permiten en Champions y las reglas de cada regulación (baneos, cláusulas). PokéAPI no lo trae; se agrega en P6.6 con una migración, una vez verificado contra Showdown.
- El sistema de puntos de estadística propio de Champions y su validación (topes, totales). La tabla de equipos guarda puntos por stat de forma genérica; las reglas se validan en P6.6.
- Cambios en la API, la web, el escritorio o el snapshot. (La única excepción es el arreglo de navegación de Android de la sección 8, que va aparte.)
- Lo que el plan original de P6.1b tenía solo para las Pokédex: textos de la Pokédex por juego y métodos de evolución. Quedan para una fase posterior.

## 4. Anti-objetivos (sería un fracaso aunque funcione)

- Que una recarga del catálogo borre o deje inválidos los equipos guardados.
- Que la base guarde datos de mecánica que compitan con los del motor y puedan contradecirlo.
- Romper P6.2 a P6.5: la API, sus tests y el exportador del snapshot deben seguir funcionando sin cambios.

## 5. Restricciones

- Postgres 18 en Docker (puerto 5434, Alpine/musl: ordenar nombres con `COLLATE "es-x-icu"`).
- Python con `uv`, `psycopg` 3, pruebas con `pytest` (mismo estilo que `p6_1_bd/tests`).
- Se conservan los id de PokéAPI y sus convenciones (`identifier` en inglés, `*_names` por idioma, `sort_order`).
- Los datos siguen siendo reproducibles: CSV del commit fijado, manifiesto SHA-256, `load_log`.
- Consola Windows cp1252: evitar caracteres no ASCII en `print` o usar `PYTHONIOENCODING=utf-8`.

## 6. Enfoques considerados

| Enfoque | Qué implica | Por qué sí / no |
|---|---|---|
| **1. Catálogo y reglas en la base; mecánica en el motor** (elegido) | Lista de Champions, nombres es, equivalencia con Showdown y equipos en Postgres | Menos trabajo, una sola fuente para cada dato, sin contradicciones con el motor |
| 2. Todo en la base, incluida la mecánica | Además `move_meta`, banderas, efectos de objetos; P6.6 lee de Postgres | Más práctica de modelado, pero duplica datos del motor y obliga a decidir cuál vale cuando difieren |
| 3. Mínimo ahora | Alembic, formas, naturalezas y nombres de objetos; el resto en P6.6 | Rápido, pero obliga a volver a la base en medio de P6.6 |

## 7. Diseño

### 7.1 Alembic

- `alembic` en `p6_1_bd` con migraciones en SQL explícito (`op.execute`), coherente con el `schema.sql` actual escrito a mano. Sin autogenerate (no hay modelos ORM).
- **Migración 0001 (base):** el contenido actual de `db/schema.sql`, tal cual.
- **Migración 0002:** las tablas y columnas nuevas de esta fase.
- Una base existente (la que ya está cargada) se marca con `alembic stamp 0001` y luego `alembic upgrade head`.
- `python -m ingestion.load --reset-schema` pasa a: borrar el esquema y ejecutar `alembic upgrade head` (ya no lee `schema.sql`).
- `ingestion.load` falla con un mensaje claro si la base no está en la última migración.
- Conexión: la misma de `ingestion.config.conninfo()` (variables de `.env`).

### 7.2 Catálogo nuevo (migración 0002 + ingesta)

Tablas, todas cargadas desde los CSV de PokéAPI con el mismo mecanismo de `ingestion/tables.py`:

- `natures` (id, identifier, decreased_stat_id → stats, increased_stat_id → stats) y `nature_names`. Las neutras tienen el mismo stat en ambas columnas (así viene en PokéAPI).
- `item_categories` (id, identifier) e `items` (id, identifier, category_id), `item_names` (es/en) y la descripción corta del objeto en es/en.
- `pokemon_forms` (id, identifier, form_identifier, pokemon_id → pokemon, is_default, is_battle_only, is_mega, form_order, sort_order) y `pokemon_form_names` (form_name, pokemon_name por idioma).
- Descripciones cortas de movimientos (por `effect_id`) y de habilidades, en es/en según haya en la fuente.
- `pokedexes` (al menos id e identifier) y `pokemon_dex_numbers`, para la Pokédex de Champions.

Solo se cargan los idiomas `es` y `en` en las tablas de texto nuevas (como ya ocurre en la práctica con los nombres). Las columnas de cada CSV que no se usan se ignoran, igual que hoy.

### 7.3 Lista de Champions

PokéAPI no está completa para Champions en el commit fijado: de las 231 especies de la Pokédex `champions`, 23 no tienen movimientos en el version group `champions` (p. ej. salamence, cinderace, golisopod), y 6 Megas tampoco (p. ej. salamence-mega, garchomp-mega-z). Ningún Pokémon con movimientos queda fuera de la Pokédex.

Por eso **la Pokédex decide quién está**, y los learnsets dicen qué aprende. Vistas (no tablas copiadas), para que se mantengan solas al recargar:

- `v_champions_pokemon`: por cada especie de la Pokédex `champions`, su Pokémon por defecto, sus Megas (`is_mega`) y toda otra forma que tenga movimientos propios en `champions`. Columna que indica si es una forma solo de combate (`is_battle_only`, que incluye las Megas).
- `v_champions_learnset`: movimientos de cada Pokémon de la vista anterior en `champions`. Si un Pokémon no tiene filas propias (Megas y formas sin learnset), usa las del Pokémon por defecto de su especie, como en el juego.
- `v_champions_moves`: los movimientos distintos de `v_champions_learnset`.

Validación: especies de la Pokédex sin ningún movimiento (ni propio ni heredado) → **advertencia** con la lista (hoy, 23). Se completan en P6.6 con los datos de Showdown. Un Pokémon con movimientos en `champions` cuya especie no esté en la Pokédex → **error**.

Las reglas por regulación (baneos, objetos permitidos) quedan fuera (sección 3).

### 7.4 Identificadores de Showdown

Showdown identifica todo con el nombre en inglés en minúsculas y sin símbolos (`charizardmegax`, `kingsrock`, `uturn`). Esa regla aplicada al `identifier` de PokéAPI (quitar todo lo que no sea `a-z0-9`) acierta en la gran mayoría de los casos.

- Columna generada `showdown_id` en `pokemon`, `moves`, `abilities`, `items` y `natures`, con esa regla.
- Las excepciones (formas que PokéAPI separa y Showdown no, o al revés) se detectan y corrigen en P6.6, cuando esté el motor para comparar. La corrección será una tabla de excepciones agregada con una migración.

### 7.5 Equipos

En un esquema aparte (`teams`), para separarlos del catálogo:

- `teams.team` (id identity, name, format text con valor por defecto `champions`, notes, created_at, updated_at).
- `teams.member` (team_id, slot 1–6, pokemon_id → pokemon, ability_id → abilities, item_id → items opcional, nature_id → natures, nickname opcional, level con valor por defecto 50).
- `teams.member_move` (team_id, slot, move_slot 1–4, move_id → moves).
- `teams.member_stat` (team_id, slot, stat_id → stats, points ≥ 0): puntos por stat, genéricos. Las reglas de Champions (topes, totales) se validan en P6.6.

**Megas (decidido por el usuario):** un miembro que megaevoluciona se guarda como su **forma base + su Megapiedra** (Charizard + Charizardita X), igual que Showdown; la Mega se deduce del objeto durante el combate. `member.pokemon_id` nunca apunta a una forma solo de combate (Megas, Aegislash Filo, Mimikyu descubierto…): la base lo impide (por ejemplo, con un trigger o una comprobación contra `pokemon_forms.is_battle_only`; la técnica es del constructor). Qué Megapiedra corresponde a qué Mega lo resuelve el motor en P6.6.

La base solo exige integridad (claves, rangos de slot, sin formas de combate). Las reglas de juego (especie repetida, objeto repetido, movimiento que el Pokémon no aprende) se validan en P6.6, no con restricciones de la base.

Usuario único y local: no hay tabla de usuarios ni autenticación.

### 7.6 Recarga sin borrar equipos

- La recarga sigue siendo completa y atómica (una transacción), pero **no toca el esquema `teams`**.
- Las claves foráneas de `teams` hacia el catálogo se mantienen. Si después de recargar un equipo apunta a algo que ya no existe, la recarga falla y se revierte completa.
- Como `TRUNCATE` de una tabla referenciada exige `CASCADE` (que borraría los equipos), la recarga debe vaciar el catálogo de otra forma. La técnica queda a criterio del constructor (por ejemplo, claves foráneas `DEFERRABLE` + `DELETE`). Hay que medir el tiempo de la carga (hoy ~34 s) y anotarlo.
- **`--reset-schema` sí borra todo, equipos incluidos** (decisión del constructor: es la herramienta de "empezar de cero" en desarrollo). Borra los esquemas `public` y `teams` y ejecuta `alembic upgrade head`. Antes de borrar, si hay equipos, muestra cuántos se perderán y pide confirmación, salvo que se pase `--yes`. `alembic_version` vive en `public`.

### 7.7 Validaciones y pruebas

En `ingestion.validate` (errores y advertencias, como hoy):

- 25 naturalezas, 5 neutras.
- Toda forma con `is_mega` tiene nombre de forma en es o en.
- Lista de Champions coherente con la Pokédex `champions` (sección 7.3).
- `showdown_id` no vacío y único dentro de cada tabla (si no es único, advertencia con los casos).

Tests en `p6_1_bd/tests`:

- Las migraciones suben desde una base vacía hasta `head`, bajan de 0002 a 0001 y vuelven a subir (`alembic check` no aplica: necesita modelos ORM, que este diseño no usa).
- Los tests que borran, recargan o inyectan datos corren en una **base desechable** creada en el mismo servidor (`CREATE DATABASE` con el usuario de Docker) y eliminada al final. Nunca tocan la base `pokedex` que usan la API y los equipos del usuario.
- Un equipo guardado sobrevive a una recarga completa.
- Una recarga que dejaría un equipo apuntando a algo inexistente falla y deja la base como estaba.
- Mapeos nuevos de `tables.py` (como los tests actuales).

Además, la suite de `p6_2_api` debe pasar sin cambios contra la base migrada.

### 7.8 Documentación

- `PLAN.md`: P6.1b como hecho, nuevos pasos de "Cómo levantar todo" (Alembic) y decisiones técnicas.
- `p6_1_bd/docs/modelo_datos.md`: tablas, vistas y esquema `teams` nuevos.

## 8. Cambio aparte: navegación en Android

**Problema:** al pasar de una ficha a otra (formas o cadena evolutiva), cada ficha se apila; "atrás" las recorre todas.

**Cambio:** al navegar de una ficha a otra, la nueva reemplaza a la actual en la pila (`popUpTo` de la ruta de detalle, inclusive), así "atrás" vuelve siempre a la lista. Aplica a formas y a cadena evolutiva. Lugar: `p6_5_android/.../MainActivity.kt` (el `onOpen` de `DetailScreen`). Se reconstruye el APK y se deja en `dist/` para que el usuario lo pruebe en su celular.

## 9. Decisiones tomadas en la revisión (para que el usuario las revise)

- La Pokédex `champions` decide la lista; las Megas y formas sin movimientos heredan los de su forma por defecto; las 23 especies sin movimientos son advertencia (7.3).
- `--reset-schema` borra también los equipos, con confirmación (7.6).
- Sin `alembic check`; en su lugar subir, bajar y volver a subir (7.7).
- Tests destructivos en una base desechable (7.7).
- Megas en equipos como forma base + Megapiedra: **decisión del usuario** (7.5).

## 10. Queda a criterio del constructor

- Nombres exactos de archivos de migración y de columnas que no estén fijados aquí.
- Qué CSV de PokéAPI usar para las descripciones (`item_prose` / `item_flavor_text`, `move_effect_prose`, `ability_prose` / `ability_flavor_text`) según los idiomas disponibles.
- La técnica para vaciar el catálogo sin tocar los equipos (sección 7.6).
- Si `db/schema.sql` se elimina o se conserva como referencia histórica marcada como tal.
