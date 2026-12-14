package ru.waterpark.admin

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import ru.waterpark.admin.ui.WaterparkNavHost
import ru.waterpark.admin.ui.theme.WaterparkTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            WaterparkTheme {
                WaterparkNavHost()
            }
        }
    }
}
