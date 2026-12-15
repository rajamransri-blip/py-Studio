# SketchPy Studio

SketchPy Studio is a Sketchware-inspired Android app builder. Its Python/Flet UI is in `src/`. The on-device compiler and Dart/Kotlin bridge are in `flet_apk_compiler/` and are tracked as normal source files.

## Build the Studio APK

Push to `main` or run **Build SketchPy Studio APK** from GitHub Actions. The workflow provisions Java 17, Python 3.12, Flet 1.1.4, Android API 35 and ARM64 compiler assets. It builds an ARM64 APK, uploads a workflow artifact and publishes a GitHub Release.

The installed app bundles AAPT2, Android `android.jar`, Eclipse ECJ 3.18, D8, zipalign and ApkSig for offline project builds. ECJ 3.18 is pinned because newer ECJ batch `FileSystem` code references `javax.lang.model.SourceVersion`, which Android does not provide. The Studio APK uses a debug signing key. Sign user apps with a separately controlled release key before distribution. The IDE action menu uses the Flet 1.1.4-compatible `PopupMenuItem(content=...)` API.

## Projects, screens and widgets

The canvas supports separate Android Activities, such as `MainActivity` and `LoginActivity`. Each Activity has its own layout, widgets and event blocks. Add or select Activities from the **Screens** section of the canvas palette. In the logic workspace, use **Component → Open [Activity]** blocks to navigate between them. Android's back button returns to the prior Activity.

The widget palette includes layouts, text and input controls, switches, selection controls, progress indicators, image/video views and WebView. Reorder widgets on the canvas. Import images or videos from **⋮ → Configuration → Assets**, then assign them to an ImageView or VideoView. A VideoView with an assigned asset receives generated play-on-start logic.

The component palette includes Intent, SharedPreferences, Dialog, Timer, RequestNetwork, Vibrator and optional Firebase components. SharedPreferences are app-private and require no storage permission. Permission settings write selected entries into the generated manifest; Android runtime consent is still required where applicable.

## Configuration and storage

Open **⋮ → Configuration** for component toggles, Firebase settings, assets, project identity, manifest permissions and JAR dependencies. The optional All Files Access flow verifies Android's grant before moving project data to `/storage/emulated/0/All-Tool`; imported media is mirrored in `/storage/emulated/0/All-Tool/assets`. Without it, projects stay in app-private storage.

Import individual `.jar` files or download direct Maven Central artifacts using `group:artifact:version[:classifier]`. The compiler places imported JARs on the ECJ classpath and sends them to D8. AAR files and automatic transitive dependency resolution are not supported; add all required JARs yourself.

The All-Tool workspace bootstraps `assets`, `src/assets`, `lib`, `block`/`blocks`, `resources`, `preinstall`, `build` and `temp`. A manually copied project video under `project_<id>/src/assets/` appears in the Canvas asset selector when its filename is assigned to a VideoView, is generated as an `R.raw` resource, and is packaged into the debug APK. Valid `.jar` files dropped into the shared `lib` folder are synchronized into the selected project's `libs` folder before export and are used by both ECJ and D8. JSON block definitions in `block` or `blocks` are added to the Logic palette as data-only custom blocks; arbitrary code is never executed by the app.

The repository's [`assets/` upload area](assets/README.md) includes a `preinstall` slot for optional files such as `core-lambda-stubs.jar`, `android.jar.zip`, `dexs.zip`, `libs.zip`, `jaisw.activity-1.11.0` and `testkey.zip`. These placeholders do not replace the reproducible CI toolchain automatically; the workflow always checks out the repository first, then provisions its build tools, runs tests, and builds the APK from the checked-out source.

## Firebase scope

Import the matching `google-services.json` and select the services to generate REST-based Firebase components. Supported operations are Realtime Database get/set, email/password Authentication sign-up/sign-in, and upload of packaged app assets to Firebase Storage. The app does not bundle Firebase SDKs and does not implement Firestore, OAuth, phone/MFA, token refresh, Storage downloads or resumable uploads. Firebase Security Rules remain the authorization boundary. Never include service-account credentials in a client app.

## Checks

Run `python -m compileall -q src flet_apk_compiler/src/flet_apk_compiler` and `python -m unittest discover -s tests -v` for local source checks. GitHub Actions builds the actual ARM64 Studio APK; the Android SDK and Flutter/Flet toolchain are not included in the local Python development environment.
