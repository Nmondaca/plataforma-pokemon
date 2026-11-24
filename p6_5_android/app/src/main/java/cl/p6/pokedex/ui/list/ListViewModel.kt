package cl.p6.pokedex.ui.list

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import cl.p6.pokedex.data.PokedexSource
import cl.p6.pokedex.data.PokemonListItem
import cl.p6.pokedex.data.PokemonQuery
import cl.p6.pokedex.data.PokemonSort
import cl.p6.pokedex.data.Ref
import java.io.IOException
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class ListState(
    val query: String = "",
    val type: String? = null,
    val generation: Int? = null,
    val sort: PokemonSort = PokemonSort.Dex,
    val includeForms: Boolean = false,
    val types: List<Ref> = emptyList(),
    val items: List<PokemonListItem> = emptyList(),
    val total: Int = 0,
    val loading: Boolean = false,
    val error: String? = null,
)

/** Listado con búsqueda (debounce + cancelación de la búsqueda anterior) y carga incremental. */
class ListViewModel(private val source: PokedexSource) : ViewModel() {
    private val _state = MutableStateFlow(ListState())
    val state: StateFlow<ListState> = _state.asStateFlow()
    private var reloadJob: Job? = null
    private var loadingMore = false

    init {
        viewModelScope.launch {
            runCatching { source.getTypes() }.onSuccess { t -> _state.update { it.copy(types = t) } }
            reload()
        }
    }

    fun onQueryChange(q: String) {
        _state.update { it.copy(query = q) }
        reload(debounceMs = 300)
    }

    fun onTypeChange(type: String?) = updateAndReload { it.copy(type = type) }
    fun onGenerationChange(gen: Int?) = updateAndReload { it.copy(generation = gen) }
    fun onSortChange(sort: PokemonSort) = updateAndReload { it.copy(sort = sort) }
    fun onIncludeFormsChange(value: Boolean) = updateAndReload { it.copy(includeForms = value) }

    /** Recarga tras un cambio de modo (p. ej. se configuró la API en Ajustes). */
    fun refresh() = reload()

    private fun updateAndReload(change: (ListState) -> ListState) {
        _state.update(change)
        reload()
    }

    private fun query(offset: Int) = _state.value.let {
        PokemonQuery(it.query, it.type, it.generation, it.includeForms, it.sort, PAGE_SIZE, offset)
    }

    /** Cada recarga cancela la anterior: solo se aplica el resultado de la última búsqueda. */
    private fun reload(debounceMs: Long = 0) {
        reloadJob?.cancel()
        reloadJob = viewModelScope.launch {
            if (debounceMs > 0) delay(debounceMs)
            _state.update { it.copy(loading = true, error = null) }
            try {
                val page = source.listPokemon(query(0))
                _state.update { it.copy(items = page.items, total = page.total, loading = false) }
            } catch (e: IOException) {
                _state.update { it.copy(loading = false, error = e.message) }
            }
        }
    }

    fun loadMore() {
        val s = _state.value
        if (loadingMore || s.loading || s.items.size >= s.total) return
        loadingMore = true
        viewModelScope.launch {
            try {
                val page = source.listPokemon(query(s.items.size))
                _state.update { it.copy(items = it.items + page.items, total = page.total) }
            } catch (e: IOException) {
                _state.update { it.copy(error = e.message) }
            } finally {
                loadingMore = false
            }
        }
    }

    companion object {
        const val PAGE_SIZE = 50
    }
}
