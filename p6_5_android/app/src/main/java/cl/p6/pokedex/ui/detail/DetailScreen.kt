package cl.p6.pokedex.ui.detail

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material3.AssistChip
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import cl.p6.pokedex.data.LearnsetMove
import cl.p6.pokedex.data.PokemonDetail
import cl.p6.pokedex.data.Presentation
import cl.p6.pokedex.ui.components.PokemonImage
import cl.p6.pokedex.ui.components.SectionCard
import cl.p6.pokedex.ui.components.TypeBadge
import cl.p6.pokedex.ui.theme.TypeColors
import java.util.Locale

private val ES = Locale.forLanguageTag("es-CL")

@Composable
fun DetailScreen(vm: DetailViewModel, onOpen: (Int) -> Unit, modifier: Modifier = Modifier) {
    val state by vm.state.collectAsStateWithLifecycle()
    val detail = state.detail

    when {
        state.loading -> Box(modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
        state.notFound || detail == null -> Box(modifier.fillMaxSize(), Alignment.Center) {
            Text(state.error ?: "No encontramos ese Pokémon.", color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        else -> LazyColumn(
            modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item { Header(detail) }
            if (detail.varieties.size > 1) item { Varieties(detail, onOpen) }
            item { SectionCard("Estadísticas base") { Stats(detail) } }
            item { SectionCard("Debilidades y resistencias") { Matchups(detail) } }
            item { SectionCard("Datos") { Facts(detail) } }
            item { SectionCard("Cadena evolutiva") { Evolution(detail, onOpen) } }
            item {
                SectionCard("Movimientos") {
                    val learnset = state.learnset
                    if (learnset == null || learnset.moves.isEmpty()) {
                        Text("No hay datos de movimientos.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    } else {
                        VersionSelector(learnset.versionGroup, learnset.availableVersionGroups, vm::selectVersionGroup)
                        if (state.loadingMoves) LinearProgressIndicator(Modifier.fillMaxWidth().padding(top = 8.dp))
                    }
                }
            }
            // Las filas de movimientos van como items propios del LazyColumn (listas largas).
            state.learnset?.moves?.groupBy { it.method }?.forEach { (method, moves) ->
                item(key = "header-$method") {
                    Text(
                        "${Presentation.learnMethodLabels[method] ?: Presentation.titleCase(method)} (${moves.size})",
                        fontWeight = FontWeight.SemiBold,
                        modifier = Modifier.padding(top = 8.dp, start = 4.dp),
                    )
                }
                items(moves, key = { "$method-${it.move.id}-${it.level}" }) { MoveRow(it) }
            }
            item { Spacer(Modifier.height(24.dp)) }
        }
    }
}

@Composable
private fun Header(d: PokemonDetail) {
    val color = TypeColors.background(d.types.first().identifier)
    Column(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(20.dp))
            .background(Brush.verticalGradient(listOf(color.copy(alpha = 0.35f), Color.Transparent)))
            .padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        PokemonImage(d.sprites.officialArtwork, d.name, 220.dp)
        Text(Presentation.dexNumber(d.speciesId), fontFamily = FontFamily.Monospace,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(d.name, style = MaterialTheme.typography.headlineLarge, fontWeight = FontWeight.Bold)
        if (!d.isDefault) {
            val base = d.varieties.firstOrNull { it.isDefault }?.identifier ?: d.identifier
            Text(Presentation.formLabel(d.identifier, base), style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        d.genus?.let { Text(it, color = MaterialTheme.colorScheme.onSurfaceVariant) }
        Row(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            d.types.forEach { TypeBadge(it, small = false) }
        }
        val category = when {
            d.isLegendary -> "LEGENDARIO"
            d.isMythical -> "SINGULAR"
            d.isBaby -> "BEBÉ"
            else -> null
        }
        category?.let {
            Text(it, color = Color(0xFFD4A017), fontWeight = FontWeight.SemiBold,
                style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = 6.dp))
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Varieties(d: PokemonDetail, onOpen: (Int) -> Unit) {
    val base = d.varieties.first { it.isDefault }.identifier
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        d.varieties.forEach { v ->
            FilterChip(
                selected = v.id == d.id,
                onClick = { if (v.id != d.id) onOpen(v.id) },
                label = { Text(Presentation.formLabel(v.identifier, base)) },
            )
        }
    }
}

@Composable
private fun Stats(d: PokemonDetail) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        d.stats.forEach { s ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(Presentation.statLabels[s.identifier] ?: s.identifier, Modifier.width(84.dp),
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text(s.baseStat.toString(), Modifier.width(40.dp), fontFamily = FontFamily.Monospace,
                    fontWeight = FontWeight.SemiBold, textAlign = TextAlign.End)
                Box(
                    Modifier.padding(start = 10.dp).weight(1f).height(10.dp).clip(RoundedCornerShape(5.dp))
                        .background(MaterialTheme.colorScheme.surfaceContainerHigh),
                ) {
                    Box(
                        Modifier.fillMaxWidth(s.baseStat / 255f).height(10.dp).clip(RoundedCornerShape(5.dp))
                            .background(statColor(s.baseStat)),
                    )
                }
            }
        }
        Row {
            Text("Total", Modifier.width(84.dp), fontWeight = FontWeight.Bold)
            Text(d.baseTotal.toString(), Modifier.width(40.dp), fontFamily = FontFamily.Monospace,
                fontWeight = FontWeight.Bold, textAlign = TextAlign.End)
        }
    }
}

private fun statColor(value: Int) = when {
    value < 50 -> Color(0xFFEF4444)
    value < 80 -> Color(0xFFFB923C)
    value < 100 -> Color(0xFFFACC15)
    value < 130 -> Color(0xFF84CC16)
    else -> Color(0xFF10B981)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Matchups(d: PokemonDetail) {
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Presentation.groupMatchups(d.defensiveMatchups).forEach { g ->
            Column {
                Text("${g.title} (${Presentation.multiplierLabel(g.multiplier)})",
                    style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                FlowRow(Modifier.padding(top = 4.dp), horizontalArrangement = Arrangement.spacedBy(4.dp),
                    verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    g.types.forEach { TypeBadge(it) }
                }
            }
        }
    }
}

@Composable
private fun Facts(d: PokemonDetail) {
    fun num(x: Double) = String.format(ES, "%.1f", x).removeSuffix(",0")
    val gender = d.femaleRatio?.let { "${num(100 - it * 100)}% ♂ · ${num(it * 100)}% ♀" } ?: "Sin género"
    val facts = listOf(
        "Altura" to "${num(d.heightM)} m",
        "Peso" to "${num(d.weightKg)} kg",
        "Generación" to d.generation.toString(),
        "Ratio de captura" to d.captureRate.toString(),
        "Género" to gender,
        "Habilidades" to d.abilities.joinToString(" · ") { a ->
            a.ability.name + if (a.isHidden) " (oculta)" else ""
        },
    )
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        facts.forEach { (label, value) ->
            Row {
                Text(label, Modifier.width(130.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text(value, fontWeight = FontWeight.Medium)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Evolution(d: PokemonDetail, onOpen: (Int) -> Unit) {
    if (d.evolutionChain.size <= 1) {
        Text("No evoluciona.", color = MaterialTheme.colorScheme.onSurfaceVariant)
        return
    }
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Presentation.evolutionStages(d.evolutionChain).forEachIndexed { i, stage ->
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.Center) {
                if (i > 0) Text("→", Modifier.align(Alignment.CenterVertically),
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                stage.forEach { n ->
                    FilterChip(
                        selected = n.speciesId == d.speciesId,
                        onClick = { if (n.speciesId != d.speciesId) onOpen(n.defaultPokemonId) },
                        label = { Text(n.name) },
                    )
                }
            }
        }
    }
}

@Composable
private fun VersionSelector(current: String, options: List<String>, onSelect: (String) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Box {
        OutlinedButton(onClick = { open = true }) {
            Text("Juego: ${Presentation.titleCase(current)}")
            Icon(Icons.Default.ArrowDropDown, contentDescription = null)
        }
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            options.forEach { vg ->
                DropdownMenuItem(text = { Text(Presentation.titleCase(vg)) },
                    onClick = { open = false; onSelect(vg) })
            }
        }
    }
}

@Composable
private fun MoveRow(m: LearnsetMove) {
    Column {
        Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically) {
            Text(if (m.method == "level-up" && m.level > 0) m.level.toString() else "—",
                Modifier.width(32.dp), fontFamily = FontFamily.Monospace,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
            Column(Modifier.weight(1f)) {
                Text(m.move.name, fontWeight = FontWeight.SemiBold)
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                    TypeBadge(m.type)
                    Text(Presentation.damageClassLabels[m.damageClass] ?: m.damageClass,
                        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
            Column(horizontalAlignment = Alignment.End) {
                Text("Pot. ${m.power ?: "—"}", style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
                Text("Prec. ${m.accuracy?.let { "$it%" } ?: "—"} · PP ${m.pp ?: "—"}",
                    style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
}
