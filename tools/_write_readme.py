import io, os
root = r"D:\Codex\个人工作台\android-widget"
content = '''# 半半工作台 · Android 月历小组件（第一版）

把独立版 PWA 打包成 Android APK，并增加一个“主屏幕月历小组件”。

## 当前版本功能
- 月历小组件：7 列 × 6 行，今天高亮；
- 每个日期下方显示 1–2 条「每日任务」：
  - 未完成：浅绿色；
  - 已完成：灰色 + “✓”；
  - 任务超过 2 条时显示 `+N`，点日期进入 App 看详情；
- 点任务：完成/取消，并回写云端；
- 点日期：打开 App 并跳到对应日期；
- 顶部 `‹ ›` 切换月份；
- 背景深色半透明，**添加小组件时可调透明度（20%–100%）**；
- 小组件可拉伸大小；小尺寸下任务文字自动受限。
- App 外壳：WebView 加载内置的独立版 PWA（index.html、sw.js、manifest、icons 全部打进 APK）。

## 前置条件
- 一个 GitHub 账号；
- 独立版已连接腾讯云开发（小组件只同步“每日任务”表；App 内完成云端登录后，会把 API 地址和 token 同步给小组件）。

## 用 GitHub Actions 构建 APK
1. 在 GitHub 新建一个仓库（公开或私有都可以）。
2. 把整个 `android-widget` 文件夹推送到仓库（或复制其中的文件到仓库根目录）。
3. 打开仓库 → Actions → 找到 `Build Android APK`：
   - 如果是 push 到 main 分支，会自动触发；
   - 也可以点 `Run workflow` 手动触发。
4. 构建完成后，在 Actions 的产物（Artifacts）里下载：
   `banban-workbench-debug-apk` → 解压得到 `app-debug.apk`。
5. 把 APK 传到手机安装。

## 荣耀 Magic6 安装与使用
1. 安装 APK 前，在系统弹出的“允许安装未知应用”里给当前文件管理器/浏览器授权。
2. 安装后打开「半半工作台」：
   - 先在「⚙ 设置与备份」里填写腾讯云开发 API 地址和访问口令，点“连接并同步”。
3. 回到主屏幕：长按空白处 → “小组件/卡片” → 找到“半半工作台”月历小组件 → 拖动到桌面。
4. 添加小组件时会弹出透明度滑杆，选择后点保存。
5. 小组件点任务即可打勾，点日期会打开 App 的对应日期。

### 荣耀/MagicOS 后台刷新说明
荣耀系统对后台较严格，建议：
- 设置 → 应用 → 应用管理 → 半半工作台 → 电池 → 选择“不限制”；
- 开启“允许自启动”；
- 如果小组件长时间不更新，把“后台运行/关联启动”一并打开。

小组件更新时机：
- 点任务/切月份：立即刷新；
- App 内改动任务：通过 JS 桥通知小组件立即刷新；
- 每 30 分钟后台同步一次；开机后同步一次。

## 目录说明
- `app/src/main/java/com/banban/workbench/`：Kotlin 代码
  - `WorkbenchWidget.kt`：月历小组件 UI 和交互
  - `WidgetRepository.kt` / `CloudApi.kt`：任务缓存与腾讯云开发同步
  - `MainActivity.kt`：WebView 外壳 + JS 桥
  - `WidgetConfigActivity.kt`：透明度设置
- `app/src/main/assets/`：内置 PWA 文件
- `.github/workflows/android.yml`：GitHub Actions 自动构建

## 已知边界
- 安卓小组件不是网页，无法直接内嵌 HTML；因此这是原生 Glance 小组件 + WebView 外壳。
- 小组件只显示任务，健康/日记/副业小圆点后续再加。
- 第一版为 debug 签名，适合自用；以后可以再做正式签名。
- 首次 GitHub Actions 构建如果报错，把构建日志发我，我继续修到通过。
'''
io.open(os.path.join(root, "README.md"), "w", encoding="utf-8", newline="\n").write(content)
print("README written")
