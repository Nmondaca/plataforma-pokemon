"""Tests de integración de la API contra la base de P6.1. Se omiten si Postgres no responde."""

import unicodedata
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.config import CONNINFO
from app.main import app


@pytest.fixture(scope="module")
def client():
    try:
        psycopg.connect(CONNINFO, connect_timeout=3).close()
    except psycopg.OperationalError:
        pytest.skip("Postgres no disponible (docker compose up -d en la raíz de P6)")
    with TestClient(app) as test_client:
        yield test_client


def test_health_reports_last_load(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["data"]["pokeapi_ref"]


@pytest.mark.parametrize(("query", "expected"), [
    ("pikachuu", "pikachu"),   # typo
    ("garchom", "garchomp"),   # incompleto
    ("Dracaufeu", None),       # francés: no se busca en otros idiomas
    ("Glurak", None),          # alemán
])
def test_fuzzy_search(client, query, expected):
    items = client.get("/pokemon", params={"q": query}).json()["items"]
    if expected is None:
        assert all(i["identifier"] != "charizard" for i in items)
    else:
        assert items[0]["identifier"] == expected


def test_search_in_spanish_name(client):
    items = client.get("/moves", params={"q": "terremoto"}).json()["items"]
    assert items[0]["identifier"] == "earthquake"


def test_list_excludes_forms_by_default(client):
    default = client.get("/pokemon", params={"q": "charizard"}).json()
    forms = client.get("/pokemon", params={"q": "charizard", "include_forms": True}).json()
    assert [i["identifier"] for i in default["items"]][:1] == ["charizard"]
    assert {"charizard-mega-x", "charizard-mega-y"} <= {i["identifier"] for i in forms["items"]}


def test_pagination_is_consistent(client):
    first = client.get("/pokemon", params={"limit": 10, "offset": 0}).json()
    second = client.get("/pokemon", params={"limit": 10, "offset": 10}).json()
    assert first["total"] == second["total"] == 1025  # una variedad por defecto por especie
    assert first["items"][0]["identifier"] == "bulbasaur"
    assert not {i["id"] for i in first["items"]} & {i["id"] for i in second["items"]}


def test_filter_by_type_and_generation(client):
    body = client.get("/pokemon", params={"type": "fire", "generation": 1, "limit": 200}).json()
    names = {i["identifier"] for i in body["items"]}
    assert {"charmander", "vulpix", "moltres"} <= names
    assert all(any(t["identifier"] == "fire" for t in i["types"]) for i in body["items"])


def test_pokemon_detail(client):
    body = client.get("/pokemon/charizard").json()
    assert body["name"] == "Charizard"
    assert [t["identifier"] for t in body["types"]] == ["fire", "flying"]
    assert body["base_total"] == 534
    assert body["female_ratio"] == 0.125
    assert [e["identifier"] for e in body["evolution_chain"]] == [
        "charmander", "charmeleon", "charizard"]
    rock = next(m for m in body["defensive_matchups"] if m["type"]["identifier"] == "rock")
    ground = next(m for m in body["defensive_matchups"] if m["type"]["identifier"] == "ground")
    assert (rock["multiplier"], ground["multiplier"]) == (4.0, 0.0)


def test_detail_by_id_equals_detail_by_identifier(client):
    assert client.get("/pokemon/25").json() == client.get("/pokemon/pikachu").json()


def test_language_fallback_to_english(client):
    """3 habilidades recientes no tienen nombre en español en PokéAPI."""
    assert client.get("/abilities/fire-mane", params={"lang": "es"}).json()["name"] == "Fire Mane"
    assert client.get("/types", params={"lang": "es"}).json()[0]["name"] == "Normal"
    assert client.get("/pokemon/charizard", params={"lang": "en"}).json()["genus"] == (
        "Flame Pokémon")


def test_learnset_defaults_to_latest_game(client):
    body = client.get("/pokemon/garchomp/moves").json()
    assert body["version_group"] == body["available_version_groups"][0]
    assert any(m["move"]["identifier"] == "earthquake" for m in body["moves"])


def test_learnset_unknown_game_is_404(client):
    assert client.get("/pokemon/garchomp/moves", params={"version_group": "red-blue"}
                      ).status_code == 404


def test_move_with_normalized_accuracy(client):
    """tachyon-cutter trae accuracy = 0 en la fuente; la ingesta lo normaliza a NULL."""
    assert client.get("/moves/tachyon-cutter").json()["accuracy"] is None


def test_type_matchups(client):
    body = client.get("/types/matchups", params={"types": "grass,ice"}).json()
    fire = next(m for m in body["matchups"] if m["type"]["identifier"] == "fire")
    assert fire["multiplier"] == 4.0


@pytest.mark.parametrize("types", ["fire,fire", "fire,water,grass", "", "shadow"])
def test_type_matchups_rejects_invalid(client, types):
    assert client.get("/types/matchups", params={"types": types}).status_code in (404, 422)


@pytest.mark.parametrize("url", ["/pokemon/missingno", "/moves/9999", "/abilities/nope"])
def test_not_found(client, url):
    assert client.get(url).status_code == 404


def test_wildcards_in_search_are_literal(client):
    assert client.get("/pokemon", params={"q": "%"}).json()["total"] == 0


def test_db_connection_is_not_exposed_as_parameter(client):
    """@uses_db oculta `conn` de la firma: no debe aparecer como query param en OpenAPI."""
    spec = client.get("/openapi.json").json()
    for path in spec["paths"].values():
        for operation in path.values():
            assert all(p["name"] != "conn" for p in operation.get("parameters", []))


def test_many_concurrent_requests_do_not_deadlock(client):
    """Regresión: con Depends(get_conn) + yield, más peticiones simultáneas que hilos del
    threadpool dejaban el pool bloqueado hasta el timeout (500 en el build de la web)."""
    urls = [f"/pokemon/{i}/moves" for i in range(1, 121)]
    with ThreadPoolExecutor(max_workers=120) as executor:
        statuses = list(executor.map(lambda u: client.get(u).status_code, urls))
    assert statuses == [200] * len(urls)


def test_names_sort_like_a_spanish_dictionary(client):
    """Regresión: con la colación de Alpine (musl) el orden era byte a byte y "Ráfaga Escamas"
    quedaba después de "Roca Afilada". Ahora las tildes no alteran el orden."""

    def without_accents(text: str) -> str:
        return "".join(c for c in unicodedata.normalize("NFD", text)
                       if not unicodedata.combining(c)).casefold()

    moves = client.get("/pokemon/garchomp/moves", params={"version_group": "scarlet-violet"}).json()
    names = [m["move"]["name"] for m in moves["moves"] if m["method"] == "machine"]
    assert "Ráfaga Escamas" in names
    assert names == sorted(names, key=without_accents)
