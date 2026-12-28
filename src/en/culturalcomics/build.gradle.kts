import io.github.keiyoushi.gradle.api.ContentWarning

plugins {
    alias(kei.plugins.extension)
}

keiyoushi {
    name = "Cultural Comics"
    versionCode = 0
    contentWarning = ContentWarning.SAFE

    source {
        lang = "en"
        baseUrl = "https://comics.mw"
    }

    deeplink {
        path("/app/comic/..*")
        path("/app/chapter/..*")
    }
}

// The @Source processor only applies to the main source set.
tasks.matching { it.name.startsWith("ksp") && it.name.contains("UnitTest") }.configureEach {
    enabled = false
}
