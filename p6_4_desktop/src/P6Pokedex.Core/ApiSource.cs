using System.Net;
using System.Net.Http.Json;

namespace P6Pokedex.Core;

/// <summary>Fuente online: la API REST de P6.2.</summary>
public sealed class ApiSource(HttpClient http) : IPokedexSource
{
    private const string Lang = "es";

    public string Description => $"API · {http.BaseAddress}";

    /// <summary>true si la API responde a /health (timeout corto: decide online/offline).</summary>
    public async Task<bool> IsAvailableAsync(CancellationToken ct = default)
    {
        try
        {
            using var cts = CancellationTokenSource.CreateLinkedTokenSource(ct);
            cts.CancelAfter(TimeSpan.FromSeconds(2));
            using var resp = await http.GetAsync("health", cts.Token);
            return resp.IsSuccessStatusCode;
        }
        catch (Exception e) when (e is HttpRequestException or OperationCanceledException)
        {
            return false;
        }
    }

    public async Task<Page<PokemonListItem>> ListPokemonAsync(PokemonQuery query, CancellationToken ct = default)
    {
        var qs = new List<string>
        {
            $"lang={Lang}",
            $"limit={query.Limit}",
            $"offset={query.Offset}",
            $"include_forms={(query.IncludeForms ? "true" : "false")}",
            $"sort={SortParam(query.Sort)}",
        };
        if (!string.IsNullOrWhiteSpace(query.Q)) qs.Add($"q={Uri.EscapeDataString(query.Q.Trim())}");
        if (!string.IsNullOrEmpty(query.Type)) qs.Add($"type={Uri.EscapeDataString(query.Type)}");
        if (query.Generation is { } gen) qs.Add($"generation={gen}");

        return await GetAsync<Page<PokemonListItem>>($"pokemon?{string.Join('&', qs)}", ct)
               ?? new Page<PokemonListItem>([], 0, query.Limit, query.Offset);
    }

    public Task<PokemonDetail?> GetPokemonAsync(string key, CancellationToken ct = default) =>
        GetAsync<PokemonDetail>($"pokemon/{Uri.EscapeDataString(key)}?lang={Lang}", ct);

    public Task<Learnset?> GetLearnsetAsync(string key, string? versionGroup = null, CancellationToken ct = default)
    {
        var url = $"pokemon/{Uri.EscapeDataString(key)}/moves?lang={Lang}";
        if (versionGroup is not null) url += $"&version_group={Uri.EscapeDataString(versionGroup)}";
        return GetAsync<Learnset>(url, ct);
    }

    public async Task<IReadOnlyList<Ref>> GetTypesAsync(CancellationToken ct = default) =>
        await GetAsync<List<Ref>>($"types?lang={Lang}", ct) ?? [];

    public async Task<TypeEfficacy> GetEfficacyAsync(CancellationToken ct = default) =>
        await GetAsync<TypeEfficacy>($"types/efficacy?lang={Lang}", ct)
        ?? throw new InvalidOperationException("La API no devolvió la tabla de tipos");

    /// <summary>GET tipado. 404 → null; otros errores → excepción (la decide quien llama).</summary>
    private async Task<T?> GetAsync<T>(string url, CancellationToken ct) where T : class
    {
        using var resp = await http.GetAsync(url, ct);
        if (resp.StatusCode == HttpStatusCode.NotFound) return null;
        resp.EnsureSuccessStatusCode();
        return await resp.Content.ReadFromJsonAsync<T>(JsonDefaults.Options, ct);
    }

    private static string SortParam(PokemonSort sort) => sort switch
    {
        PokemonSort.Name => "name",
        PokemonSort.BaseTotal => "base_total",
        _ => "dex",
    };
}
