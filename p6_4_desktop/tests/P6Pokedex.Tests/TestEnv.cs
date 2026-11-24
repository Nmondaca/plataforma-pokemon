using P6Pokedex.Core;

namespace P6Pokedex.Tests;

/// <summary>Recursos externos de los tests de integración (se omiten si no están).</summary>
public static class TestEnv
{
    public static readonly string ApiUrl =
        Environment.GetEnvironmentVariable("P6_API_URL") ?? "http://localhost:8000/";

    /// <summary>Busca data/pokedex_snapshot.sqlite subiendo desde la carpeta de los tests.</summary>
    public static string? SnapshotPath
    {
        get
        {
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir is not null; dir = dir.Parent)
            {
                var candidate = Path.Combine(dir.FullName, "data", "pokedex_snapshot.sqlite");
                if (File.Exists(candidate)) return candidate;
            }
            return null;
        }
    }

    private static readonly Lazy<SnapshotSource?> LazySnapshot =
        new(() => SnapshotPath is { } p ? new SnapshotSource(p) : null);

    public static SnapshotSource RequireSnapshot()
    {
        Skip.If(LazySnapshot.Value is null,
            "Falta data/pokedex_snapshot.sqlite (uv run python -m snapshot.export en p6_2_api)");
        return LazySnapshot.Value!;
    }

    public static HttpClient NewHttp() => new() { BaseAddress = new Uri(ApiUrl) };

    public static async Task<ApiSource> RequireApiAsync()
    {
        var api = new ApiSource(NewHttp());
        Skip.IfNot(await api.IsAvailableAsync(), $"La API no responde en {ApiUrl}");
        return api;
    }
}
