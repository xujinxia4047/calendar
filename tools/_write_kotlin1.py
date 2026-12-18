import io, os
root = r"D:\Codex\个人工作台\android-widget"
def w(path, content):
    p = os.path.join(root, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8", newline="\n").write(content)

w("app/src/main/java/com/banban/workbench/Prefs.kt", '''package com.banban.workbench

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
''')

w("app/src/main/java/com/banban/workbench/Task.kt", '''package com.banban.workbench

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
''')

w("app/src/main/java/com/banban/workbench/CloudApi.kt", '''package com.banban.workbench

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
''')

w("app/src/main/java/com/banban/workbench/WidgetRepository.kt", '''package com.banban.workbench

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
''')

w("app/src/main/java/com/banban/workbench/WidgetSyncWorker.kt", '''package com.banban.workbench

import android.content.Context
import androidx.glance.appwidget.updateAll
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class WidgetSyncWorker(appContext: Context, params: WorkerParameters) : CoroutineWorker(appContext, params) {
    override suspend fun doWork(): Result {
        WidgetRepository.syncTasks(applicationContext)
        withContext(Dispatchers.Main) {
            WorkbenchWidget().updateAll(applicationContext)
        }
        return Result.success()
    }
}
''')

w("app/src/main/java/com/banban/workbench/WidgetScheduler.kt", '''package com.banban.workbench

import android.content.Context
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import java.util.concurrent.TimeUnit

object WidgetScheduler {
    fun ensureScheduled(context: Context) {
        val periodic = PeriodicWorkRequestBuilder<WidgetSyncWorker>(30, TimeUnit.MINUTES).build()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork("banban-widget-sync", ExistingPeriodicWorkPolicy.KEEP, periodic)
    }

    fun syncNow(context: Context) {
        val one = OneTimeWorkRequestBuilder<WidgetSyncWorker>().build()
        WorkManager.getInstance(context).enqueue(one)
    }
}
''')

w("app/src/main/java/com/banban/workbench/BootReceiver.kt", '''package com.banban.workbench

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action != Intent.ACTION_BOOT_COMPLETED) return
        WidgetScheduler.ensureScheduled(context.applicationContext)
        WidgetScheduler.syncNow(context.applicationContext)
    }
}
''')

w("app/src/main/java/com/banban/workbench/MainActivity.kt", '''package com.banban.workbench

import android.annotation.SuppressLint
import android.content.Intent
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity
import androidx.glance.appwidget.updateAll
import androidx.webkit.WebViewAssetLoader
import kotlinx.coroutines.MainScope
import kotlinx.coroutines.launch

class MainActivity : AppCompatActivity() {
    private lateinit var webView: WebView
    private lateinit var assetLoader: WebViewAssetLoader
    private val appScope = MainScope()

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        WidgetScheduler.ensureScheduled(applicationContext)

        webView = findViewById(R.id.webview)
        assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = true
            cacheMode = WebSettings.LOAD_DEFAULT
        }

        webView.addJavascriptInterface(AndroidWidgetBridge(), "AndroidWidget")
        webView.webChromeClient = WebChromeClient()
        webView.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView?, request: WebResourceRequest): WebResourceResponse? {
                return try { assetLoader.shouldInterceptRequest(request.url) } catch (e: Exception) { null }
            }
        }

        handleIntent(intent)
        webView.loadUrl("https://appassets.androidplatform.net/index.html")
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        val date = intent?.getStringExtra("date") ?: return
        if (::webView.isInitialized) {
            webView.evaluateJavascript("try{window.__openDate && window.__openDate('$date')}catch(e){}", null)
        }
    }

    override fun onDestroy() {
        appScope.cancel()
        super.onDestroy()
    }

    private inner class AndroidWidgetBridge {
        @JavascriptInterface
        fun notifyTasksChanged() {
            runOnUiThread {
                appScope.launch {
                    WidgetRepository.syncTasks(applicationContext)
                    WorkbenchWidget().updateAll(applicationContext)
                }
            }
        }

        @JavascriptInterface
        fun setCloudConfig(apiBase: String, token: String, model: String) {
            Prefs.setCloudConfig(applicationContext, apiBase, token, model)
            runOnUiThread {
                appScope.launch {
                    WidgetRepository.syncTasks(applicationContext)
                    WorkbenchWidget().updateAll(applicationContext)
                }
            }
        }
    }
}
''')

w("app/src/main/java/com/banban/workbench/WidgetConfigActivity.kt", '''package com.banban.workbench

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.SeekBar
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.glance.appwidget.updateAll
import kotlinx.coroutines.MainScope
import kotlinx.coroutines.launch
import java.time.YearMonth

class WidgetConfigActivity : AppCompatActivity() {
    private var appWidgetId = AppWidgetManager.INVALID_APPWIDGET_ID

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_widget_config)

        appWidgetId = intent?.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
            ?: AppWidgetManager.INVALID_APPWIDGET_ID
        if (appWidgetId == AppWidgetManager.INVALID_APPWIDGET_ID) {
            finish()
            return
        }
        setResult(Activity.RESULT_CANCELED)

        val seek = findViewById<SeekBar>(R.id.opacitySeek)
        val value = findViewById<TextView>(R.id.opacityValue)
        val save = findViewById<Button>(R.id.saveBtn)
        val cancel = findViewById<Button>(R.id.cancelBtn)

        seek.progress = Prefs.opacity(this) - 20
        value.text = Prefs.opacity(this).toString() + "%"

        seek.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(sb: SeekBar?, progress: Int, fromUser: Boolean) {
                value.text = (progress + 20).toString() + "%"
            }
            override fun onStartTrackingTouch(sb: SeekBar?) {}
            override fun onStopTrackingTouch(sb: SeekBar?) {}
        })

        save.setOnClickListener {
            val opacity = seek.progress + 20
            Prefs.setOpacity(this, opacity)
            Prefs.setDisplayMonth(this, YearMonth.now())
            MainScope().launch { WorkbenchWidget().updateAll(this@WidgetConfigActivity) }
            val result = Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
            setResult(Activity.RESULT_OK, result)
            finish()
        }

        cancel.setOnClickListener { finish() }
    }
}
''')

w("app/src/main/java/com/banban/workbench/WorkbenchWidgetReceiver.kt", '''package com.banban.workbench

import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.GlanceAppWidgetReceiver

class WorkbenchWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = WorkbenchWidget()
}
''')

print("kotlin part1 written")
