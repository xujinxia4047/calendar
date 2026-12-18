package com.banban.workbench

import android.content.Context
import java.time.YearMonth

object Prefs {
    private const val NAME = "banban_widget_prefs"

    private fun sp(context: Context) = context.getSharedPreferences(NAME, Context.MODE_PRIVATE)

    fun setCloudConfig(context: Context, apiBase: String, token: String, model: String) {
        sp(context).edit()
            .putString("apiBase", apiBase)
            .putString("token", token)
            .putString("model", model)
            .apply()
    }

    fun apiBase(context: Context): String = sp(context).getString("apiBase", "") ?: ""
    fun token(context: Context): String = sp(context).getString("token", "") ?: ""
    fun model(context: Context): String = sp(context).getString("model", "") ?: ""

    fun setOpacity(context: Context, value: Int) {
        sp(context).edit().putInt("opacity", value.coerceIn(20, 100)).apply()
    }

    fun opacity(context: Context): Int = sp(context).getInt("opacity", 85)

    fun setDisplayMonth(context: Context, yearMonth: YearMonth) {
        sp(context).edit().putString("displayMonth", yearMonth.toString()).apply()
    }

    fun displayMonth(context: Context): YearMonth {
        val s = sp(context).getString("displayMonth", null)
        return try { YearMonth.parse(s) } catch (e: Exception) { YearMonth.now() }
    }

    fun setTasksCache(context: Context, json: String) {
        sp(context).edit().putString("tasksCache", json).apply()
    }

    fun tasksCache(context: Context): String? = sp(context).getString("tasksCache", null)
}
