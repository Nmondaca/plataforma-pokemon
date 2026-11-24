using System.Globalization;
using Avalonia.Media;
using Avalonia.Media.Imaging;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using P6Pokedex.Core;
using P6Pokedex.Desktop.Converters;
using P6Pokedex.Desktop.Services;

namespace P6Pokedex.Desktop.ViewModels;

/// <summary>Ficha de un Pokémon, con navegación a evoluciones/formas y learnset por juego.</summary>
public partial class PokemonDetailViewModel(IPokedexSource source, SpriteLoader sprites) : ViewModelBase
{
    private static readonly CultureInfo Es = CultureInfo.GetCultureInfo("es-CL");
    private const double MaxStat = 255;
    private CancellationTokenSource? _loadCts;
    private bool _suppressVersionReload;

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(HasDetail), nameof(Title), nameof(DexNumber), nameof(FormLabel),
        nameof(Category), nameof(Stats), nameof(MatchupGroups), nameof(Facts), nameof(Abilities),
        nameof(EvolutionStages), nameof(Varieties), nameof(HasVarieties), nameof(EvolvesText),
        nameof(HeaderBrush))]
    public partial PokemonDetail? Detail { get; set; }

    [ObservableProperty] public partial Bitmap? Artwork { get; set; }
    [ObservableProperty] public partial bool ArtworkMissing { get; set; }
    [ObservableProperty] public partial bool IsLoading { get; set; }
    [ObservableProperty] public partial string? Error { get; set; }

    [ObservableProperty] public partial IReadOnlyList<VersionGroupOption> VersionGroups { get; set; } = [];
    [ObservableProperty] public partial VersionGroupOption? SelectedVersionGroup { get; set; }
    [ObservableProperty] public partial IReadOnlyList<LearnsetGroup> LearnsetGroups { get; set; } = [];
    [ObservableProperty] public partial bool IsLoadingMoves { get; set; }

    public bool HasDetail => Detail is not null;
    public string Title => Detail?.Name ?? "";
    public string DexNumber => Detail is null ? "" : Presentation.DexNumber(Detail.SpeciesId);

    public string? FormLabel => Detail is { IsDefault: false } d
        ? Presentation.FormLabel(d.Identifier, d.Varieties.FirstOrDefault(v => v.IsDefault)?.Identifier ?? d.Identifier)
        : null;

    public string? Category => Detail switch
    {
        null => null,
        { IsLegendary: true } => "LEGENDARIO",
        { IsMythical: true } => "SINGULAR",
        { IsBaby: true } => "BEBÉ",
        _ => null,
    };

    public IBrush HeaderBrush => TypeBrushConverter.Brush(Detail?.Types.FirstOrDefault()?.Identifier);

    public IReadOnlyList<StatRow> Stats => Detail is null ? [] :
    [
        .. Detail.Stats.Select(s => new StatRow(
            Presentation.StatLabels.GetValueOrDefault(s.Identifier, s.Identifier), s.BaseStat, s.BaseStat / MaxStat)),
        new StatRow("Total", Detail.BaseTotal, null),
    ];

    public IReadOnlyList<Presentation.MatchupGroup> MatchupGroups =>
        Detail is null ? [] : Presentation.GroupMatchups(Detail.DefensiveMatchups);

    public IReadOnlyList<Fact> Facts => Detail is not { } d ? [] :
    [
        new("Altura", $"{d.HeightM.ToString("0.#", Es)} m"),
        new("Peso", $"{d.WeightKg.ToString("0.#", Es)} kg"),
        new("Generación", d.Generation.ToString()),
        new("Ratio de captura", d.CaptureRate.ToString()),
        new("Género", d.FemaleRatio is { } f
            ? $"{(100 - f * 100).ToString("0.#", Es)}% ♂ · {(f * 100).ToString("0.#", Es)}% ♀"
            : "Sin género"),
    ];

    public IReadOnlyList<AbilityRow> Abilities =>
        Detail?.Abilities.Select(a => new AbilityRow(a.Ability.Name, a.IsHidden)).ToList() ?? [];

    public IReadOnlyList<IReadOnlyList<EvolutionButton>> EvolutionStages => Detail is null ? [] :
        Presentation.EvolutionStages(Detail.EvolutionChain)
            .Select((stage, i) => (IReadOnlyList<EvolutionButton>)stage
                .Select(n => new EvolutionButton(n.DefaultPokemonId, n.Name, n.SpeciesId == Detail.SpeciesId, i > 0))
                .ToList())
            .ToList();

    public string? EvolvesText => Detail is { EvolutionChain.Count: <= 1 } ? "No evoluciona." : null;

    public IReadOnlyList<VarietyButton> Varieties => Detail is null ? [] :
        Detail.Varieties.Select(v => new VarietyButton(
            v.Id,
            Presentation.FormLabel(v.Identifier, Detail.Varieties.First(x => x.IsDefault).Identifier),
            v.Id == Detail.Id)).ToList();

    public bool HasVarieties => Detail?.Varieties.Count > 1;

    /// <summary>Carga la ficha y el learnset del juego más reciente.</summary>
    public async Task LoadAsync(string key)
    {
        _loadCts?.Cancel();
        var cts = _loadCts = new CancellationTokenSource();
        IsLoading = true;
        Error = null;
        try
        {
            var detailTask = source.GetPokemonAsync(key, cts.Token);
            var learnsetTask = source.GetLearnsetAsync(key, null, cts.Token);
            var detail = await detailTask;
            var learnset = await learnsetTask;
            if (cts.IsCancellationRequested) return;
            if (detail is null)
            {
                Error = $"No existe el Pokémon '{key}'.";
                return;
            }
            Detail = detail;
            ApplyLearnset(learnset);
            Artwork = null;
            ArtworkMissing = false;
            Artwork = await sprites.LoadAsync(detail.Sprites.OfficialArtwork, 240, cts.Token);
            ArtworkMissing = Artwork is null;
        }
        catch (OperationCanceledException)
        {
            // otra ficha pedida antes de terminar
        }
        catch (Exception e) when (e is HttpRequestException or InvalidOperationException)
        {
            Error = e.Message;
        }
        finally
        {
            if (_loadCts == cts) IsLoading = false;
        }
    }

    /// <summary>Clic en una evolución o forma.</summary>
    [RelayCommand]
    private Task ShowPokemonAsync(int id) => LoadAsync(id.ToString());

    partial void OnSelectedVersionGroupChanged(VersionGroupOption? value)
    {
        if (!_suppressVersionReload && value is not null && Detail is not null)
            _ = LoadLearnsetAsync(value.Identifier);
    }

    private async Task LoadLearnsetAsync(string versionGroup)
    {
        IsLoadingMoves = true;
        try
        {
            ApplyLearnset(await source.GetLearnsetAsync(Detail!.Id.ToString(), versionGroup));
        }
        catch (Exception e) when (e is HttpRequestException or InvalidOperationException)
        {
            Error = e.Message;
        }
        finally
        {
            IsLoadingMoves = false;
        }
    }

    private void ApplyLearnset(Learnset? learnset)
    {
        _suppressVersionReload = true;
        VersionGroups = learnset?.AvailableVersionGroups
            .Select(vg => new VersionGroupOption(vg, Presentation.TitleCase(vg))).ToList() ?? [];
        SelectedVersionGroup = VersionGroups.FirstOrDefault(v => v.Identifier == learnset?.VersionGroup);
        _suppressVersionReload = false;

        LearnsetGroups = learnset is null ? [] : learnset.Moves
            .GroupBy(m => m.Method)
            .Select(g => new LearnsetGroup(
                Presentation.LearnMethodLabels.GetValueOrDefault(g.Key, Presentation.TitleCase(g.Key)),
                g.Key == "level-up",
                g.Select(m => new LearnsetRow(
                    m.Level == 0 ? "—" : m.Level.ToString(),
                    m.Move.Name,
                    m.Type,
                    Presentation.DamageClassLabels.GetValueOrDefault(m.DamageClass, m.DamageClass),
                    m.Power?.ToString() ?? "—",
                    m.Accuracy is { } a ? $"{a}%" : "—",
                    m.Pp?.ToString() ?? "—")).ToList()))
            .ToList();
    }
}

public sealed record StatRow(string Label, int Value, double? Fraction)
{
    public bool IsTotal => Fraction is null;
    public double Percent => (Fraction ?? 0) * 100;

    public IBrush BarBrush => Value switch
    {
        < 50 => Brushes.IndianRed,
        < 80 => Brushes.Orange,
        < 100 => Brushes.Gold,
        < 130 => Brushes.YellowGreen,
        _ => Brushes.MediumSeaGreen,
    };
}

public sealed record Fact(string Label, string Value);

public sealed record AbilityRow(string Name, bool IsHidden);

public sealed record EvolutionButton(int PokemonId, string Name, bool IsCurrent, bool ShowArrow);

public sealed record VarietyButton(int PokemonId, string Label, bool IsCurrent);

public sealed record VersionGroupOption(string Identifier, string Name);

public sealed record LearnsetGroup(string Title, bool ShowLevel, IReadOnlyList<LearnsetRow> Rows)
{
    public string Header => $"{Title} ({Rows.Count})";
}

public sealed record LearnsetRow(
    string Level, string Name, Ref Type, string DamageClass, string Power, string Accuracy, string Pp);
