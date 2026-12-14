package ru.waterpark.admin

import android.app.Application
import ru.waterpark.admin.data.DatabaseManager
import ru.waterpark.admin.data.WaterparkRepository

class WaterparkApp : Application() {

    lateinit var databaseManager: DatabaseManager
        private set

    lateinit var repository: WaterparkRepository
        private set

    override fun onCreate() {
        super.onCreate()
        databaseManager = DatabaseManager(this)
        repository = WaterparkRepository(databaseManager)
    }

    override fun onTerminate() {
        databaseManager.close()
        super.onTerminate()
    }
}
