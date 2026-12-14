# SketchPy Studio

SketchPy Studio is a Sketchware-inspired Android app builder. The Python/Flet UI lives in `src/`; the on-device compiler extension and its Dart/Kotlin bridge live in `flet_apk_compiler/`. These are maintained as normal repository source files instead of being generated only inside GitHub Actions.

## Build the Studio APK

Push to `main` or run **Build SketchPy Studio APK** from the repository's Actions tab. The workflow provisions Java 17, Python 3.12, Flet 1.1.4, Android API 35, and the ARM64 offline compiler assets; it builds an ARM64 APK, uploads it as a workflow artifact, and publishes a GitHub Release. The generated APK is distributed as an artifact/release asset rather than committed to Git.

The Android app's own APK compiler bundles AAPT2, `android.jar`, ECJ, D8, zipalign, and ApkSig so projects can be compiled on-device without downloading a build toolchain. The current bundled native binaries target ARM64 Android devices. The signing key included in the Studio build is a debug key; use a separately controlled signing process for apps intended for production distribution.

## Firebase Realtime Database

From the project list, open **Settings**, choose the Android project, import its matching `google-services.json`, enter or confirm the HTTPS Realtime Database URL, enable Firebase Realtime Database, and save. The import validates that the JSON contains a client for the project's exact Android package. It adds Firebase configuration resources and a small asynchronous Realtime Database REST client to that project's generated APK. The visual Component palette includes set/get examples once Firebase is configured.

This first offline Firebase integration supports Realtime Database REST reads and writes; it does not bundle Firebase Auth, Firestore, Analytics, or other Google SDKs. REST calls run as the unauthenticated client, so configure Firebase Realtime Database Security Rules appropriately and do not make private data publicly writable. `google-services.json` contains public client configuration, not a server credential.

## Local checks

Run `python -m compileall -q src flet_apk_compiler/src/flet_apk_compiler` for Python syntax validation. The complete Android release build requires the Android SDK, Flutter/Flet build dependencies, and network access for initial workflow provisioning; APK builds inside the installed app use the bundled ARM64 toolchain offline.
