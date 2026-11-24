# P6. Plataforma de datos Pokémon

> Plan de trabajo del proyecto. El `README.md` se escribe al final.

## 1. Resumen

Proyecto por fases sobre una misma base relacional de Pokémon. La base es la fuente de verdad. Una API la expone a tres Pokédex (web, desktop y Android, cada una con un framework distinto) y, al final, a una app de estrategia para **Pokémon Champions**.

```
PokéAPI (CSV fijado a un commit) ──► P6.1 PostgreSQL (OLTP normalizado)
                                         │
                                    P6.2 API REST (FastAPI)
                         ┌───────────────┼────────────────┐
                    P6.3 Web         P6.4 Desktop     P6.5 Android
                    (Next.js)        (C# Avalonia/WPF) (Kotlin + Compose)
                         │                  └── SQLite offline ──┘
                    P6.6 Estrategia Champions (+ DuckDB/Parquet si hay volumen)
```

**Estructura:** cada subproyecto en su carpeta, con su propio stack. La infraestructura (`docker-compose.yaml`) y el `.env` se comparten en la raíz.

```
P6_pokemon/
├── PLAN.md  docker-compose.yaml  .env(.example)
├── p6_1_bd/      esquema SQL + ingesta (Python)
├── p6_2_api/     API REST (FastAPI)
├── p6_3_web/     Pokédex web (Next.js)
├── p6_4_desktop/ Pokédex de escritorio (C# + Avalonia), con modo offline
├── p6_5_android/ Pokédex Android (Kotlin + Jetpack Compose), offline-first
├── data/         snapshot SQLite offline (generado, no se versiona)
└── p6_6_champions/   (pendiente)
```

## 2. Fases

| Fase | Contenido | Stack | Esfuerzo | Estado |
|---|---|---|---|---|
| **P6.1** | BD relacional básica: Pokémon, especies, tipos, movimientos, habilidades, stats | PostgreSQL 18, Python (psycopg COPY) | 15–25 h | **Hecho** |
| **P6.2** | API REST: búsqueda difusa, ficha, learnsets, efectividades | FastAPI + psycopg pool | 10–20 h | **Hecho** |
| **P6.3** | Pokédex web: listado con búsqueda y filtros, ficha, learnsets por juego, tabla de tipos | Next.js 16 (TypeScript, Tailwind) | 25–40 h | **Hecho** |
| **P6.4** | Pokédex de escritorio con modo offline (snapshot SQLite) | C# .NET 10 + Avalonia 12 (MVVM) | 25–40 h | **Hecho** |
| **P6.5** | Pokédex Android offline-first (snapshot dentro del APK; API opcional por Wi-Fi) | Kotlin 2.1 + Jetpack Compose (Material 3) | 30–50 h | **Hecho** (falta probar en dispositivo) |
| **P6.1b** | BD avanzada: formas, textos de efectos, objetos, naturalezas, lista de Champions, `showdown_id`, esquema de equipos; migraciones con Alembic | PostgreSQL + Alembic | 15–30 h | **Hecho** |
| P6.6 | Estrategia Champions: team builder, calculadora de daño, speed tiers, simulación | Motor de Showdown (MIT) + `@smogon/calc` | 60–150+ h | Pendiente |

**Decisiones de arquitectura**
- **OLTP normalizado, no analítico:** el volumen es pequeño (76 MB) y las consultas son puntuales con joins pequeños. Una capa analítica (DuckDB/Parquet) solo se agrega en P6.6 si las simulaciones generan volumen.
- **PostgreSQL sobre MySQL:** `pg_trgm` para la búsqueda difusa, vistas materializadas, JSONB y DDL transaccional para las migraciones.
- **Los clientes siempre van a través de la API**, nunca directo a la BD. Para el modo offline de desktop y Android se exporta un SQLite de solo lectura.

## 3. Cómo levantar todo

```bash
cp .env.example .env
docker compose up -d db                    # Postgres 18 en localhost:5434
cd p6_1_bd && uv sync
uv run alembic upgrade head                # crea el esquema (migraciones 0001 a 0004)
uv run python -m ingestion.download        # CSV de PokéAPI → data/raw/<commit>/ + manifest.json
uv run python -m ingestion.load            # recarga completa del catálogo (no toca los equipos)
uv run python -m ingestion.validate        # chequeos de negocio y prueba de humo
cd .. && docker compose up -d --build api  # API en http://localhost:8000/docs
docker compose up -d --build web           # Pokédex en http://localhost:3000
cd p6_2_api && uv run python -m snapshot.export   # snapshot offline → data/pokedex_snapshot.sqlite
cd ../p6_4_desktop && dotnet run --project src/P6Pokedex.Desktop   # app de escritorio
cd ../p6_5_android && ./gradlew assembleRelease   # APK → app/build/outputs/apk/release (copia en dist/)
```

**Base ya existente de antes de P6.1b** (creada con el antiguo `db/schema.sql`, sin `alembic_version`): correr primero `uv run alembic stamp 0001` y luego `uv run alembic upgrade head`; sin el `stamp`, `ingestion.load` y `alembic upgrade` se detienen con un mensaje que lo indica. `ingestion.load --reset-schema [--yes]` borra y recrea los esquemas `public` y `teams`, es decir, **también los equipos guardados**: si existen, pide confirmación (sin terminal interactiva cancela, salvo `--yes`).

Android sin Android Studio: JDK 17 + SDK por línea de comandos en `%LOCALAPPDATA%\Android\Sdk` (`platform-tools`, `platforms;android-35`, `build-tools;35.0.0`) + Gradle wrapper 8.11.1.

El orden importa: el build de la web pre-genera páginas consultando la API, así que la API debe estar arriba (y con datos) antes de construir la web.

Para desarrollar con recarga automática:
- API: `cd p6_2_api && uv sync && uv run uvicorn app.main:app --reload`
- Web: `cd p6_3_web && npm install && npm run dev` (con la API arriba). Si cambia la API: `npm run gen:api`.
- Desktop: `dotnet run --project src/P6Pokedex.Desktop -- --pokemon 6 [--tab tipos] [--offline]`. Ejecutable autocontenido: `dotnet publish src/P6Pokedex.Desktop -c Release -r win-x64 --self-contained -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -o publish/win-x64`.

## 4. P6.1: base de datos relacional (hecho)

**Resultado (P6.1 original):** 22 tablas de datos + `load_log`, ~682 mil filas (638 mil en `pokemon_moves`), carga en ~34 s, BD de 76 MB, 21 tests. Modelo en [p6_1_bd/docs/modelo_datos.md](p6_1_bd/docs/modelo_datos.md).

**Decisiones técnicas (para el README)**
- **Datos reproducibles:** los CSV se descargan desde un commit fijo de PokéAPI (`POKEAPI_REF`), con un manifiesto de SHA-256. Cada carga queda registrada en `load_log` (commit, filas por tabla y duración).
- **Se conservan los id de PokéAPI** en vez de usar SERIAL: así hay trazabilidad con la fuente y los id son estables para la API y los clientes.
- **Recarga atómica:** `TRUNCATE` + `COPY` + `ANALYZE` en una sola transacción. Si una fila viola una restricción, no queda nada a medias.
- **Las restricciones como red de seguridad:** los CHECK detectaron dos rarezas reales de la fuente:
  - `eternatus-eternamax` pesa 0 → el CHECK se relajó a `>= 0` (es un dato legítimo).
  - 17 movimientos de Gen 8–9 usan `power = 0` o `accuracy = 0` donde los antiguos usan NULL → se **normaliza a NULL** en la ingesta, para que el significado no dependa de la generación.
- **`level` forma parte de la PK de `pokemon_moves`:** un mismo movimiento se aprende a distintos niveles (9.437 casos).
- **Validaciones en dos niveles:** errores (fallan el proceso) y advertencias (vacíos tolerados de la fuente). Advertencia actual: 3 habilidades nuevas (`aura-guard`, `eelevate`, `fire-mane`) no tienen nombre en español.
- **Índices de trigramas (`pg_trgm`)** sobre los nombres, para la búsqueda de P6.2. Con el volumen actual (~12 mil nombres), el planificador prefiere el barrido secuencial (3 ms) y es correcto: el índice rinde a mayor escala.

## 4b. P6.1b: base lista para Champions (hecho)

**Resultado:** 37 tablas de datos + `load_log` en `public` + esquema `teams` (4 tablas), 732.730 filas cargadas en ~31 s (46–52 s medidos en la Tarea 4 durante el desarrollo), 65 tests en `p6_1_bd` (los de la base viva ya no se saltan) y 16 chequeos de `validate`. La suite de la API (35 tests) y el exportador del snapshot siguen sin cambios. Modelo en [p6_1_bd/docs/modelo_datos.md](p6_1_bd/docs/modelo_datos.md); diseño en [docs/superpowers/specs/2026-11-23-p6-1b-bd-champions-design.md](docs/superpowers/specs/2026-11-23-p6-1b-bd-champions-design.md).

**Decisiones técnicas (para el README)**
- **Alembic con SQL explícito:** cada migración es un par `.up.sql`/`.down.sql` en `migrations/sql/`, sin ORM ni autogenerate. Se dividió en cuatro migraciones: `0001` (el antiguo `schema.sql`), `0002` catálogo (naturalezas, objetos, formas, Pokédex, textos, vistas de descripción y `showdown_id`), `0003` vistas de Champions y `0004` equipos. El resultado en `head` es el mismo que con una sola migración nueva. Docker ya no monta `schema.sql` en el arranque.
- **Descripciones en español desde el texto de los juegos:** PokéAPI no tiene prosa (efectos) en español; el último texto en español es de Espada/Escudo. Las vistas `v_*_description` usan el texto de los juegos (es) y, si falta, la prosa en inglés. Los textos se limpian (saltos de línea, `\f`, guiones blandos) a una sola línea y se descartan los vacíos.
- **La Pokédex `champions` decide la lista:** `v_champions_pokemon` son las formas por defecto y las Megas de las especies de esa Pokédex (más formas con movimientos propios). Las Megas sin learnset propio heredan el de la forma por defecto de su especie (`v_champions_learnset`).
- **`showdown_id` como columna generada** (minúsculas, sin guiones ni símbolos) en `pokemon`, `moves`, `abilities`, `items` y `natures`, con índice: el motor de Showdown se traduce sin tabla aparte. Las excepciones se corregirán en P6.6.
- **Megas en equipos = forma base + Megapiedra:** un miembro no puede ser una forma solo de combate; un trigger lo rechaza en INSERT y en UPDATE. La Mega se deriva del objeto.
- **Equipos en un esquema propio (`teams`)** con FK `DEFERRABLE` hacia el catálogo. La recarga usa `DELETE` en orden inverso + `COPY` con `SET CONSTRAINTS ALL DEFERRED` en una sola transacción, en lugar de `TRUNCATE` (que no se puede usar con tablas referenciadas por FK): los equipos sobreviven y, si la recarga deja un equipo huérfano, se revierte toda la carga. Costo: la recarga en vivo sobre la BD real, con las 15 tablas nuevas, midió 30,4 s; las BD de prueba desechables midieron 46–52 s durante el desarrollo (varía según la máquina y la carga).
- **Hallazgos de los datos reales:** `items.csv` trae `roseli-berry` duplicada (se descarta el id 2279); se filtran los textos vacíos y un duplicado exacto en `move_effect_prose`; 3 habilidades siguen sin nombre en español (`aura-guard`, `eelevate`, `fire-mane`); 23 especies de la Pokédex de Champions no tienen learnset en PokéAPI (advertencia de `validate`).

## 5. P6.2: API REST (hecho)

**Endpoints** (documentación interactiva en `/docs`; todos aceptan `lang=es|en`):

| Endpoint | Descripción |
|---|---|
| `GET /pokemon` | Listado paginado. `q` (búsqueda difusa por nombre es/en), `type`, `generation`, `include_forms`, `sort=dex\|name\|base_total` |
| `GET /pokemon/{id\|identifier}` | Ficha: tipos, stats, habilidades, variedades, cadena evolutiva, debilidades y sprites |
| `GET /pokemon/{key}/moves` | Learnset por juego (`version_group`); por defecto, el más reciente (a menudo `champions`) |
| `GET /moves`, `GET /moves/{key}` | Movimientos con búsqueda y filtros por tipo y clase de daño |
| `GET /types`, `/types/efficacy`, `/types/matchups?types=fire,flying` | Tipos, matriz 18×18 y debilidades de una combinación |
| `GET /abilities/{key}` | Habilidad y los Pokémon que pueden tenerla |
| `GET /version-groups`, `GET /health` | Juegos disponibles; estado y última carga de datos |

**Resultado:** 35 tests (8 unitarios y 27 de integración); respuestas en menos de 20 ms; imagen Docker incluida en el compose.

**Decisiones técnicas (para el README)**
- **El contrato es OpenAPI:** los modelos Pydantic de `app/schemas.py` definen las respuestas. Los clientes (P6.3–P6.5) pueden generar sus tipos desde `/openapi.json`.
- **Búsqueda con relevancia:** coincidencia exacta > prefijo > similitud de trigramas. Tolera errores ("pikachuu", "terremto") y busca en español, inglés y en el identificador (que distingue formas: `charizard-mega-x`). Los comodines `%` y `_` del usuario se escapan.
- **Fallback de idioma en SQL** (`LEFT JOIN LATERAL ... ORDER BY idioma = pedido DESC LIMIT 1`): se pide el español y, si falta, se cae al inglés y luego al identificador.
- **Catálogo en memoria:** los tipos y la matriz de efectividades (estáticos) se cargan al iniciar. Las debilidades se calculan en Python, sin repetir joins.
- **Pool síncrono de psycopg** con endpoints `def`: el modo async de psycopg no funciona con el event loop por defecto de uvicorn en Windows, y para consultas de pocos ms no aporta.
- **Bug encontrado por el build de P6.3: deadlock del pool bajo concurrencia.** Con `Depends(get_conn)` + `yield`, FastAPI toma la conexión en un hilo del threadpool y ejecuta el endpoint en otro. Con cientos de peticiones simultáneas, todos los hilos quedaban esperando conexión y las peticiones que ya tenían una no conseguían hilo para liberarla: `PoolTimeout` a los 30 s → HTTP 500. **Solución:** el decorador `@uses_db` toma y devuelve la conexión en el mismo hilo que la usa. Hay un test de regresión con 120 peticiones concurrentes.
- **Bug encontrado por P6.4: orden alfabético incorrecto.** La imagen de Postgres es Alpine (musl), cuya colación `en_US.utf8` ordena en la práctica byte a byte: "Ráfaga Escamas" quedaba después de "Ronquido". Los ordenamientos por nombre usan ahora `COLLATE "es-x-icu"` (orden de diccionario español: á junto a a, ñ después de n).
- **Snapshot offline (`snapshot/export.py`)** para las apps nativas: fichas y listados como el JSON exacto de la API (generado en proceso con la propia app) y learnsets normalizados. Como JSON por juego ocuparían ~150 MB; normalizados, el archivo completo pesa 25 MB y se genera en ~15 s.
- **Solo lectura:** CORS limitado a GET y a los orígenes configurados; GZip para listados grandes.
- **Sprites por URL** al repo PokeAPI/sprites: no se copian imágenes al proyecto.

## 6. P6.3: Pokédex web (hecho)

**Páginas:** listado (`/`) con búsqueda que tolera errores, filtros por tipo y generación, orden, formas y paginación; ficha (`/pokemon/[id]`) con stats, debilidades agrupadas, datos, habilidades, cadena evolutiva (incluso ramificada, como Eevee), formas y movimientos; movimientos por juego (`/pokemon/[id]/moves/[juego]`); tabla de tipos (`/types`) con matriz 18×18 y calculadora defensiva interactiva.

**Resultado:** el build genera 160 páginas en ~4 s (las 151 de Gen 1 son estáticas; el resto se genera en la primera visita y queda cacheado); el artwork pasa de 145 KB (PNG) a ~6,6 KB (WebP). La imagen Docker (`output: standalone`) pesa 360 MB.

**Decisiones técnicas (para el README)**
- **Next.js 16 con Cache Components:** el caché es explícito (`'use cache'` + `cacheLife('days')` + `cacheTag('pokeapi')`) en `src/lib/data.ts`. Los datos solo cambian al recargar la base, así que se cachean por días y se pueden invalidar todos con una etiqueta.
- **Partial Prerendering:** cada página tiene un *static shell* (título, placeholders) que se sirve al instante; lo que depende de la URL (`searchParams`, `params`) va dentro de `<Suspense>` y llega por streaming.
- **ISR para las fichas:** `generateStaticParams` pre-genera solo Gen 1; las otras ~1.200 fichas y formas se generan en la primera visita. Así el build no crece con el catálogo.
- **Contrato tipado de punta a punta:** `openapi-typescript` genera `schema.d.ts` desde `/openapi.json` de P6.2 y `openapi-fetch` tipa cada llamada. Si la API cambia un campo, la web no compila.
- **La API no se expone al navegador:** todo el acceso a datos es del servidor (`import "server-only"`). Los componentes cliente se limitan a la interacción: búsqueda con debounce, selects y la calculadora de tipos (que trabaja con la matriz que ya viene en la página, sin más peticiones).
- **Estado en la URL:** búsqueda, filtros y página viven en `?q=&type=&gen=&page=`, así que se pueden compartir y la paginación funciona sin JavaScript.
- **Imágenes:** `next/image` optimiza el artwork remoto de PokeAPI/sprites; si una forma nueva no tiene imagen, se muestra un placeholder propio.
- **Compromiso conocido:** una ruta inexistente (`/pokemon/missingno`) muestra la página 404 con `noindex`, pero responde HTTP 200. Con streaming, la respuesta ya empezó cuando el componente descubre que el Pokémon no existe.

**Next.js 16 vs. lo conocido:** la versión trae `AGENTS.md` y su documentación en `node_modules/next/dist/docs/`. Cambios relevantes: `params`/`searchParams` son promesas; `priority` de `next/image` quedó deprecado (ahora `preload`/`loading="eager"`); `images.qualities` es obligatorio; `generateStaticParams` debe devolver al menos un parámetro con Cache Components; los tipos `PageProps<'/ruta'>` se generan con `next typegen`.

## 7. P6.4: Pokédex de escritorio (hecho)

**Funcionalidad:** igual que la web (listado con búsqueda y filtros, ficha, formas, cadena evolutiva, learnset por juego, tabla de tipos con calculadora), más **modo offline**: si la API no responde al iniciar, o se cae durante el uso, la app pasa sola al snapshot SQLite. La barra de estado muestra el modo (verde: API; naranja: snapshot con su fecha) y permite reconectar. Las imágenes se cachean en disco (`%LOCALAPPDATA%\P6Pokedex\sprites`), así que offline se ven las ya visitadas.

**Estructura:** `P6Pokedex.Core` (modelos, fuentes de datos, búsqueda; sin UI), `P6Pokedex.Desktop` (Avalonia, MVVM con CommunityToolkit.Mvvm) y `P6Pokedex.Tests` (xUnit). 34 tests; ejecutable autocontenido de 106 MB (no requiere instalar .NET) + snapshot de 25 MB.

**Decisiones técnicas (para el README)**
- **Avalonia sobre WPF:** multiplataforma, funciona con la CLI `dotnet` y VS Code, y lo aprendido (XAML, MVVM, bindings, comandos) se traslada a WPF.
- **Una interfaz, tres implementaciones** (`IPokedexSource`): `ApiSource` (HTTP), `SnapshotSource` (SQLite) y `ResilientSource`, que elige entre ambas y cambia a offline si la API falla a mitad de uso. Los ViewModels no saben de dónde vienen los datos.
- **Paridad online/offline verificada con tests:** la búsqueda offline replica la de la API, incluido un port de `pg_trgm` a C# (`Trigram.cs`; da 0,7 para "pikachuu" igual que Postgres). Los tests comparan API y snapshot: mismos resultados, en el mismo orden, para búsquedas, filtros, orden por nombre y learnsets.
- **Contrato estricto:** los modelos C# se escribieron a mano (records), y los tests los deserializan contra la API real con `UnmappedMemberHandling.Disallow`: si la API agrega o quita un campo, fallan.
- **Compiled bindings** (`x:DataType`): los errores de binding aparecen al compilar, no en ejecución. Detectaron un `DataContext` mal resuelto.
- **Búsqueda con debounce y cancelación:** cada nueva búsqueda cancela la anterior (`CancellationTokenSource`), así una respuesta lenta nunca pisa a una más reciente.
- **Argumentos de inicio** (`--pokemon`, `--tab tipos`, `--offline`): sirven como *deep link* y para las capturas automáticas con las que se revisó la interfaz.

**Avalonia 12 vs. lo conocido (11):** `ImmutableSolidColorBrush` está en `Avalonia.Media.Immutable`; el tema Fluent fija `MinWidth=200` en `ProgressBar` (en columnas angostas desborda hacia la izquierda y tapa el contenido: `MinWidth="0"`); `TextBox.PlaceholderText`; propiedades parciales de C# 14 con CommunityToolkit.Mvvm 8.4 (`[ObservableProperty] public partial ...`).

## 8. P6.5: Pokédex Android (hecho, pendiente de probar en un celular)

**Funcionalidad:** listado con búsqueda (debounce) y filtros en chips (tipo, generación, orden, formas) con scroll infinito; ficha completa (stats, debilidades, datos, formas, cadena evolutiva, movimientos por juego); tabla de tipos con calculadora y matriz desplazable; ajustes con la fuente de datos, la URL opcional de la API e información del snapshot. Tema claro/oscuro según el sistema y la misma paleta de tipos que la web y el escritorio.

**Resultado:** APK de release de 7,4 MB (R8 + recursos reducidos; el snapshot de 25 MB va comprimido a 5,9 MB) y uno debug de 18 MB como respaldo, en `p6_5_android/dist/`. 12 tests unitarios en la JVM. Firmados con la clave de depuración (suficiente para instalar a mano; para publicar haría falta un keystore propio). minSdk 26 (Android 8), targetSdk 35.

**Decisiones técnicas (para el README)**
- **Offline-first:** en el celular la API del PC (`localhost:8000`) no está al alcance, así que el snapshot viaja dentro del APK y se copia al almacenamiento interno en el primer inicio (y tras cada actualización). La API es opcional: se configura su IP en Ajustes si el celular está en la misma Wi-Fi (manifest con `usesCleartextTraffic` porque es HTTP en la red local).
- **Misma arquitectura que el escritorio, en Kotlin:** `PokedexSource` con `ApiSource` (OkHttp), `SnapshotSource` (SQLite de Android, sin Room: el esquema lo define el exportador) y `ResilientSource`. Port de los trigramas y de la búsqueda/orden como lógica pura (`SearchIndex`), probada en la JVM sin dispositivo.
- **Orden de diccionario español** con `java.text.Collator` (igual que `COLLATE "es-x-icu"` en la API y la cultura `es` en C#).
- **MVVM con StateFlow:** ViewModels exponen un estado inmutable (`data class`) y la UI de Compose lo observa. Cada búsqueda cancela la anterior (`Job.cancel`).
- **Imágenes con Coil 3:** caché en memoria y disco, placeholder propio si no hay imagen o no hay red.
- **Versiones fijadas a una combinación estable conocida** (AGP 8.7.3, Kotlin 2.1.0, Compose BOM 2024.12.01, compileSdk 35) en vez de las más recientes: prioriza que compile al primer intento; se pueden actualizar en bloque (`gradle/libs.versions.toml`).
- **Sin emulador:** la UI no se verificó visualmente en el PC; el APK debug sirve de respaldo si R8 eliminara algo necesario en el de release.

## 9. Pendientes y siguientes pasos

- P6.1b (queda): `pokemon_species_flavor_text` (textos de la Pokédex por juego) y los métodos de evolución (nivel, piedra...).
- P6.6: verificar contra Showdown las mecánicas de Champions, los objetos permitidos y los puntos de estadística (topes y totales); la base solo guarda los puntos por stat de forma genérica.
- P6.6: tabla de excepciones de `showdown_id` (formas y nombres donde la normalización automática no coincide con el id del motor).
- P6.6: 23 especies de la Pokédex de Champions sin learnset en PokéAPI (p. ej. `arboliva`, `baxcalibur`, `cinderace`, `farfetchd`, `gogoat`): completar los movimientos desde Showdown.
- La API, la web, el escritorio y el snapshot aún no usan formas, naturalezas ni objetos; se expondrán cuando P6.6 lo necesite.

- P6.3 (opcional): selector de idioma es/en; tests end-to-end (Playwright).
- P6.4 (opcional): tests de UI con Avalonia.Headless; trimming del ejecutable (requiere quitar el `ReflectionBinding` de la cadena evolutiva).
- P6.5: probar en un celular real; tests de UI de Compose (o capturas con Roborazzi) si se agrega un emulador; keystore propio para publicar.

**Atribución:** los datos provienen de [PokéAPI](https://github.com/PokeAPI/pokeapi) (licencia BSD-3). Pokémon y sus nombres son marcas de Nintendo, Game Freak y The Pokémon Company. Es un proyecto no comercial con fines de aprendizaje.
