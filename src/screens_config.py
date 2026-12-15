import asyncio
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

import flet as ft

from state import is_firebase_database_url, parse_google_services_json, _safe_pkg


PERMISSION_OPTIONS = [
    ("android.permission.CAMERA", "Camera"),
    ("android.permission.RECORD_AUDIO", "Microphone / audio recording"),
    ("android.permission.MODIFY_AUDIO_SETTINGS", "Modify audio settings"),
    ("android.permission.READ_MEDIA_IMAGES", "Read images (Android 13+)"),
    ("android.permission.READ_MEDIA_VIDEO", "Read videos (Android 13+)"),
    ("android.permission.READ_MEDIA_AUDIO", "Read audio (Android 13+)"),
    ("android.permission.READ_MEDIA_VISUAL_USER_SELECTED", "Selected photos and videos (Android 14+)"),
    ("android.permission.ACCESS_FINE_LOCATION", "Precise location"),
    ("android.permission.ACCESS_COARSE_LOCATION", "Approximate location"),
    ("android.permission.ACCESS_BACKGROUND_LOCATION", "Background location"),
    ("android.permission.POST_NOTIFICATIONS", "Notifications"),
    ("android.permission.VIBRATE", "Vibration"),
    ("android.permission.READ_PHONE_STATE", "Read phone state"),
    ("android.permission.READ_PHONE_NUMBERS", "Read phone numbers"),
    ("android.permission.ANSWER_PHONE_CALLS", "Answer phone calls"),
    ("android.permission.READ_CONTACTS", "Read contacts"),
    ("android.permission.WRITE_CONTACTS", "Write contacts"),
    ("android.permission.GET_ACCOUNTS", "Read accounts"),
    ("android.permission.CALL_PHONE", "Place calls"),
    ("android.permission.SEND_SMS", "Send SMS"),
    ("android.permission.READ_SMS", "Read SMS"),
    ("android.permission.RECEIVE_SMS", "Receive SMS"),
    ("android.permission.RECEIVE_MMS", "Receive MMS"),
    ("android.permission.READ_CALENDAR", "Read calendar"),
    ("android.permission.WRITE_CALENDAR", "Write calendar"),
    ("android.permission.BLUETOOTH_CONNECT", "Bluetooth connect"),
    ("android.permission.BLUETOOTH_SCAN", "Bluetooth scan"),
    ("android.permission.BLUETOOTH_ADVERTISE", "Bluetooth advertise"),
    ("android.permission.NFC", "Near-field communication"),
    ("android.permission.BODY_SENSORS", "Body sensors"),
    ("android.permission.ACTIVITY_RECOGNITION", "Physical activity recognition"),
    ("android.permission.ACCESS_NETWORK_STATE", "Network state"),
    ("android.permission.ACCESS_WIFI_STATE", "Wi-Fi state"),
    ("android.permission.CHANGE_WIFI_STATE", "Change Wi-Fi state"),
    ("android.permission.WAKE_LOCK", "Keep device awake"),
    ("android.permission.REQUEST_INSTALL_PACKAGES", "Install APK packages"),
    ("android.permission.SCHEDULE_EXACT_ALARM", "Schedule exact alarms"),
    ("android.permission.READ_EXTERNAL_STORAGE", "Read shared storage (legacy)"),
    ("android.permission.WRITE_EXTERNAL_STORAGE", "Write shared storage (legacy)"),
]


def _download_maven_jar(coordinate: str) -> tuple[str, bytes]:
    parts = [part.strip() for part in coordinate.split(":")]
    if len(parts) not in (3, 4) or any(not part for part in parts):
        raise ValueError("Use Maven coordinates group:artifact:version[:classifier].")
    group, artifact, version = parts[:3]
    classifier = parts[3] if len(parts) == 4 else ""
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) for part in (group, artifact, version) + ((classifier,) if classifier else ())):
        raise ValueError("Coordinates may contain only letters, numbers, dot, underscore and hyphen.")
    filename = f"{artifact}-{version}{('-' + classifier) if classifier else ''}.jar"
    relative = "/".join(group.split(".")) + f"/{artifact}/{version}/{filename}"
    url = "https://repo.maven.apache.org/maven2/" + relative
    request = urllib.request.Request(url, headers={"User-Agent": "SketchPy-Studio/1.1"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content = response.read(50 * 1024 * 1024 + 1)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"Maven Central returned HTTP {exc.code} for {coordinate}.") from exc
    if not content or len(content) > 50 * 1024 * 1024:
        raise ValueError("The downloaded JAR is empty or exceeds the 50 MB limit.")
    if not content.startswith(b"PK\x03\x04"):
        raise ValueError("The download is not a valid ZIP/JAR archive.")
    return filename, content


def build_configuration_screen(page: ft.Page, store, navigate_back, firebase_picker, asset_picker):
    active_tab = {"value": "Libraries"}
    body = ft.Container(expand=True)
    tab_buttons = {}
    project_dd = ft.Dropdown(
        label="Android project",
        value=str(store.current_idx),
        dense=True,
        options=[ft.dropdown.Option(key=str(i), text=p.get("name", f"Project {i + 1}")) for i, p in enumerate(store.projects)],
    )

    def choose_project(e):
        try:
            store.current_idx = max(0, min(int(project_dd.value or 0), len(store.projects) - 1))
        except (TypeError, ValueError):
            store.current_idx = 0
        render(active_tab["value"])

    project_dd.on_change = choose_project

    def project_card(content):
        return ft.Container(
            bgcolor="#101727",
            border=ft.Border.all(1, "#22304D"),
            border_radius=14,
            padding=12,
            content=content,
        )

    def status(text="", color="#94A3B8"):
        return ft.Text(text, size=10.5, color=color, selectable=True)

    def render_libraries():
        p = store.project
        component_switch = ft.Switch(
            label="Enable Sketchware-style App Components",
            value=p.get("app_components_enabled", True),
        )
        message = status()
        coordinate = ft.TextField(label="Maven Central coordinate", hint_text="group:artifact:version", dense=True)

        async def import_jars(e):
            try:
                files = await asset_picker.pick_files(
                    dialog_title="Import JAR library",
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["jar"],
                    allow_multiple=True,
                    with_data=True,
                )
                if not files:
                    return
                for item in files:
                    store.add_library(item.name, item.bytes or b"")
                store.save()
                render("Libraries")
            except Exception as ex:
                message.value = f"Import failed: {ex}"
                message.color = "#F87171"
                page.update()

        async def download_jar(e):
            raw = (coordinate.value or "").strip()
            message.value = "Downloading from Maven Central…"
            message.color = "#FBBF24"
            page.update()
            try:
                filename, data = await asyncio.to_thread(_download_maven_jar, raw)
                store.add_library(filename, data)
                store.save()
                render("Libraries")
            except Exception as ex:
                message.value = f"Download failed: {ex}"
                message.color = "#F87171"
                page.update()

        def remove_library(filename):
            store.remove_library(filename)
            render("Libraries")

        libraries = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(name, size=11, color="#E2E8F0", selectable=True),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="#FDA4AF", on_click=lambda e, n=name: remove_library(n)),
                ],
            )
            for name in store.project_libraries()
        ] or [ft.Text("No JAR libraries added yet.", size=11, color="#94A3B8")]

        def save_components(e):
            store.project["app_components_enabled"] = bool(component_switch.value)
            store.save()
            message.value = "Component palette setting saved."
            message.color = "#34D399"
            page.update()

        def use_pys(e):
            ok = store.use_pys_folder()
            message.value = "Projects and shared assets are now saved in /storage/emulated/0/All-Tool/assets." if ok else "Shared All-Tool folder is unavailable; allow All Files Access in first-time setup."
            message.color = "#34D399" if ok else "#FBBF24"
            page.update()

        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=10,
            controls=[
                ft.Text("Libraries & App Components", size=18, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                project_card(ft.Column(spacing=8, controls=[component_switch, ft.Button("Save Component Setting", on_click=save_components)])),
                project_card(ft.Column(spacing=8, controls=[
                    ft.Text("JAR Dependencies", size=14, weight=ft.FontWeight.W_700, color="#06B6D4"),
                    coordinate,
                    ft.Row(wrap=True, controls=[ft.Button("Download from Maven Central", on_click=download_jar), ft.OutlinedButton("Import .jar from phone", on_click=import_jars)]),
                    ft.Text("Direct JARs only: AARs and automatic transitive dependency resolution are not supported. Add each required JAR. Imported libraries are compiled by ECJ and packaged by D8.", size=10, color="#94A3B8"),
                    ft.Column(spacing=2, controls=libraries),
                ])),
                project_card(ft.Column(spacing=8, controls=[
                    ft.Text("Project Storage", size=14, weight=ft.FontWeight.W_700, color="#06B6D4"),
                    ft.Text(f"Current location: {store.root_dir}", size=10, color="#CBD5E1", selectable=True),
                    ft.Text("SharedPreferences are app-private and need no storage permission. Project JSON, generated source, imported assets and JARs are kept under All-Tool when All Files Access is granted; imported media is mirrored in All-Tool/assets.", size=10, color="#94A3B8"),
                    ft.Button("Use shared All-Tool folder", on_click=use_pys),
                    message,
                ])),
            ],
        )

    def render_firebase():
        p = store.project
        config = dict(p.get("firebase", {}))
        db_switch = ft.Switch(label="Realtime Database REST", value=bool(config.get("database_enabled", config.get("enabled", False))))
        auth_switch = ft.Switch(label="Firebase Authentication (email/password REST)", value=bool(config.get("auth_enabled", config.get("enabled", False))))
        storage_switch = ft.Switch(label="Firebase Storage uploads", value=bool(config.get("storage_enabled", config.get("enabled", False))))
        url_tf = ft.TextField(label="Realtime Database URL (optional unless Database is enabled)", value=config.get("database_url", ""), dense=True)
        state = status()

        def refresh_message():
            if config.get("google_app_id"):
                state.value = f"Imported {config.get('project_id', '')} • package {config.get('package_name', '')} • bucket {config.get('storage_bucket') or 'not configured'}"
                state.color = "#34D399"
            else:
                state.value = "Import the google-services.json matching this app's exact package name."
                state.color = "#94A3B8"

        async def import_services(e):
            try:
                files = await firebase_picker.pick_files(
                    dialog_title="Choose google-services.json",
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["json"],
                    allow_multiple=False,
                    with_data=True,
                )
                if not files:
                    return
                parsed = parse_google_services_json(files[0].bytes or b"", _safe_pkg(p.get("pkg", "")))
                config.update(parsed)
                p["firebase"] = config
                url_tf.value = parsed.get("database_url", "")
                state.value = f"Imported {parsed['project_id']}. Choose services and save."
                state.color = "#34D399"
                store.save()
                page.update()
            except Exception as ex:
                state.value = f"Import failed: {ex}"
                state.color = "#F87171"
                page.update()

        def ensure_component(service, name, icon, color, desc):
            components = p.setdefault("components", [])
            if not any(c.get("type") == service for c in components):
                components.append({"name": name, "type": service, "icon": icon, "color": color, "desc": desc})

        def save_firebase(e):
            if not config.get("google_app_id") or not config.get("api_key"):
                state.value = "Import a matching google-services.json before enabling a Firebase service."
                state.color = "#F87171"
                page.update()
                return
            if db_switch.value and not is_firebase_database_url(url_tf.value or ""):
                state.value = "Database requires an HTTPS Firebase Realtime Database URL."
                state.color = "#F87171"
                page.update()
                return
            if storage_switch.value and not config.get("storage_bucket"):
                state.value = "The imported JSON has no Storage bucket; configure Firebase Storage in the Firebase console and re-import."
                state.color = "#F87171"
                page.update()
                return
            config.update({
                "enabled": bool(db_switch.value or auth_switch.value or storage_switch.value),
                "database_enabled": bool(db_switch.value),
                "auth_enabled": bool(auth_switch.value),
                "storage_enabled": bool(storage_switch.value),
                "database_url": (url_tf.value or "").strip(),
                "package_name": _safe_pkg(p.get("pkg", "")),
            })
            p["firebase"] = config
            if db_switch.value:
                ensure_component("FirebaseDB", "fb", "🔥", "#EA580C", "Realtime Database REST get/set")
            if auth_switch.value:
                ensure_component("FirebaseAuth", "auth", "🔐", "#7C3AED", "Firebase email/password Authentication REST")
            if storage_switch.value:
                ensure_component("FirebaseStorage", "storage", "☁️", "#0284C7", "Upload packaged app assets to Firebase Storage")
            store.save()
            state.value = "Firebase service settings saved. Generated apps use client REST APIs; Firebase Security Rules still control access."
            state.color = "#34D399"
            page.update()

        refresh_message()
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=10,
            controls=[
                ft.Text("Firebase Services", size=18, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                project_card(ft.Column(spacing=9, controls=[
                    ft.Text("Configuration", size=14, weight=ft.FontWeight.W_700, color="#06B6D4"),
                    ft.Button("Import google-services.json", on_click=import_services),
                    state,
                    db_switch,
                    url_tf,
                    auth_switch,
                    storage_switch,
                    ft.Button("Save Firebase Settings", on_click=save_firebase),
                ])),
                project_card(ft.Text("Scope: Realtime Database get/set, email/password signup/sign-in and upload of packaged raw assets. No Firestore, OAuth/phone/MFA, token refresh, downloads, resumable uploads or Firebase SDK parity. Never embed service-account keys; secure data with Firebase Rules.", size=10, color="#94A3B8")),
            ],
        )

    def render_assets():
        state = status()
        icon_names = [name for name in store.project_assets() if name.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        icon_selector = ft.Dropdown(
            label="Launcher icon from project Assets",
            value=store.project.get("icon_asset", "") if store.project.get("icon_asset") in icon_names else "",
            options=[ft.dropdown.Option(key="", text="Generated SketchPy icon")] + [ft.dropdown.Option(key=name, text=name) for name in icon_names],
            dense=True,
        )

        def save_icon_choice(e):
            try:
                store.set_launcher_icon(icon_selector.value or None)
                state.value = "Launcher icon selection saved; a generated icon.pack is included in the APK build assets."
                state.color = "#34D399"
            except Exception as ex:
                state.value = str(ex)
                state.color = "#F87171"
            page.update()

        async def pick_icon(e):
            try:
                picked = await asset_picker.pick_files(
                    dialog_title="Choose launcher icon image",
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png", "jpg", "jpeg", "webp"],
                    allow_multiple=False,
                    with_data=True,
                )
                if not picked:
                    return
                filename = store.add_asset(picked[0].name, picked[0].bytes or b"")
                store.set_launcher_icon(filename)
                state.value = f"Launcher icon set to {filename}; icon.pack will be bundled on the next build."
                state.color = "#34D399"
                render("Assets")
            except Exception as ex:
                state.value = f"Icon import failed: {ex}"
                state.color = "#F87171"
                page.update()

        async def import_assets(e):
            try:
                files = await asset_picker.pick_files(
                    dialog_title="Add images, video or audio to this app",
                    file_type=ft.FilePickerFileType.ANY,
                    allow_multiple=True,
                    with_data=True,
                )
                if not files:
                    return
                added = []
                for item in files:
                    added.append(store.add_asset(item.name, item.bytes or b""))
                store.save()
                state.value = "Added: " + ", ".join(added)
                state.color = "#34D399"
                render("Assets")
            except Exception as ex:
                state.value = f"Asset import failed: {ex}"
                state.color = "#F87171"
                page.update()

        def delete_asset(filename):
            store.remove_asset(filename)
            for activity_name in store.activity_names():
                for widget in store.activity_widgets_for(activity_name):
                    if widget.get("asset") == filename:
                        widget.pop("asset", None)
            store.save()
            render("Assets")

        files = store.project_assets()
        rows = []
        for filename in files:
            rows.append(ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[ft.Column(expand=True, spacing=1, controls=[ft.Text(filename, size=11, color="#E2E8F0", selectable=True), ft.Text("Packaged into generated APK", size=9, color="#64748B")]), ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="#FDA4AF", on_click=lambda e, n=filename: delete_asset(n))],
            ))
        if not rows:
            rows = [ft.Text("No assets yet. Import a video/image here, then select it on the matching canvas widget.", size=11, color="#94A3B8")]
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=10,
            controls=[
                ft.Text("Assets Manager", size=18, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                project_card(ft.Column(spacing=8, controls=[
                    ft.Text("Launcher icon", size=14, weight=ft.FontWeight.W_700, color="#06B6D4"),
                    ft.Text("Choose a PNG/JPEG/WebP image. The exporter creates drawable/app_icon and a packaged build_assets/icon.pack. If none is selected, it generates a simple default vector icon.", size=10, color="#94A3B8"),
                    icon_selector,
                    ft.Row(wrap=True, controls=[ft.OutlinedButton("Pick icon from phone", on_click=pick_icon), ft.Button("Save icon choice", on_click=save_icon_choice)]),
                ])),
                project_card(ft.Column(spacing=8, controls=[
                    ft.Text("Phone assets", size=14, weight=ft.FontWeight.W_700, color="#06B6D4"),
                    ft.Text("Images, audio and video are copied into the All-Tool project folder, mirrored in All-Tool/assets and packaged in the generated APK. Imports over 150 MB are rejected to avoid exhausting phone memory.", size=10, color="#94A3B8"),
                    ft.Button("Import files from phone", on_click=import_assets),
                    ft.Column(spacing=5, controls=rows),
                    state,
                ])),
            ],
        )

    def render_manifest():
        p = store.project
        name_tf = ft.TextField(label="Application label", value=p.get("name", "My App"), dense=True)
        pkg_tf = ft.TextField(label="Android package name", value=p.get("pkg", "com.example.app"), dense=True)
        version_tf = ft.TextField(label="Version name", value=p.get("ver", "1.0"), dense=True)
        sdk_tf = ft.TextField(label="Min / target SDK", value=p.get("sdk", "24 / 35"), dense=True)
        custom_tf = ft.TextField(label="Additional permissions (comma-separated)", value=", ".join(p.get("custom_permissions", [])), dense=True, multiline=True)
        state = status("INTERNET is included automatically for network/Firebase components.")

        def save_manifest(e):
            package = _safe_pkg(pkg_tf.value or "")
            if not name_tf.value or not name_tf.value.strip():
                state.value = "Enter an application label."
                state.color = "#F87171"
                page.update()
                return
            p["name"] = name_tf.value.strip()
            p["pkg"] = package
            p["ver"] = (version_tf.value or "1.0").strip()
            p["sdk"] = (sdk_tf.value or "24 / 35").strip()
            p["custom_permissions"] = [x.strip() for x in (custom_tf.value or "").split(",") if x.strip()]
            firebase = p.get("firebase", {})
            if firebase.get("package_name") != package:
                firebase["enabled"] = False
                firebase["database_enabled"] = False
                firebase["auth_enabled"] = False
                firebase["storage_enabled"] = False
                state.value = f"Saved manifest. Firebase was disabled because its imported package does not match {package}; re-import google-services.json."
                state.color = "#FBBF24"
            else:
                state.value = "Manifest settings saved; generated AndroidManifest.xml will use the selected permissions."
                state.color = "#34D399"
            store.save()
            page.update()

        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=10,
            controls=[
                ft.Text("Manifest & App Identity", size=18, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                project_card(ft.Column(spacing=8, controls=[
                    name_tf,
                    pkg_tf,
                    ft.Row(controls=[version_tf, sdk_tf], spacing=8),
                    custom_tf,
                    ft.Text("Package identity, version and permissions below are written into the generated APK manifest. Permission prompts are handled by Android at runtime and are not auto-granted.", size=10, color="#94A3B8"),
                    ft.Button("Save Manifest Settings", on_click=save_manifest),
                    state,
                ])),
            ],
        )

    def render_permissions():
        p = store.project
        selected = set(p.get("permissions", ["android.permission.VIBRATE"]))
        checks = []
        for permission, label in PERMISSION_OPTIONS:
            checks.append(ft.Checkbox(label=label, value=permission in selected, data=permission))
        state = status()

        def save_permissions(e):
            p["permissions"] = [check.data for check in checks if check.value]
            store.save()
            state.value = f"Saved {len(p['permissions'])} optional permission(s). INTERNET remains included automatically."
            state.color = "#34D399"
            page.update()

        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
            controls=[
                ft.Text("Permissions", size=18, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                ft.Text("Select only permissions your app needs. Android still requires runtime consent for dangerous permissions; adding a manifest entry does not grant access.", size=10, color="#94A3B8"),
                project_card(ft.Column(spacing=3, controls=checks)),
                ft.Button("Save Permissions to Manifest", on_click=save_permissions),
                state,
            ],
        )

    renderers = {
        "Libraries": render_libraries,
        "Firebase": render_firebase,
        "Assets": render_assets,
        "Manifest": render_manifest,
        "Permissions": render_permissions,
    }

    def render(tab):
        active_tab["value"] = tab
        for name, button in tab_buttons.items():
            selected = name == tab
            button.bgcolor = "#0D2030" if selected else "#101727"
            button.border = ft.Border.only(bottom=ft.BorderSide(2, "#06B6D4" if selected else "transparent"))
            button.content.color = "#06B6D4" if selected else "#94A3B8"
        body.content = ft.Container(expand=True, padding=12, content=renderers[tab]())
        page.update()

    for tab in renderers:
        tab_buttons[tab] = ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            padding=ft.Padding.symmetric(vertical=10, horizontal=3),
            bgcolor="#101727",
            content=ft.Text(tab, size=10, weight=ft.FontWeight.W_700, color="#94A3B8"),
            on_click=lambda e, t=tab: render(t),
        )

    header = ft.Container(
        height=56,
        bgcolor="#101727",
        border=ft.Border.only(bottom=ft.BorderSide(1, "#22304D")),
        padding=ft.Padding.symmetric(horizontal=8),
        content=ft.Row(
            spacing=8,
            controls=[
                ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color="#F8FAFC", on_click=lambda e: navigate_back()),
                ft.Column(expand=True, spacing=1, controls=[ft.Text("Configuration", size=15, weight=ft.FontWeight.W_800, color="#F8FAFC"), project_dd]),
            ],
        ),
    )
    render("Libraries")
    return ft.Column(
        expand=True,
        spacing=0,
        controls=[header, ft.Row(spacing=0, controls=list(tab_buttons.values())), body],
    )
