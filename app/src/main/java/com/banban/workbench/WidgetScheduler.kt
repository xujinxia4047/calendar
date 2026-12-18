package com.banban.workbench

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
