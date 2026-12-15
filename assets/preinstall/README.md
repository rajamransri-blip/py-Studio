# Preinstall upload slot

Place optional offline build inputs here when needed:

- `core-lambda-stubs.jar`
- `android.jar.zip`
- `dexs.zip`
- `libs.zip`
- `jaisw.activity-1.11.0` (JAR/AAR bundle as supplied)
- `testkey.zip`

These are upload slots only. The checked-in workflow continues to use its reproducible Android/Flet toolchain unless a future workflow change explicitly consumes a supplied file. Never upload production signing credentials here.
