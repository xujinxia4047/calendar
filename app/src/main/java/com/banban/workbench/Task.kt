package com.banban.workbench

import org.json.JSONObject

data class Task(
    val id: String,
    val content: String,
    val startDate: String,
    val endDate: String?,
    val done: Boolean,
    val priority: String?
) {
    fun toCloudRecord(): JSONObject = JSONObject().apply {
        put("_id", id)
        put("任务内容", content)
        put("任务日期", startDate)
        endDate?.let { put("任务结束日期", it) }
        put("优先级", priority ?: "")
        put("已完成", done)
        put("_updatedAt", System.currentTimeMillis())
    }

    companion object {
        fun fromCloudRecord(r: JSONObject): Task? {
            val id = r.optString("_id", "").ifBlank { r.optString("id", "") }
            if (id.isBlank()) return null
            val content = r.optString("任务内容", r.optString("content", ""))
            val start = r.optString("任务日期", "").take(10)
            val endRaw = r.optString("任务结束日期", "").takeIf { it.isNotBlank() }
            val done = when (val v = r.opt("已完成")) {
                is Boolean -> v
                is String -> v.equals("true", true)
                else -> false
            }
            val priority = r.optString("优先级", "").takeIf { it.isNotBlank() }
            return Task(id, content, start, endRaw, done, priority)
        }
    }
}
