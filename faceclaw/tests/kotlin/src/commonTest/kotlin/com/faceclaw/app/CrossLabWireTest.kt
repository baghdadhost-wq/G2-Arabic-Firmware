package com.faceclaw.app

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** Synthetic public transport evidence; no radio, user data or vendor firmware. */
class CrossLabWireTest {
    private fun ByteArray.hex(): String = joinToString("") { (it.toInt() and 255).toString(16).padStart(2, '0') }
    private fun packetsJson(packets: List<ByteArray>): String = packets.joinToString(",", "[", "]") { "\"${it.hex()}\"" }

    @Test
    fun writeCrossLabWireVectors() {
        val masks = listOf(3, 3, 1, 1, 2, 2, 3, 3)
        val mtus = listOf(23, 247, 517, 23, 247, 517, 23, 247)
        val transport = CfwTransport(testPlatform())
        try {
            val records = masks.indices.map { i ->
                val body = ByteArray(511 + i * 19) { j -> ((j * 31 + j / 7 + i % 2) and 255).toByte() }
                val stream = (250 + i * 3) and 255
                val mask = masks[i]
                val mtu = mtus[i]
                val raw = CfwTransport.frame(body, stream, mask, mtu)
                val compressed = transport.encode(body, stream, mask, mtu)
                assertTrue(raw.isNotEmpty() && compressed.isNotEmpty())
                assertTrue((raw + compressed).all { it.size <= mtu - 3 })
                assertEquals(stream, raw.first()[2].toInt() and 255)
                """{"mask":$mask,"mtu":$mtu,"stream":$stream,"body":"${body.hex()}","raw":${packetsJson(raw)},"compressed":${packetsJson(compressed)}}"""
            }
            writeRecordingFixture("cross-wire.json", """{"schema":"faceclaw-cross-wire/1","records":[${records.joinToString(",")}],"ackPolicy":${ackPolicyJson()},"orderedPolicy":${orderedPolicyJson()}}""")
        } finally {
            transport.close()
        }
    }

    /** Outcomes from production companion policy, not a second implementation. */
    private fun ackPolicyJson(): String {
        fun message(sid: Int, size: Int, stream: Int = 71) =
            OutboundMessage("test", "cross-lab", sid, 0, stream, ByteArray(size) { 28 }, 3500, 0, true)

        val deadlines = listOf(
            Triple(1000L, 1000L, 0L),
            Triple(1000L, 1000L, 2500L),
            Triple(1000L, 6200L, 2500L),
            Triple(1000L, 1000L, 900L),
        ).joinToString(",") { (sent, write, ack) ->
            "[$sent,$write,$ack,${CfwMessageWindow.ackDeadline(sent, write, ack)}]"
        }
        fun admission(count: Int, stock: Boolean, sid: Int, size: Int): String {
            val flight = List(count) { i -> message(if (stock && i == 0) 1 else CfwTransport.SID, 1) }
            return "[$count,$stock,$sid,$size,${CfwMessageWindow.admitsSmallMessage(flight, message(sid, size))}]"
        }
        val admission = listOf(
            admission(3, false, 240, 512), admission(7, false, 240, 512),
            admission(8, false, 240, 512), admission(3, false, 240, 513),
            admission(3, true, 240, 512), admission(3, false, 1, 1),
        ).joinToString(",")
        fun attempt(required: Int): String {
            val msg = message(CfwTransport.SID, 1)
            msg.cfwRequiredLenses = required
            val crc = msg.cfwChecksum
            fun ack(lens: Int, stream: Int = 71, id: Int = 0, size: Int = 1, checksum: Int = crc, nack: Boolean = false) =
                CfwTransport.Ack(nack, stream, id, lens, size, checksum)
            val events = if (required == 3) listOf(
                ack(1, stream = 70), ack(1, id = 1), ack(1, size = 2), ack(1, checksum = 0),
                ack(2), ack(2), ack(1), ack(1, size = 0, checksum = 0, nack = true), ack(2),
            ) else listOf(ack(2))
            val steps = events.joinToString(",") { event ->
                "[${event.streamId},${event.messageId},${event.lens},${event.size},${event.checksum},${event.nack},${msg.acceptCfwAck(event)},${msg.cfwAckLenses},${msg.cfwRetryPending},${msg.isCfwAcked}]"
            }
            return """{"required":$required,"stream":71,"size":1,"checksum":$crc,"steps":[$steps]}"""
        }
        return """{"schema":"faceclaw-ack-policy/1","deadlines":[$deadlines],"admission":[$admission],"attempts":[${attempt(3)},${attempt(2)}]}"""
    }

    /** Export real ordered window outcomes with fixed synthetic IDs, no radio/device data. */
    private fun orderedPolicyJson(): String {
        fun message(id: Int, sid: Int, required: Int, mask: Int, retry: Boolean, deadline: Long): OutboundMessage =
            OutboundMessage("test", "ordered-$id", sid, 0, id, byteArrayOf(28), 3500, 0, true).also {
                it.cfwRequiredLenses = required
                it.cfwAckLenses = mask
                it.cfwRetryPending = retry
                it.ackDeadlineAtMs = deadline
            }
        fun row(id: String, now: Long, headMask: Int, headRetry: Boolean, tailRetry: Boolean, stockOnly: Boolean = false): String {
            val stock = message(0, 1, 3, 0, false, 1)
            val messages = if (stockOnly) listOf(stock) else listOf(
                stock, message(1, CfwTransport.SID, 3, headMask, headRetry, 100),
                message(2, CfwTransport.SID, 2, 2, tailRetry, 100),
            )
            val inputs = messages.joinToString(",") {
                "[${it.magic},${it.sid},${it.cfwRequiredLenses},${it.cfwAckLenses},${it.cfwRetryPending},${it.ackDeadlineAtMs}]"
            }
            val head = CfwMessageWindow.acknowledgedHead(messages)?.magic
            val replay = CfwMessageWindow.replayWindow(messages, now).joinToString(",") { it.magic.toString() }
            return """{"id":"$id","now":$now,"messages":[$inputs],"head":$head,"replay":[$replay]}"""
        }
        val cases = listOf(
            row("before-deadline", 99, 0, false, false),
            row("expired-head", 100, 0, false, false),
            row("complete-head", 100, 3, false, false),
            row("tail-nack", 100, 3, false, true),
            row("head-nack", 100, 3, true, true),
            row("stock-only", 100, 0, false, false, true),
        )
        return """{"schema":"faceclaw-ordered-policy/1","cases":[${cases.joinToString(",")}]}"""
    }
}
