package cl.p6.pokedex.ui.detail

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import cl.p6.pokedex.data.Learnset
import cl.p6.pokedex.data.PokedexSource
import cl.p6.pokedex.data.PokemonDetail
import java.io.IOException
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class DetailState(
    val detail: PokemonDetail? = null,
    val learnset: Learnset? = null,
    val loading: Boolean = true,
    val loadingMoves: Boolean = false,
    val notFound: Boolean = false,
    val error: String? = null,
)

class DetailViewModel(private val source: PokedexSource, private val key: String) : ViewModel() {
    private val _state = MutableStateFlow(DetailState())
    val state: StateFlow<DetailState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            try {
                val detail = async { source.getPokemon(key) }
                val learnset = async { source.getLearnset(key) }
                val d = detail.await()
                _state.update {
                    it.copy(detail = d, learnset = learnset.await(), loading = false, notFound = d == null)
                }
            } catch (e: IOException) {
                _state.update { it.copy(loading = false, error = e.message) }
            }
        }
    }

    fun selectVersionGroup(versionGroup: String) {
        val id = _state.value.detail?.id ?: return
        viewModelScope.launch {
            _state.update { it.copy(loadingMoves = true) }
            try {
                val learnset = source.getLearnset(id.toString(), versionGroup)
                _state.update { it.copy(learnset = learnset ?: it.learnset, loadingMoves = false) }
            } catch (e: IOException) {
                _state.update { it.copy(loadingMoves = false, error = e.message) }
            }
        }
    }
}
