using System.Collections.ObjectModel;
using Avalonia.Media.Imaging;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using P6Pokedex.Core;
using P6Pokedex.Desktop.Services;

namespace P6Pokedex.Desktop.ViewModels;

/// <summary>Listado con búsqueda (debounce), filtros y carga incremental; panel de detalle.</summary>
public partial class PokedexViewModel : ViewModelBase
{
    private const int PageSize = 60;
    private static readonly TimeSpan Debounce = TimeSpan.FromMilliseconds(300);

    private readonly IPokedexSource _source;
    private readonly SpriteLoader _sprites;
    private CancellationTokenSource? _searchCts;

    public PokedexViewModel(IPokedexSource source, SpriteLoader sprites)
    {
        _source = source;
        _sprites = sprites;
        Detail = new PokemonDetailViewModel(source, sprites);
    }

    public PokemonDetailViewModel Detail { get; }

    public ObservableCollection<PokemonItemViewModel> Items { get; } = [];

    public ObservableCollection<TypeOption> TypeOptions { get; } = [TypeOption.All];

    public IReadOnlyList<GenerationOption> GenerationOptions { get; } =
        [new(null, "Todas las generaciones"), .. Enumerable.Range(1, 9).Select(g => new GenerationOption(g, $"Generación {g}"))];

    public IReadOnlyList<SortOption> SortOptions { get; } =
    [
        new(PokemonSort.Dex, "N.º Pokédex"), new(PokemonSort.Name, "Nombre"),
        new(PokemonSort.BaseTotal, "Total de stats"),
    ];

    [ObservableProperty] public partial string SearchText { get; set; } = "";
    [ObservableProperty] public partial TypeOption SelectedType { get; set; } = TypeOption.All;
    [ObservableProperty] public partial GenerationOption? SelectedGeneration { get; set; }
    [ObservableProperty] public partial SortOption? SelectedSort { get; set; }
    [ObservableProperty] public partial bool IncludeForms { get; set; }
    [ObservableProperty] public partial int Total { get; set; }
    [ObservableProperty] public partial bool IsLoading { get; set; }
    [ObservableProperty] public partial string? Error { get; set; }

    [ObservableProperty] public partial PokemonItemViewModel? SelectedItem { get; set; }

    public string ResultsLabel => $"{Total} resultado{(Total == 1 ? "" : "s")}";

    public bool CanLoadMore => Items.Count < Total;

    /// <summary>Carga inicial: tipos para el filtro y primera página.</summary>
    public async Task InitializeAsync()
    {
        try
        {
            foreach (var t in await _source.GetTypesAsync()) TypeOptions.Add(new TypeOption(t.Identifier, t.Name));
        }
        catch (Exception e) when (e is HttpRequestException or InvalidOperationException)
        {
            Error = e.Message;
        }
        SelectedGeneration = GenerationOptions[0];
        SelectedSort = SortOptions[0];
        await ReloadAsync();
    }

    // Cambios de filtro → recarga. La búsqueda espera a que el usuario deje de escribir.
    partial void OnSearchTextChanged(string value) => _ = ReloadAsync(Debounce);
    partial void OnSelectedTypeChanged(TypeOption value) => _ = ReloadAsync();
    partial void OnSelectedGenerationChanged(GenerationOption? value) => _ = ReloadAsync();
    partial void OnSelectedSortChanged(SortOption? value) => _ = ReloadAsync();
    partial void OnIncludeFormsChanged(bool value) => _ = ReloadAsync();

    partial void OnSelectedItemChanged(PokemonItemViewModel? value)
    {
        if (value is not null) _ = Detail.LoadAsync(value.Id.ToString());
    }

    private PokemonQuery Query(int offset) => new(
        Q: string.IsNullOrWhiteSpace(SearchText) ? null : SearchText,
        Type: SelectedType.Identifier,
        Generation: SelectedGeneration?.Value,
        IncludeForms: IncludeForms,
        Sort: SelectedSort?.Value ?? PokemonSort.Dex,
        Limit: PageSize,
        Offset: offset);

    /// <summary>
    /// Recarga desde la primera página. Cada recarga cancela la anterior: si el usuario escribe
    /// rápido, solo se aplica el resultado de la última búsqueda.
    /// </summary>
    public async Task ReloadAsync(TimeSpan? delay = null)
    {
        _searchCts?.Cancel();
        var cts = _searchCts = new CancellationTokenSource();
        try
        {
            if (delay is { } d) await Task.Delay(d, cts.Token);
            IsLoading = true;
            Error = null;
            var page = await _source.ListPokemonAsync(Query(0), cts.Token);
            if (cts.IsCancellationRequested) return;
            Items.Clear();
            Append(page);
        }
        catch (OperationCanceledException)
        {
            // reemplazada por una búsqueda más reciente
        }
        catch (Exception e) when (e is HttpRequestException or InvalidOperationException)
        {
            Error = e.Message;
        }
        finally
        {
            if (_searchCts == cts) IsLoading = false;
        }
    }

    [RelayCommand]
    private async Task LoadMoreAsync()
    {
        if (!CanLoadMore || IsLoading) return;
        IsLoading = true;
        try
        {
            Append(await _source.ListPokemonAsync(Query(Items.Count)));
        }
        catch (Exception e) when (e is HttpRequestException or InvalidOperationException)
        {
            Error = e.Message;
        }
        finally
        {
            IsLoading = false;
        }
    }

    private void Append(Page<PokemonListItem> page)
    {
        foreach (var item in page.Items)
        {
            var vm = new PokemonItemViewModel(item);
            Items.Add(vm);
            _ = vm.LoadSpriteAsync(_sprites);
        }
        Total = page.Total;
        OnPropertyChanged(nameof(ResultsLabel));
        OnPropertyChanged(nameof(CanLoadMore));
    }
}

public sealed record TypeOption(string? Identifier, string Name)
{
    public static readonly TypeOption All = new(null, "Todos los tipos");
}

public sealed record GenerationOption(int? Value, string Name);

public sealed record SortOption(PokemonSort Value, string Name);

/// <summary>Fila del listado: datos del item + miniatura cargada en segundo plano.</summary>
public partial class PokemonItemViewModel(PokemonListItem item) : ViewModelBase
{
    public int Id => item.Id;
    public string Name => item.Name;
    public string DexNumber => Presentation.DexNumber(item.SpeciesId);
    public string? FormLabel => item.IsDefault ? null : Presentation.TitleCase(item.Identifier);
    public IReadOnlyList<Ref> Types => item.Types;

    [ObservableProperty] public partial Bitmap? Sprite { get; set; }
    [ObservableProperty] public partial bool SpriteMissing { get; set; }

    public async Task LoadSpriteAsync(SpriteLoader loader)
    {
        Sprite = await loader.LoadAsync(item.Sprites.OfficialArtwork, 96);
        SpriteMissing = Sprite is null;
    }
}
