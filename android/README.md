# Castling Android wrapper (free, no Play Store needed)

This is a tiny Android Studio project that wraps the live Castling PWA in a WebView so you
can produce a real `.apk` for sideload testing **for free**.

## Build an APK

1. Install **Android Studio** (free): https://developer.android.com/studio
2. Open this `android` folder as a project.
3. Let Gradle sync once (it downloads the Android SDK components automatically).
4. Menu **Build → Build Bundle(s)/APK(s) → Build APK(s)**.
5. The APK appears at `app/build/outputs/apk/debug/app-debug.apk`.
6. Copy it to your phone and open it (allow "Install unknown apps").

No Google Play account or $25 fee is required to sideload.

## Why no APK was generated in the main environment

The build environment here has Java, but no Android SDK, Gradle or signing tools, so a real
APK cannot be produced here. This project lets you build one with the free official tools.

If you do not need a file named `.apk`, the simplest free option is the PWA itself: open
https://castling-dyiw.onrender.com in Chrome → menu → **Install app**. That gives a home-screen
icon and full-screen app with no build step at all.
