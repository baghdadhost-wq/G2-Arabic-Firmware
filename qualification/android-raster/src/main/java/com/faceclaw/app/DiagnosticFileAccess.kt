package com.faceclaw.app

// The production Android actual readFileData body, isolated for this diagnostic
// because OpenTypeNames is compiled as ordinary JVM Kotlin here.
internal fun readFileData(path: String): ByteArray {
    val file = java.io.File(path)
    require(file.isFile && file.canRead() && file.length() <= Int.MAX_VALUE)
    return file.readBytes()
}
