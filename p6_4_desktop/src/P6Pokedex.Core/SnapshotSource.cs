using System.Globalization;
using System.Text.Json;
using Microsoft.Data.Sqlite;

namespace P6Pokedex.Core;

/// <summary>
/// Fuente offline: snapshot SQLite generado por p6_2_api/snapshot/export.py.
///
/// Las fichas y los items del listado vienen como el JSON exacto de la API. La búsqueda y el
/// orden del listado se replican aquí sobre un índice en memoria (1.351 filas) con la misma
/// semántica que la API: coincidencia exacta > prefijo > similitud de trigramas (pg_trgm).
/// Los learnsets se arman desde tablas normalizadas con el mismo orden que la API.
/// </summary>
public sealed class SnapshotSource : IPokedexSource
{
    /// <summary>Orden de diccionario español (á junto a a, ñ después de n), como la API.</summary>
    public static readonly StringComparer SpanishOrder =
        StringComparer.Create(CultureInfo.GetCultureInfo("es"), ignoreCase: false);

    private readonly string _connectionString;
    private readonly List<IndexRow> _index;
    private readonly Dictionary<int, Ref> _allTypes;

    public IReadOnlyDictionary<string, string> Meta { get; }

    public string Description => $"Snapshot offline · datos del {ExportedAt.ToLocalTime():yyyy-MM-dd}";

    public DateTimeOffset ExportedAt =>
        Meta.TryGetValue("exported_at", out var v) && DateTimeOffset.TryParse(v, out var d) ? d : default;

    private sealed record IndexRow(
        int Id, string Identifier, int SpeciesId, bool IsDefault, int Generation, int BaseTotal,
        string Name, string NameEn, string Type1, string? Type2, string ListJson);

    public SnapshotSource(string path)
    {
        if (!File.Exists(path)) throw new FileNotFoundException("No existe el snapshot", path);
        _connectionString = new SqliteConnectionStringBuilder
        {
            DataSource = path,
            Mode = SqliteOpenMode.ReadOnly,
        }.ToString();

        using var conn = Open();
        Meta = Query(conn, "SELECT key, value FROM meta", r => (r.GetString(0), r.GetString(1)))
            .ToDictionary(x => x.Item1, x => x.Item2);
        _index = Query(conn,
            @"SELECT id, identifier, species_id, is_default, generation, base_total, name, name_en,
                      type_1, type_2, list_json FROM pokemon",
            r => new IndexRow(r.GetInt32(0), r.GetString(1), r.GetInt32(2), r.GetInt32(3) == 1,
                r.GetInt32(4), r.GetInt32(5), r.GetString(6), r.GetString(7), r.GetString(8),
                r.IsDBNull(9) ? null : r.GetString(9), r.GetString(10)));
        _allTypes = Document<List<Ref>>(conn, "all_types").ToDictionary(t => t.Id);
    }

    public Task<Page<PokemonListItem>> ListPokemonAsync(PokemonQuery query, CancellationToken ct = default)
    {
        var q = string.IsNullOrWhiteSpace(query.Q) ? null : query.Q.Trim();

        var candidates = _index
            .Where(p => query.IncludeForms || p.IsDefault)
            .Where(p => query.Type is null || p.Type1 == query.Type || p.Type2 == query.Type)
            .Where(p => query.Generation is null || p.Generation == query.Generation)
            .Select(p => (Row: p, Match: q is null ? null : Match(p, q)))
            .Where(x => q is null || x.Match is not null)
            .ToList();

        // Primero relevancia (si hay búsqueda), luego el criterio elegido: igual que la API.
        var relevance = candidates
            .OrderByDescending(x => x.Match?.Exact ?? false)
            .ThenByDescending(x => x.Match?.Prefix ?? false)
            .ThenByDescending(x => x.Match?.Score ?? 0);
        var ordered = query.Sort switch
        {
            PokemonSort.Name => relevance
                .ThenBy(x => x.Row.Name, SpanishOrder).ThenBy(x => x.Row.Id),
            PokemonSort.BaseTotal => relevance
                .ThenByDescending(x => x.Row.BaseTotal).ThenBy(x => x.Row.SpeciesId).ThenBy(x => x.Row.Id),
            _ => relevance
                .ThenBy(x => x.Row.SpeciesId).ThenByDescending(x => x.Row.IsDefault).ThenBy(x => x.Row.Id),
        };

        var items = ordered
            .Skip(query.Offset).Take(query.Limit)
            .Select(x => JsonSerializer.Deserialize<PokemonListItem>(x.Row.ListJson, JsonDefaults.Options)!)
            .ToList();
        return Task.FromResult(new Page<PokemonListItem>(items, candidates.Count, query.Limit, query.Offset));
    }

    private sealed record SearchMatch(bool Exact, bool Prefix, double Score);

    /// <summary>Misma regla que la API: algún término contiene el texto o se parece por trigramas.</summary>
    private static SearchMatch? Match(IndexRow p, string q)
    {
        string[] terms = [p.Name, p.NameEn, p.Identifier];
        var scores = terms.Select(t => Trigram.Similarity(t, q)).ToArray();
        var contains = terms.Any(t => t.Contains(q, StringComparison.OrdinalIgnoreCase));
        if (!contains && scores.All(s => s < Trigram.DefaultThreshold)) return null;
        return new SearchMatch(
            Exact: terms.Any(t => string.Equals(t, q, StringComparison.OrdinalIgnoreCase)),
            Prefix: terms.Any(t => t.StartsWith(q, StringComparison.OrdinalIgnoreCase)),
            Score: scores.Max());
    }

    public Task<PokemonDetail?> GetPokemonAsync(string key, CancellationToken ct = default)
    {
        using var conn = Open();
        var (where, value) = KeyFilter(key);
        var json = Query(conn, $"SELECT detail_json FROM pokemon WHERE {where} = $key",
            r => r.GetString(0), ("$key", value)).FirstOrDefault();
        return Task.FromResult(json is null ? null : JsonSerializer.Deserialize<PokemonDetail>(json, JsonDefaults.Options));
    }

    public Task<Learnset?> GetLearnsetAsync(string key, string? versionGroup = null, CancellationToken ct = default)
    {
        using var conn = Open();
        var (where, value) = KeyFilter(key);
        var pokemonId = Query(conn, $"SELECT id FROM pokemon WHERE {where} = $key",
            r => (int?)r.GetInt32(0), ("$key", value)).FirstOrDefault();
        if (pokemonId is null) return Task.FromResult<Learnset?>(null);

        var available = Query(conn,
            @"SELECT vg.identifier FROM version_groups vg
               WHERE EXISTS (SELECT 1 FROM pokemon_moves pm
                             WHERE pm.version_group_id = vg.id AND pm.pokemon_id = $id)
               ORDER BY vg.sort_order DESC",
            r => r.GetString(0), ("$id", pokemonId));
        if (available.Count == 0)
            return Task.FromResult<Learnset?>(new Learnset(pokemonId.Value, "", [], []));

        var chosen = versionGroup ?? available[0];
        if (!available.Contains(chosen)) return Task.FromResult<Learnset?>(null);

        // SQLite ordena texto byte a byte; el orden por nombre se hace en C# con la colación
        // española, igual que la API (COLLATE "es-x-icu").
        var moves = Query(conn,
            @"SELECT m.id, m.identifier, m.name, m.type_id, m.damage_class, m.power, m.accuracy,
                      m.pp, lm.identifier, pm.level, lm.id
               FROM pokemon_moves pm
               JOIN version_groups vg ON vg.id = pm.version_group_id
               JOIN moves m ON m.id = pm.move_id
               JOIN learn_methods lm ON lm.id = pm.learn_method_id
               WHERE pm.pokemon_id = $id AND vg.identifier = $vg",
            r => (MethodId: r.GetInt32(10), Move: new LearnsetMove(
                new Ref(r.GetInt32(0), r.GetString(1), r.GetString(2)),
                TypeRef(r.GetInt32(3)),
                r.GetString(4),
                r.IsDBNull(5) ? null : r.GetInt32(5),
                r.IsDBNull(6) ? null : r.GetInt32(6),
                r.IsDBNull(7) ? null : r.GetInt32(7),
                r.GetString(8),
                r.GetInt32(9))),
            ("$id", pokemonId), ("$vg", chosen))
            .OrderBy(x => x.MethodId).ThenBy(x => x.Move.Level).ThenBy(x => x.Move.Move.Name, SpanishOrder)
            .Select(x => x.Move)
            .ToList();

        return Task.FromResult<Learnset?>(new Learnset(pokemonId.Value, chosen, available, moves));
    }

    public Task<IReadOnlyList<Ref>> GetTypesAsync(CancellationToken ct = default)
    {
        using var conn = Open();
        return Task.FromResult<IReadOnlyList<Ref>>(Document<List<Ref>>(conn, "types"));
    }

    public Task<TypeEfficacy> GetEfficacyAsync(CancellationToken ct = default)
    {
        using var conn = Open();
        return Task.FromResult(Document<TypeEfficacy>(conn, "efficacy"));
    }

    // ------------------------------------------------------------------ utilidades

    private Ref TypeRef(int id) =>
        _allTypes.TryGetValue(id, out var t) ? t : new Ref(id, "unknown", "???");

    private static (string Column, object Value) KeyFilter(string key) =>
        int.TryParse(key, out var id) ? ("id", id) : ("identifier", key.ToLowerInvariant());

    private SqliteConnection Open()
    {
        var conn = new SqliteConnection(_connectionString);
        conn.Open();
        return conn;
    }

    private static T Document<T>(SqliteConnection conn, string key)
    {
        var json = Query(conn, "SELECT json FROM documents WHERE key = $key", r => r.GetString(0), ("$key", key))
            .Single();
        return JsonSerializer.Deserialize<T>(json, JsonDefaults.Options)!;
    }

    private static List<T> Query<T>(
        SqliteConnection conn, string sql, Func<SqliteDataReader, T> map, params (string, object)[] args)
    {
        using var cmd = conn.CreateCommand();
        cmd.CommandText = sql;
        foreach (var (name, value) in args) cmd.Parameters.AddWithValue(name, value);
        using var reader = cmd.ExecuteReader();
        var result = new List<T>();
        while (reader.Read()) result.Add(map(reader));
        return result;
    }
}
