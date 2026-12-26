package com.dnggr.lostrealm

import android.os.Bundle
import io.flutter.embedding.android.FlutterActivity

class MainActivity : FlutterActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        askForSmoothest()
    }

    /** Many phones hold an app at 60 frames a second unless it asks for
     *  more. Asks for the fastest rate the screen has at its own size. */
    @Suppress("DEPRECATION")
    private fun askForSmoothest() {
        val screen = windowManager.defaultDisplay ?: return
        val now = screen.mode
        val best = screen.supportedModes
            .filter {
                it.physicalWidth == now.physicalWidth &&
                    it.physicalHeight == now.physicalHeight
            }
            .maxByOrNull { it.refreshRate } ?: return
        window.attributes = window.attributes.apply {
            preferredDisplayModeId = best.modeId
        }
    }
}
