using Avalonia.Threading;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using P6Pokedex.Core;
using P6Pokedex.Desktop.Services;

namespace P6Pokedex.Desktop.ViewModels;

/// <summary>Raíz: pestañas y estado de conexión (online / offline).</summary>
public partial class MainViewModel : ViewModelBase
{
    private readonly ResilientSource _source;

    public MainViewModel(ResilientSource source, SpriteLoader sprites)
    {
        _source = source;
        Pokedex = new PokedexViewModel(source, sprites);
        Types = new TypesViewModel(source);
        // El cambio de modo puede llegar desde un hilo de fondo (una petición que falló).
        source.ModeChanged += (_, _) => Dispatcher.UIThread.Post(RefreshStatus);
    }

    public PokedexViewModel Pokedex { get; }
    public TypesViewModel Types { get; }

    [ObservableProperty] public partial string StatusText { get; set; } = "Conectando…";
    [ObservableProperty] public partial bool IsOnline { get; set; }
    [ObservableProperty] public partial bool IsOffline { get; set; }
    [ObservableProperty] public partial bool CanGoOffline { get; set; }
    [ObservableProperty] public partial int SelectedTab { get; set; }

    /// <param name="args">Argumentos de inicio: --pokemon &lt;id|nombre&gt;, --tab tipos, --offline.</param>
    public async Task InitializeAsync(IReadOnlyList<string>? args = null)
    {
        args ??= [];
        string? Arg(string name)
        {
            var i = args.ToList().IndexOf(name);
            return i >= 0 && i + 1 < args.Count ? args[i + 1] : null;
        }

        await _source.ConnectAsync();
        if (args.Contains("--offline")) _source.UseOffline();
        RefreshStatus();
        if (_source.Mode == SourceMode.Unavailable) return;
        await Task.WhenAll(Pokedex.InitializeAsync(), Types.InitializeAsync());
        if (Arg("--pokemon") is { } key) await Pokedex.Detail.LoadAsync(key);
        if (Arg("--tab") == "tipos") SelectedTab = 1;
    }

    [RelayCommand]
    private async Task ReconnectAsync()
    {
        var before = _source.Mode;
        await _source.ConnectAsync();
        RefreshStatus();
        if (before == SourceMode.Unavailable && _source.Mode != SourceMode.Unavailable)
            await Task.WhenAll(Pokedex.InitializeAsync(), Types.InitializeAsync());
        else
            await Pokedex.ReloadAsync();
    }

    [RelayCommand]
    private async Task GoOfflineAsync()
    {
        _source.UseOffline();
        RefreshStatus();
        await Pokedex.ReloadAsync();
    }

    private void RefreshStatus()
    {
        IsOnline = _source.Mode == SourceMode.Online;
        IsOffline = _source.Mode == SourceMode.Offline;
        CanGoOffline = IsOnline && _source.HasSnapshot;
        StatusText = _source.Mode switch
        {
            SourceMode.Online => $"En línea · {_source.Description}",
            SourceMode.Offline => $"Sin conexión · {_source.Description}",
            _ => _source.Description,
        };
    }
}
