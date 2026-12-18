package com.banban.workbench

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate
import java.time.YearMonth

object WidgetRepository {

    suspend fun syncTasks(context: Context): Result<List<Task>> = withContext(Dispatchers.IO) {
        try {
            val apiBase = Prefs.apiBase(context)
            val token = Prefs.token(context)
            if (apiBase.isBlank() || token.isBlank()) return@withContext Result.failure(Exception("未连接云端"))
            val tasks = CloudApi.pullTasks(apiBase, token)
            saveCache(context, tasks)
            Result.success(tasks)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    fun saveCache(context: Context, tasks: List<Task>) {
        val arr = JSONArray()
        tasks.forEach { t ->
            arr.put(JSONObject().apply {
                put("id", t.id)
                put("content", t.content)
                put("startDate", t.startDate)
                if (t.endDate != null) put("endDate", t.endDate) else put("endDate", JSONObject.NULL)
                put("done", t.done)
                put("priority", t.priority ?: "")
            })
        }
        Prefs.setTasksCache(context, arr.toString())
    }

    fun cachedTasks(context: Context): List<Task> {
        val s = Prefs.tasksCache(context) ?: return emptyList()
        return try {
            val arr = JSONArray(s)
            val out = ArrayList<Task>()
            for (i in 0 until arr.length()) {
                val o = arr.optJSONObject(i) ?: continue
                val end = if (o.isNull("endDate")) null else o.optString("endDate", "").takeIf { it.isNotBlank() }
                out.add(Task(o.optString("id"), o.optString("content"), o.optString("startDate"), end, o.optBoolean("done"), o.optString("priority").takeIf { it.isNotBlank() }))
            }
            out
        } catch (e: Exception) {
            emptyList()
        }
    }

    fun tasksForMonth(context: Context, ym: YearMonth): List<Task> {
        val first = ym.atDay(1)
        val last = ym.atEndOfMonth()
        return cachedTasks(context).filter { t ->
            val s = runCatching { LocalDate.parse(t.startDate) }.getOrNull() ?: return@filter false
            val e = t.endDate?.let { runCatching { LocalDate.parse(it) }.getOrNull() } ?: s
            !(e.isBefore(first) || s.isAfter(last))
        }
    }

    fun tasksForDay(context: Context, date: LocalDate): List<Task> {
        return cachedTasks(context).filter { t ->
            val s = runCatching { LocalDate.parse(t.startDate) }.getOrNull() ?: return@filter false
            val e = t.endDate?.let { runCatching { LocalDate.parse(it) }.getOrNull() } ?: s
            !date.isBefore(s) && !date.isAfter(e)
        }
    }

    suspend fun toggle(context: Context, id: String): Boolean = withContext(Dispatchers.IO) {
        val all = cachedTasks(context).toMutableList()
        val idx = all.indexOfFirst { it.id == id }
        if (idx < 0) return@withContext false
        val updated = all[idx].copy(done = !all[idx].done)
        all[idx] = updated
        saveCache(context, all)

        val apiBase = Prefs.apiBase(context)
        val token = Prefs.token(context)
        if (apiBase.isNotBlank() && token.isNotBlank()) {
            try { CloudApi.syncTask(apiBase, token, updated) } catch (e: Exception) { }
        }
        true
    }
}
