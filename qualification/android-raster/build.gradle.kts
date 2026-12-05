plugins {
    id("com.android.application") version "8.13.2"
    id("org.jetbrains.kotlin.android") version "2.4.20"
}
android {
    namespace = "com.faceclaw.arabic.diagnostic"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.faceclaw.arabic.diagnostic"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
kotlin { jvmToolchain(17) }
