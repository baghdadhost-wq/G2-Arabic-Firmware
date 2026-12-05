package com.faceclaw.app

import java.io.File
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import kotlin.test.Test
import kotlin.test.assertTrue

/** Runs only when the reviewed lab checkout is explicitly configured by CI. */
class LiveLabHostTest {
    @Test
    fun productionSessionExchangesActualPacketsWithIndependentLiveRenderer() {
        val script = System.getenv("FACECLAW_LIVE_LAB_SCRIPT")
        if (script.isNullOrEmpty()) {
            // Normal local builds do not fetch a peer or execute external code.
            // Dedicated CI sets REQUIRE_LIVE_LAB, so omission there fails closed.
            assertTrue(System.getenv("REQUIRE_LIVE_LAB") != "1", "pinned lab script required")
            return
        }
        val file = File(script).canonicalFile
        assertTrue(file.isFile && file.name == "host-link.cjs", "invalid lab endpoint")
        val child = ProcessBuilder("node", file.path).redirectError(ProcessBuilder.Redirect.INHERIT).start()
        val input = child.outputStream.bufferedWriter()
        val output = child.inputStream.bufferedReader()
        val executor = Executors.newSingleThreadExecutor { task ->
            Thread(task, "live-lab-reader").apply { isDaemon = true }
        }
        val lock = Any()
        fun exchange(line: String): String = synchronized(lock) {
            assertTrue(line.length <= 200_000)
            input.write(line)
            input.newLine()
            input.flush()
            try {
                executor.submit<String> { output.readLine() ?: error("lab EOF") }.get(4, TimeUnit.SECONDS)
            } catch (e: Exception) {
                child.destroyForcibly()
                throw e
            }
        }
        try {
            qualifyLiveLab(::exchange)
            println("LIVE_LAB_HOST_SESSION_VERIFIED")
        } finally {
            child.destroyForcibly()
            child.waitFor(5, TimeUnit.SECONDS)
            executor.shutdownNow()
            input.close()
            output.close()
        }
    }
}
