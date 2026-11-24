namespace P6Pokedex.Core;

/// <summary>
/// Fuente de datos de la Pokédex. Dos implementaciones con el mismo contrato:
/// <see cref="ApiSource"/> (online, API de P6.2) y <see cref="SnapshotSource"/> (offline, SQLite).
/// La interfaz no sabe de dónde vienen los datos: los ViewModels tampoco.
/// </summary>
public interface IPokedexSource
{
    /// <summary>Nombre visible de la fuente (para la barra de estado).</summary>
    string Description { get; }

    Task<Page<PokemonListItem>> ListPokemonAsync(PokemonQuery query, CancellationToken ct = default);

    /// <returns>null si no existe.</returns>
    Task<PokemonDetail?> GetPokemonAsync(string key, CancellationToken ct = default);

    /// <param name="versionGroup">null = el juego más reciente en que el Pokémon tiene movimientos.</param>
    /// <returns>null si el Pokémon no existe o no tiene movimientos en ese juego.</returns>
    Task<Learnset?> GetLearnsetAsync(string key, string? versionGroup = null, CancellationToken ct = default);

    Task<IReadOnlyList<Ref>> GetTypesAsync(CancellationToken ct = default);

    Task<TypeEfficacy> GetEfficacyAsync(CancellationToken ct = default);
}
