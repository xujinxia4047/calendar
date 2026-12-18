package com.banban.workbench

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
