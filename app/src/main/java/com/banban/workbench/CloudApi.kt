package com.banban.workbench

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

object CloudApi {

    private suspend fun postJson(apiBase: String, token: String?, body: JSONObject): JSONObject = withContext(Dispatchers.IO) {
        val conn = (URL(apiBase.trimEnd('/')).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            doOutput = true
            doInput = true
            connectTimeout = 15000
            readTimeout = 30000
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
            if (!token.isNullOrBlank()) setRequestProperty("Authorization", "Bearer $token")
        }
        try {
            conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val text = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: ""
            var data = try { JSONObject(text) } catch (e: Exception) { JSONObject().put("error", text.ifBlank { "HTTP $code" }) }
            if (data.has("body") && data.opt("body") is String) {
                try { data = JSONObject(data.optString("body")) } catch (e: Exception) { }
            }
            if (code !in 200..299) throw Exception(data.optString("error", "HTTP $code"))
            data
        } finally {
            conn.disconnect()
        }
    }

    suspend fun login(apiBase: String, passcode: String): String {
        val res = postJson(apiBase, null, JSONObject().put("action", "login").put("passcode", passcode))
        val token = res.optString("token", "")
        if (token.isBlank()) throw Exception(res.optString("error", "没有返回登录令牌"))
        return token
    }

    suspend fun pullTasks(apiBase: String, token: String): List<Task> {
        val res = postJson(apiBase, token, JSONObject().put("action", "pull"))
        val tables = res.optJSONObject("tables") ?: return emptyList()
        val arr = tables.optJSONArray("tasks") ?: return emptyList()
        val out = ArrayList<Task>()
        for (i in 0 until arr.length()) {
            val r = arr.optJSONObject(i) ?: continue
            if (r.optBoolean("_deleted", false)) continue
            Task.fromCloudRecord(r)?.let { out.add(it) }
        }
        return out
    }

    suspend fun syncTask(apiBase: String, token: String, task: Task): Boolean {
        val mutation = JSONObject().apply {
            put("table", "tasks")
            put("action", "put")
            put("record", task.toCloudRecord())
            put("updatedAt", System.currentTimeMillis())
        }
        val body = JSONObject().put("action", "sync").put("mutations", JSONArray().put(mutation))
        val res = postJson(apiBase, token, body)
        return res.optBoolean("ok", false) || res.has("updatedAt")
    }
}
