package com.banban.workbench

import android.content.Context
import android.content.Intent
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.glance.GlanceId
import androidx.glance.GlanceModifier
import androidx.glance.LocalContext
import androidx.glance.LocalSize
import androidx.glance.action.ActionCallback
import androidx.glance.action.ActionParameters
import androidx.glance.action.actionParametersOf
import androidx.glance.action.actionRunCallback
import androidx.glance.action.actionStartActivity
import androidx.glance.action.clickable
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.provideContent
import androidx.glance.appwidget.updateAll
import androidx.glance.background
import androidx.glance.layout.Alignment
import androidx.glance.layout.Column
import androidx.glance.layout.defaultWeight
import androidx.glance.layout.Row
import androidx.glance.layout.Spacer
import androidx.glance.layout.fillMaxSize
import androidx.glance.layout.fillMaxWidth
import androidx.glance.layout.height
import androidx.glance.layout.padding
import androidx.glance.layout.width
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.Dp
import androidx.glance.unit.dp
import androidx.glance.unit.sp
import java.time.LocalDate
import java.time.YearMonth

class WorkbenchWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        provideContent { WidgetContent() }
    }

    @Composable
    private fun WidgetContent() {
        val context = LocalContext.current
        val size = LocalSize.current
        val cellW = ((size.width.value - 16f) / 7f).dp
        val opacity = Prefs.opacity(context)
        val bg = Color(android.graphics.Color.argb((opacity * 255) / 100, 22, 26, 23))
        val month = Prefs.displayMonth(context)
        val allTasks = WidgetRepository.cachedTasks(context)

        Column(
            modifier = GlanceModifier.fillMaxSize().background(bg).padding(8.dp)
        ) {
            MonthHeader(month)
            Spacer(modifier = GlanceModifier.height(6.dp))
            WeekdayHeader(cellW)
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
    }

    @Composable
    private fun MonthHeader(month: YearMonth) {
        Row(
            modifier = GlanceModifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = "‹",
                style = TextStyle(color = Color(0xFFE8E9E3), fontSize = 18.sp, fontWeight = FontWeight.Bold),
                modifier = GlanceModifier.clickable(actionRunCallback<MonthNavAction>(actionParametersOf("delta" to -1))).padding(6.dp)
            )
            Text(
                text = "${month.year}年${month.monthValue}月",
                style = TextStyle(color = Color(0xFFF4F4EE), fontSize = 14.sp, fontWeight = FontWeight.Bold),
                modifier = GlanceModifier.defaultWeight()
            )
            Text(
                text = "›",
                style = TextStyle(color = Color(0xFFE8E9E3), fontSize = 18.sp, fontWeight = FontWeight.Bold),
                modifier = GlanceModifier.clickable(actionRunCallback<MonthNavAction>(actionParametersOf("delta" to 1))).padding(6.dp)
            )
        }
    }

    @Composable
    private fun WeekdayHeader(cellW: Dp) {
        Row(modifier = GlanceModifier.fillMaxWidth()) {
            listOf("一", "二", "三", "四", "五", "六", "日").forEach { wd ->
                Text(
                    text = wd,
                    style = TextStyle(color = Color(0xFFB9BEB4), fontSize = 9.sp),
                    modifier = GlanceModifier.width(cellW)
                )
            }
        }
    }

    @Composable
    private fun MonthGrid(context: Context, month: YearMonth, allTasks: List<Task>, cellW: Dp) {
        val first = month.atDay(1)
        val offset = first.dayOfWeek.value - 1
        val gridStart = first.minusDays(offset.toLong())

        Column(modifier = GlanceModifier.fillMaxWidth()) {
            repeat(6) { week ->
                Row(modifier = GlanceModifier.fillMaxWidth()) {
                    repeat(7) { col ->
                        val date = gridStart.plusDays((week * 7 + col).toLong())
                        val inMonth = YearMonth.from(date) == month
                        val today = date == LocalDate.now()
                        DayCell(context, date, inMonth, today, tasksOnDate(allTasks, date), cellW)
                    }
                }
            }
        }
    }

    @Composable
    private fun DayCell(context: Context, date: LocalDate, inMonth: Boolean, today: Boolean, tasks: List<Task>, cellW: Dp) {
        Column(modifier = GlanceModifier.width(cellW).padding(1.dp)) {
            Text(
                text = date.dayOfMonth.toString(),
                style = TextStyle(
                    color = when {
                        today -> Color(0xFFFFD98A)
                        inMonth -> Color(0xFFF2F2EC)
                        else -> Color(0xFF6F766B)
                    },
                    fontSize = 9.sp,
                    fontWeight = if (today) FontWeight.Bold else FontWeight.Normal
                ),
                modifier = GlanceModifier.clickable(
                    actionStartActivity(
                        Intent(context, MainActivity::class.java).apply { putExtra("date", date.toString()) }
                    )
                )
            )
            tasks.take(2).forEach { t ->
                val done = t.done
                Text(
                    text = (if (done) "✓ " else "") + t.content,
                    style = TextStyle(
                        color = if (done) Color(0xFF9A9F96) else Color(0xFFA8D5A2),
                        fontSize = 8.sp
                    ),
                    maxLines = 1,
                    modifier = GlanceModifier.fillMaxWidth().clickable(
                        actionRunCallback<TaskToggleAction>(actionParametersOf("id" to t.id))
                    )
                )
            }
            if (tasks.size > 2) {
                Text(
                    text = "+${tasks.size - 2}",
                    style = TextStyle(color = Color(0xFFB9BEB4), fontSize = 8.sp)
                )
            }
        }
    }

    private fun tasksOnDate(tasks: List<Task>, date: LocalDate): List<Task> {
        return tasks.filter { t ->
            val s = runCatching { LocalDate.parse(t.startDate) }.getOrNull() ?: return@filter false
            val e = t.endDate?.let { runCatching { LocalDate.parse(it) }.getOrNull() } ?: s
            !date.isBefore(s) && !date.isAfter(e)
        }
    }
}

class MonthNavAction : ActionCallback() {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        val delta = parameters["delta"]?.toString()?.toIntOrNull() ?: 0
        val current = Prefs.displayMonth(context)
        Prefs.setDisplayMonth(context, current.plusMonths(delta.toLong()))
        WorkbenchWidget().updateAll(context)
    }
}

class TaskToggleAction : ActionCallback() {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        val id = parameters["id"]?.toString() ?: return
        WidgetRepository.toggle(context, id)
        WorkbenchWidget().updateAll(context)
    }
}
