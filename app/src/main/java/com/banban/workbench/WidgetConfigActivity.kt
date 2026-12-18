package com.banban.workbench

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
