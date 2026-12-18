import io
# Patch WorkbenchWidget
p = r"D:\Codex\个人工作台\android-widget\app\src\main\java\com\banban\workbench\WorkbenchWidget.kt"
s = io.open(p, "r", encoding="utf-8").read()
if "import androidx.glance.layout.defaultWeight" not in s:
    s = s.replace("import androidx.glance.layout.Column", "import androidx.glance.layout.Column\nimport androidx.glance.layout.defaultWeight", 1)
old = '''            WeekdayHeader(cellW)
            MonthGrid(context, month, allTasks, cellW)
        }
    }'''
new = '''            WeekdayHeader(cellW)
            MonthGrid(context, month, allTasks, cellW)
            if (allTasks.isEmpty()) {
                Text(
                    text = if (Prefs.apiBase(context).isBlank() || Prefs.token(context).isBlank()) {
                        "打开 App 登录云端后显示任务"
                    } else {
                        "本月暂无任务"
                    },
                    style = TextStyle(color = Color(0xFFB9BEB4), fontSize = 10.sp),
                    maxLines = 1,
                    modifier = GlanceModifier.fillMaxWidth().padding(4.dp)
                )
            }
        }
    }'''
if old not in s:
    raise SystemExit("widget footer anchor not found")
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# Patch MainActivity
p2 = r"D:\Codex\个人工作台\android-widget\app\src\main\java\com\banban\workbench\MainActivity.kt"
m = io.open(p2, "r", encoding="utf-8").read()
if "import kotlinx.coroutines.cancel" not in m:
    m = m.replace("import kotlinx.coroutines.MainScope", "import kotlinx.coroutines.MainScope\nimport kotlinx.coroutines.cancel", 1)
m = m.replace('''        webView.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView?, request: WebResourceRequest): WebResourceResponse? {
                return try { assetLoader.shouldInterceptRequest(request.url) } catch (e: Exception) { null }
            }
        }

        handleIntent(intent)
        webView.loadUrl("https://appassets.androidplatform.net/index.html")''',
'''        webView.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView?, request: WebResourceRequest): WebResourceResponse? {
                return try { assetLoader.shouldInterceptRequest(request.url) } catch (e: Exception) { null }
            }

            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                handleIntent(intent)
            }
        }

        webView.loadUrl("https://appassets.androidplatform.net/index.html")''', 1)
io.open(p2, "w", encoding="utf-8", newline="\n").write(m)
print("patched widget + mainactivity")
