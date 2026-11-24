namespace P6Pokedex.Core;

public enum SourceMode { Online, Offline, Unavailable }

/// <summary>
/// Combina las dos fuentes: usa la API si responde y, si no (o si se cae a mitad de uso),
/// cambia sola al snapshot offline. Es la pieza que diferencia a la app nativa de la web:
/// la web sin servidor no funciona; la app de escritorio sigue funcionando.
/// </summary>
public sealed class ResilientSource(ApiSource api, SnapshotSource? snapshot) : IPokedexSource
{
    public SourceMode Mode { get; private set; } = SourceMode.Unavailable;

    public bool HasSnapshot => snapshot is not null;

    public SnapshotSource? Snapshot => snapshot;

    /// <summary>Se dispara cuando cambia el modo (p. ej. la API dejó de responder).</summary>
    public event EventHandler<SourceMode>? ModeChanged;

    public string Description => Mode switch
    {
        SourceMode.Online => api.Description,
        SourceMode.Offline => snapshot!.Description,
        _ => "Sin datos: la API no responde y no hay snapshot",
    };

    /// <summary>Comprueba la API y elige el modo. Se llama al iniciar y al pulsar "Reconectar".</summary>
    public async Task<SourceMode> ConnectAsync(CancellationToken ct = default)
    {
        var online = await api.IsAvailableAsync(ct);
        SetMode(online ? SourceMode.Online : snapshot is not null ? SourceMode.Offline : SourceMode.Unavailable);
        return Mode;
    }

    /// <summary>Fuerza el modo offline (útil para probar la app sin apagar la API).</summary>
    public void UseOffline()
    {
        if (snapshot is not null) SetMode(SourceMode.Offline);
    }

    private void SetMode(SourceMode mode)
    {
        if (mode == Mode) return;
        Mode = mode;
        ModeChanged?.Invoke(this, mode);
    }

    private async Task<T> Run<T>(Func<IPokedexSource, Task<T>> call)
    {
        if (Mode == SourceMode.Online)
        {
            try
            {
                return await call(api);
            }
            catch (HttpRequestException) when (snapshot is not null)
            {
                SetMode(SourceMode.Offline); // la API se cayó: seguimos con el snapshot
            }
        }
        if (Mode == SourceMode.Offline) return await call(snapshot!);
        throw new InvalidOperationException(Description);
    }

    public Task<Page<PokemonListItem>> ListPokemonAsync(PokemonQuery query, CancellationToken ct = default) =>
        Run(s => s.ListPokemonAsync(query, ct));

    public Task<PokemonDetail?> GetPokemonAsync(string key, CancellationToken ct = default) =>
        Run(s => s.GetPokemonAsync(key, ct));

    public Task<Learnset?> GetLearnsetAsync(string key, string? versionGroup = null, CancellationToken ct = default) =>
        Run(s => s.GetLearnsetAsync(key, versionGroup, ct));

    public Task<IReadOnlyList<Ref>> GetTypesAsync(CancellationToken ct = default) =>
        Run(s => s.GetTypesAsync(ct));

    public Task<TypeEfficacy> GetEfficacyAsync(CancellationToken ct = default) =>
        Run(s => s.GetEfficacyAsync(ct));
}
