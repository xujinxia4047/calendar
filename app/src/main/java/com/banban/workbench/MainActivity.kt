package com.banban.workbench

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
import kotlinx.coroutines.cancel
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

            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                handleIntent(intent)
            }
        }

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
