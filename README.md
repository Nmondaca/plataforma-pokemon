# Plataforma de datos Pokémon

Una base de datos, una API y **tres aplicaciones cliente** (web, escritorio y Android) que comparten la misma información. Las apps de escritorio y Android también funcionan sin conexión.

**Stack:** PostgreSQL 18 · Python y FastAPI · Next.js 16 (TypeScript) · C# .NET 10 con Avalonia · Kotlin con Jetpack Compose · Docker

---

## Objetivo

Practicar el ciclo completo de un producto de datos, desde el modelo relacional hasta las aplicaciones que usa una persona, y comparar cómo se resuelve lo mismo en tres tecnologías cliente distintas.

## Arquitectura

```mermaid
flowchart TD
    P[PokéAPI<br/>CSV de una versión fija] --> DB[(PostgreSQL)]
    DB --> API[API REST<br/>FastAPI]
    API --> WEB[Web<br/>Next.js]
    API --> DESK[Escritorio<br/>C# y Avalonia]
    API --> AND[Android<br/>Kotlin y Compose]
    API --> SNAP[(Copia SQLite<br/>sin conexión)]
    SNAP --> DESK & AND
```

| Carpeta | Contenido |
|---|---|
| [`p6_1_bd`](p6_1_bd) | Modelo relacional, migraciones con Alembic y carga de unas 730 mil filas |
| [`p6_2_api`](p6_2_api) | API con búsqueda que tolera errores de escritura, fichas, movimientos y tipos |
| [`p6_3_web`](p6_3_web) | Pokédex web con filtros, fichas y calculadora de tipos |
| [`p6_4_desktop`](p6_4_desktop) | Pokédex de escritorio, que pasa sola al modo sin conexión si la API falla |
| [`p6_5_android`](p6_5_android) | Pokédex Android con los datos incluidos en la app |

## Decisiones técnicas

| Decisión | Por qué |
|---|---|
| **Datos fijados a un commit** de PokéAPI, con SHA-256 | La carga es reproducible y actualizar los datos es un paso explícito |
| **Recarga en una sola transacción** | Si una fila viola una regla, la base queda como estaba |
| **Equipos en un esquema separado** del catálogo | Recargar el catálogo no borra lo que guardó el usuario |
| **Búsqueda con trigramas** (`pg_trgm`) | Encuentra "Pikachu" aunque se escriba "pikachuu" |
| **Tipos de la web generados desde OpenAPI** | Si la API cambia un campo, la web no compila |
| **Una interfaz con fuente en línea y sin conexión** | Las pantallas de escritorio y Android no necesitan saber de dónde vienen los datos |
| **Total de los listados con `count(*) OVER ()`** en la misma consulta de la página | La búsqueda difusa se ejecuta una vez y no dos. Alternativas: conteo aparte (lo anterior, el doble de trabajo) o paginación por cursor sin total (la web y las apps muestran "N resultados") |
| **`Cache-Control: public, max-age=3600`** en respuestas GET exitosas; `no-store` en `/health` | Los datos solo cambian al recargar la base. Una hora equilibra ahorro y frescura; se descartó ETag porque obliga a calcular la respuesta igual |
| **`/health` responde 503** si la base no contesta en 3 s | Un healthcheck distingue "no disponible" de un error de programación (500). Compose lo usa para que la web espere a una API sana |
| **CI sin base de datos** (GitHub Actions) | Lint, pruebas unitarias, tipos de la web y pruebas del escritorio en cada push. Las de integración necesitan la base cargada y se corren en local; Android se compila a mano porque Gradle es pesado |

### Un problema interesante

Al generar la web, cientos de peticiones simultáneas bloqueaban la API: los hilos esperaban una conexión a la base y las peticiones que ya tenían una no conseguían un hilo para devolverla. Se resolvió tomando y devolviendo la conexión en el mismo hilo, y hay una prueba con 120 peticiones concurrentes que evita que vuelva a ocurrir.

## Cómo ejecutarlo

**Requisitos:** Docker y [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env
docker compose up -d db                  # PostgreSQL en localhost:5434

cd p6_1_bd
uv sync
uv run alembic upgrade head              # crea el esquema
uv run python -m ingestion.download      # descarga los datos
uv run python -m ingestion.load          # carga el catálogo
uv run python -m ingestion.validate      # revisa la carga
cd ..

docker compose up -d --build api         # http://localhost:8000/docs
docker compose up -d --build web         # http://localhost:3000
```

La web se construye consultando la API, así que hay que levantarlas en ese orden.

**Escritorio y Android** usan además la copia sin conexión. Requieren .NET 10, y JDK 17 con el SDK de Android, respectivamente:

```bash
cd p6_2_api && uv sync && uv run python -m snapshot.export && cd ..
cd p6_4_desktop && dotnet run --project src/P6Pokedex.Desktop && cd ..
cd p6_5_android && ./gradlew assembleRelease
```

**Pruebas de la base y la API:** `uv run python -m pytest` dentro de `p6_1_bd` o `p6_2_api`. Las de integración se saltan si la base no está disponible. El escritorio se prueba con `dotnet test P6Pokedex.slnx` en `p6_4_desktop`.

**Integración continua:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) corre en cada push a `main` el lint y las pruebas que no necesitan la base (Python, web y escritorio).

## Estado

| Componente | Estado |
|---|---|
| Base de datos, API, web, escritorio y Android | Listos |
| Base preparada para Pokémon Champions: formas, objetos, naturalezas y equipos | Lista |
| App de estrategia: armador de equipos y calculadora de daño | Pendiente |

El modelo de datos está documentado en [`p6_1_bd/docs/modelo_datos.md`](p6_1_bd/docs/modelo_datos.md).

## Atribución

Los datos provienen de [PokéAPI](https://github.com/PokeAPI/pokeapi) (licencia BSD-3). Las imágenes se cargan desde el repositorio de sprites de PokéAPI y no se incluyen aquí. Pokémon y sus nombres son marcas de Nintendo, Game Freak y The Pokémon Company. Es un proyecto de aprendizaje, sin fines comerciales ni relación con esas empresas.
