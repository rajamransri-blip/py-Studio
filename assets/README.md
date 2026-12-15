# Optional repository assets

This directory is intentionally kept lightweight. Upload optional user-provided files here when you want GitHub Actions or an advanced local build to reuse them.

Recommended locations:

- `assets/preinstall/` — offline toolchain bundles such as `android.jar.zip`, `dexs.zip`, `libs.zip`, `testkey.zip`, or `jaisw.activity-1.11.0`.
- `assets/lib/` — valid dependency JAR files such as `core-lambda-stubs.jar`.

Do not commit secrets, signing keys, or very large binaries unless the repository policy allows it. The app's runtime shared storage is `/storage/emulated/0/All-Tool`; its editable folders are created automatically: `assets`, `src/assets`, `lib`, `block`/`blocks`, `resources`, `preinstall`, `build`, and `temp`.

Manual project videos belong in `All-Tool/project_<id>/src/assets/`. The Canvas VideoView asset selector discovers them and the APK exporter copies them into `res/raw`.
