package cl.p6.pokedex

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import cl.p6.pokedex.data.SourceMode
import cl.p6.pokedex.ui.detail.DetailScreen
import cl.p6.pokedex.ui.detail.DetailViewModel
import cl.p6.pokedex.ui.list.ListScreen
import cl.p6.pokedex.ui.list.ListViewModel
import cl.p6.pokedex.ui.settings.SettingsScreen
import cl.p6.pokedex.ui.theme.PokedexTheme
import cl.p6.pokedex.ui.types.TypesScreen
import cl.p6.pokedex.ui.types.TypesViewModel

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val app = application as PokedexApp
        setContent { PokedexTheme { PokedexNav(app) } }
    }
}

private object Routes {
    const val LIST = "list"
    const val TYPES = "types"
    const val SETTINGS = "settings"
    const val DETAIL = "pokemon/{key}"
    fun detail(id: Int) = "pokemon/$id"
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun PokedexNav(app: PokedexApp) {
    val nav = rememberNavController()
    val backStack by nav.currentBackStackEntryAsState()
    val route = backStack?.destination?.route
    val mode by app.source.mode.collectAsStateWithLifecycle()

    val listVm: ListViewModel = viewModel(factory = viewModelFactory { initializer { ListViewModel(app.source) } })
    val typesVm: TypesViewModel = viewModel(factory = viewModelFactory { initializer { TypesViewModel(app.source) } })

    // Al iniciar: si hay una API guardada, intenta conectarse; si no, sigue offline.
    LaunchedEffect(Unit) {
        if (app.apiUrl.isNotBlank() && app.source.connect(app.apiUrl) == SourceMode.Online) listVm.refresh()
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(if (route == Routes.DETAIL) "" else TITLES[route] ?: "Pokédex") },
                navigationIcon = {
                    if (route == Routes.DETAIL) IconButton(onClick = { nav.popBackStack() }) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Volver")
                    }
                },
                actions = { ModeDot(mode) },
            )
        },
        bottomBar = {
            NavigationBar {
                TABS.forEach { (tabRoute, label) ->
                    NavigationBarItem(
                        selected = route == tabRoute,
                        onClick = {
                            nav.navigate(tabRoute) {
                                popUpTo(Routes.LIST) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        icon = {
                            Icon(when (tabRoute) {
                                Routes.LIST -> Icons.AutoMirrored.Filled.List
                                Routes.TYPES -> Icons.Default.Info
                                else -> Icons.Default.Settings
                            }, contentDescription = null)
                        },
                        label = { Text(label) },
                    )
                }
            }
        },
    ) { padding ->
        NavHost(nav, startDestination = Routes.LIST, modifier = Modifier.padding(padding)) {
            composable(Routes.LIST) { ListScreen(listVm, onOpen = { nav.navigate(Routes.detail(it)) }) }
            composable(Routes.DETAIL, arguments = listOf(navArgument("key") { type = NavType.StringType })) { entry ->
                val key = entry.arguments?.getString("key").orEmpty()
                val vm: DetailViewModel = viewModel(
                    key = "detail-$key",
                    factory = viewModelFactory { initializer { DetailViewModel(app.source, key) } },
                )
                DetailScreen(vm, onOpen = {
                    // la nueva ficha reemplaza a la actual: "atrás" vuelve a la lista
                    nav.navigate(Routes.detail(it)) { popUpTo(Routes.DETAIL) { inclusive = true } }
                })
            }
            composable(Routes.TYPES) { TypesScreen(typesVm) }
            composable(Routes.SETTINGS) {
                SettingsScreen(
                    source = app.source, mode = mode, savedUrl = app.apiUrl,
                    onSaveUrl = { app.apiUrl = it }, onModeChanged = listVm::refresh,
                )
            }
        }
    }
}

private val TABS = listOf(Routes.LIST to "Pokédex", Routes.TYPES to "Tipos", Routes.SETTINGS to "Ajustes")
private val TITLES = mapOf(Routes.LIST to "Pokédex", Routes.TYPES to "Tabla de tipos", Routes.SETTINGS to "Ajustes")

/** Indicador de modo: verde = API, naranja = snapshot offline. */
@Composable
private fun ModeDot(mode: SourceMode) {
    val (color, label) = when (mode) {
        SourceMode.Online -> Color(0xFF10B981) to "En línea"
        SourceMode.Offline -> Color(0xFFF59E0B) to "Offline"
        SourceMode.Unavailable -> Color(0xFFEF4444) to "Sin datos"
    }
    Text("● $label", color = color, style = MaterialTheme.typography.labelMedium,
        modifier = Modifier.padding(end = 16.dp))
}
