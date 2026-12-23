package ru.waterpark.admin.data

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import java.io.File
import java.io.FileOutputStream

/**
 * Управляет локальной базой SQLite.
 *
 * Демонстрационная БД собирается скриптами db/01_schema.sql и db/02_seed.sql
 * (см. tools/build_db.py) и поставляется в assets. При первом запуске файл
 * копируется в приватный каталог приложения, дальнейшие изменения сохраняются
 * между запусками. Это соответствует требованию методички: мобильное
 * приложение может работать с локальной SQL-БД.
 */
class DatabaseManager(private val context: Context) {

    private var database: SQLiteDatabase? = null

    @Synchronized
    fun database(): SQLiteDatabase {
        database?.let { if (it.isOpen) return it }

        val target = context.getDatabasePath(DB_NAME)
        var replaceDatabase = !target.exists()
        if (!replaceDatabase) {
            // При обновлении APK версия схемы/демо-набора из assets может
            // отличаться от установленной локальной копии. В этом случае
            // заменяем демонстрационную БД актуальной копией из assets,
            // не требуя ручного «Восстановить демо-данные».
            val installedVersion = runCatching {
                SQLiteDatabase.openDatabase(
                    target.path, null, SQLiteDatabase.OPEN_READONLY
                ).use { old ->
                    old.rawQuery("PRAGMA user_version", null).use { c ->
                        if (c.moveToFirst()) c.getInt(0) else 0
                    }
                }
            }.getOrDefault(0)
            replaceDatabase = installedVersion != DB_VERSION
        }
        if (replaceDatabase) {
            deleteDatabaseFiles(target)
            copyAssetDatabase(target)
        }
        val db = SQLiteDatabase.openDatabase(
            target.path,
            null,
            SQLiteDatabase.OPEN_READWRITE
        )
        // PRAGMA-запросы выполняются через rawQuery: execSQL на некоторых
        // реализациях SQLite (в т.ч. в Robolectric) считает их запросами.
        db.rawQuery("PRAGMA foreign_keys = ON", null).use { it.moveToFirst() }
        db.rawQuery("PRAGMA busy_timeout = 3000", null).use { it.moveToFirst() }
        database = db
        return db
    }

    /** Полное восстановление демонстрационного состояния из assets. */
    @Synchronized
    fun resetDemoData() {
        database?.close()
        database = null
        val target = context.getDatabasePath(DB_NAME)
        deleteDatabaseFiles(target)
        copyAssetDatabase(target)
        database()
    }

    private fun deleteDatabaseFiles(target: File) {
        if (target.exists()) target.delete()
        // Удаляем сопутствующие файлы журнала, если они остались.
        File(target.path + "-journal").delete()
        File(target.path + "-wal").delete()
        File(target.path + "-shm").delete()
    }

    @Synchronized
    fun close() {
        database?.close()
        database = null
    }

    fun databaseFile(): File = context.getDatabasePath(DB_NAME)

    private fun copyAssetDatabase(target: File) {
        target.parentFile?.mkdirs()
        context.assets.open("databases/$DB_NAME").use { input ->
            FileOutputStream(target).use { output ->
                input.copyTo(output)
            }
        }
    }

    companion object {
        const val DB_NAME = "waterpark.db"
        const val DB_VERSION = 2
    }
}
