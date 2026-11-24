package cl.p6.pokedex.ui.types

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.compose.foundation.clickable
import cl.p6.pokedex.data.PokedexSource
import cl.p6.pokedex.data.Presentation
import cl.p6.pokedex.data.TypeEfficacy
import cl.p6.pokedex.ui.components.SectionCard
import cl.p6.pokedex.ui.components.TypeBadge
import cl.p6.pokedex.ui.theme.TypeColors
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class TypesState(
    val efficacy: TypeEfficacy? = null,
    val selected: List<String> = listOf("fire", "flying"), // máximo 2, en orden de selección
)

class TypesViewModel(private val source: PokedexSource) : ViewModel() {
    private val _state = MutableStateFlow(TypesState())
    val state: StateFlow<TypesState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            runCatching { source.getEfficacy() }.onSuccess { e -> _state.update { it.copy(efficacy = e) } }
        }
    }

    /** Al elegir un tercer tipo sale el más antiguo. */
    fun toggle(identifier: String) = _state.update {
        it.copy(selected = if (identifier in it.selected) it.selected - identifier else (it.selected + identifier).takeLast(2))
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun TypesScreen(vm: TypesViewModel, modifier: Modifier = Modifier) {
    val state by vm.state.collectAsStateWithLifecycle()
    val efficacy = state.efficacy ?: run {
        Box(modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
        return
    }

    Column(
        modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        SectionCard("Calculadora defensiva") {
            Text("Elige uno o dos tipos: daño que recibe esa combinación de cada tipo atacante.",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.size(10.dp))
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                efficacy.types.forEach { t ->
                    TypeBadge(t, small = false,
                        modifier = Modifier.alpha(if (t.identifier in state.selected) 1f else 0.35f)
                            .clip(RoundedCornerShape(50)).clickable { vm.toggle(t.identifier) })
                }
            }
            Spacer(Modifier.size(14.dp))
            val results = efficacy.types
                .map { it to Presentation.defensiveMultiplier(efficacy, it.identifier, state.selected) }
                .filter { state.selected.isNotEmpty() && it.second != 1.0 }
                .sortedByDescending { it.second }
            if (state.selected.isEmpty()) {
                Text("Selecciona uno o dos tipos.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                results.forEach { (type, m) ->
                    Row(
                        Modifier.border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(8.dp))
                            .padding(horizontal = 8.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        TypeBadge(type)
                        Text(Presentation.multiplierLabel(m), fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace,
                            color = if (m > 1) Color(0xFFEF4444) else Color(0xFF10B981))
                    }
                }
            }
        }

        SectionCard("Matriz completa") {
            Text("Filas: tipo del ataque. Columnas: tipo que lo recibe. Desliza hacia el lado.",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.size(10.dp))
            Column(Modifier.horizontalScroll(rememberScrollState())) {
                Row {
                    Spacer(Modifier.width(76.dp))
                    efficacy.types.forEach { d ->
                        Cell(d.name.take(3), TypeColors.background(d.identifier), TypeColors.foreground(d.identifier))
                    }
                }
                efficacy.types.forEach { a ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.width(76.dp)) { TypeBadge(a) }
                        efficacy.types.forEach { d ->
                            when (efficacy.factor.getValue(a.identifier).getValue(d.identifier)) {
                                0 -> Cell("0", Color.Black, Color.White)
                                50 -> Cell("½", Color(0xFFF3C4C4), Color(0xFF7A1D1D))
                                200 -> Cell("2", Color(0xFF8FDCB0), Color(0xFF0B3D22))
                                else -> Cell("", Color.Transparent, Color.Transparent)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun Cell(text: String, bg: Color, fg: Color) {
    Box(
        Modifier.padding(1.dp).size(width = 32.dp, height = 26.dp).clip(RoundedCornerShape(4.dp)).background(bg)
            .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(4.dp)),
        contentAlignment = Alignment.Center,
    ) {
        Text(text, color = fg, fontSize = 11.sp, fontWeight = FontWeight.Bold)
    }
}
