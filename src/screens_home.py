import flet as ft
from state import is_firebase_database_url, parse_google_services_json


def build_home_screen(page: ft.Page, store, navigate, trigger_quick_build, firebase_picker, asset_picker=None):
    list_col = ft.Column(spacing=11, scroll=ft.ScrollMode.AUTO, expand=True)
    count_txt = ft.Text(f"MY PROJECTS ({len(store.projects)})", size=11, weight=ft.FontWeight.W_800, color="#94A3B8")
    def open_project(idx: int):
        store.current_idx = idx
        store.selected_widget_idx = 0
        store.ide_tab = "view"
        navigate("ide")

    def quick_build(idx: int):
        store.current_idx = idx
        store.selected_widget_idx = 0
        navigate("ide")
        trigger_quick_build()

    def delete_project(idx: int):
        if len(store.projects) <= 1:
            page.show_dialog(ft.SnackBar(ft.Text("Kam se kam 1 project zaroori hai!")))
            return
        store.projects.pop(idx)
        store.save()
        render_cards()

    def open_settings_modal():
        project_dd = ft.Dropdown(
            label="Android project",
            value=str(store.current_idx),
            options=[ft.dropdown.Option(key=str(i), text=p.get("name", f"Project {i + 1}")) for i, p in enumerate(store.projects)],
            dense=True,
        )
        database_url_tf = ft.TextField(label="Realtime Database URL", dense=True)
        status_txt = ft.Text(size=10.5, color="#94A3B8")
        enable_switch = ft.Switch(label="Enable Firebase Realtime Database", value=False)

        def selected_project():
            try:
                idx = int(project_dd.value or store.current_idx)
            except (TypeError, ValueError):
                idx = store.current_idx
            return store.projects[max(0, min(idx, len(store.projects) - 1))]

        def refresh_settings(e=None):
            project = selected_project()
            config = project.get("firebase", {})
            database_url_tf.value = config.get("database_url", "")
            enable_switch.value = bool(config.get("enabled", False))
            if config.get("google_app_id"):
                status_txt.value = f"Imported project: {config.get('project_id', 'unknown')} • {config.get('package_name', '')}"
                status_txt.color = "#34D399"
            else:
                status_txt.value = "Import google-services.json for this project's exact Android package name."
                status_txt.color = "#94A3B8"
            page.update()

        project_dd.on_change = refresh_settings

        async def import_google_services(e):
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
                project = selected_project()
                parsed = parse_google_services_json(files[0].bytes or b"", project.get("pkg", ""))
                old = project.get("firebase", {})
                project["firebase"] = {**old, **parsed, "enabled": False}
                database_url_tf.value = parsed.get("database_url", "")
                enable_switch.value = False
                status_txt.value = f"Imported {parsed['project_id']}. Review the Database URL, then enable and save."
                status_txt.color = "#34D399"
                store.save()
                page.update()
            except Exception as ex:
                status_txt.value = f"Import failed: {ex}"
                status_txt.color = "#F87171"
                page.update()

        def save_settings(e):
            project = selected_project()
            config = project.get("firebase", {})
            database_url = (database_url_tf.value or "").strip()
            if enable_switch.value:
                if not config.get("google_app_id") or not config.get("api_key"):
                    status_txt.value = "Import a matching google-services.json before enabling Firebase."
                    status_txt.color = "#F87171"
                    page.update()
                    return
                if not is_firebase_database_url(database_url):
                    status_txt.value = "Enter an HTTPS Firebase Realtime Database URL ending in firebaseio.com or firebasedatabase.app."
                    status_txt.color = "#F87171"
                    page.update()
                    return
                config["enabled"] = True
                config["database_url"] = database_url
                config["package_name"] = project.get("pkg", "")
                components = project.setdefault("components", [])
                if not any(c.get("type") == "FirebaseDB" for c in components):
                    components.append({"name": "fb", "type": "FirebaseDB", "icon": "🔥", "color": "#EA580C", "desc": "Firebase Realtime Database (REST)"})
            else:
                config["enabled"] = False
                if database_url:
                    config["database_url"] = database_url
                project["firebase"] = config
            store.save()
            render_cards()
            status_txt.value = "Settings saved. Firebase Realtime Database is " + ("enabled." if config.get("enabled") else "disabled.")
            status_txt.color = "#34D399"
            page.update()

        refresh_settings()
        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor="#101727",
                title=ft.Text("Project Settings", size=16, weight=ft.FontWeight.W_800),
                content=ft.Container(
                    width=350,
                    content=ft.Column(
                        tight=True,
                        spacing=10,
                        controls=[
                            project_dd,
                            ft.Text("Firebase", size=12, weight=ft.FontWeight.W_800, color="#06B6D4"),
                            enable_switch,
                            database_url_tf,
                            ft.Button(content=ft.Text("Import google-services.json"), on_click=import_google_services),
                            status_txt,
                            ft.Text("This adds Firebase Realtime Database REST support to generated APKs. Protect your database with Firebase rules; client app config is public.", size=10, color="#94A3B8"),
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton("Close", on_click=lambda e: page.pop_dialog()),
                    ft.Button(content=ft.Text("Save Settings", color="#FFFFFF"), bgcolor="#2563EB", on_click=save_settings),
                ],
            )
        )

    def tag_chip(label: str):
        return ft.Container(
            bgcolor="#162036",
            border=ft.Border.all(1, "#22304D"),
            border_radius=6,
            padding=ft.Padding.symmetric(horizontal=7, vertical=2),
            content=ft.Text(label, size=10, color="#CBD5E1"),
        )

    def render_cards():
        list_col.controls.clear()
        count_txt.value = f"MY PROJECTS ({len(store.projects)})"
        for idx, p in enumerate(store.projects):
            theme = p.get("theme", "#2563EB")
            card = ft.Container(
                bgcolor="#101727",
                border=ft.Border.all(1, "#22304D"),
                border_radius=16,
                padding=13,
                on_click=lambda e, i=idx: open_project(i),
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row(
                            spacing=12,
                            controls=[
                                ft.Container(
                                    width=48,
                                    height=48,
                                    border_radius=14,
                                    bgcolor="#162036",
                                    border=ft.Border.all(1, theme),
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.Text(p.get("icon", "🚀"), size=22),
                                ),
                                ft.Column(
                                    expand=True,
                                    spacing=3,
                                    controls=[
                                        ft.Text(p.get("name", "App"), size=15, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                                        ft.Text(p.get("pkg", "com.app"), size=11, color="#94A3B8", font_family="monospace"),
                                        ft.Row(
                                            wrap=True,
                                            spacing=6,
                                            controls=[
                                                tag_chip(f"ID: {p.get('id', 601)}"),
                                                tag_chip(f"v{p.get('ver', '1.0')}"),
                                                tag_chip(f"SDK {p.get('sdk', '24 / 35')}"),
                                                tag_chip(f"{len(p.get('widgets', []))} Widgets"),
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        ft.Divider(height=1, color="#1E293B"),
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Container(
                                    expand=True,
                                    bgcolor="#172554",
                                    border=ft.Border.all(1, "#3B82F6"),
                                    border_radius=9,
                                    padding=ft.Padding.symmetric(vertical=7),
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.Text("Open Canvas", size=11, weight=ft.FontWeight.W_700, color="#93C5FD"),
                                    on_click=lambda e, i=idx: open_project(i),
                                ),
                                ft.Container(
                                    expand=True,
                                    bgcolor="#162036",
                                    border=ft.Border.all(1, "#22304D"),
                                    border_radius=9,
                                    padding=ft.Padding.symmetric(vertical=7),
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.Text("⚡ Quick APK", size=11, weight=ft.FontWeight.W_700, color="#F8FAFC"),
                                    on_click=lambda e, i=idx: quick_build(i),
                                ),
                                ft.Container(
                                    bgcolor="#162036",
                                    border=ft.Border.all(1, "#4C1D24"),
                                    border_radius=9,
                                    padding=ft.Padding.symmetric(horizontal=12, vertical=7),
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.Text("Delete", size=11, weight=ft.FontWeight.W_700, color="#FDA4AF"),
                                    on_click=lambda e, i=idx: delete_project(i),
                                ),
                            ],
                        ),
                    ],
                ),
            )
            list_col.controls.append(card)
        page.update()

    def open_create_modal(e):
        picked = {"icon": "🚀", "theme": "#2563EB", "icon_file": None}
        name_tf = ft.TextField(label="Application Name", value="Smart Tools Pro", dense=True)
        pkg_tf = ft.TextField(label="Package Name", value="com.sketchpy.smarttools", dense=True)
        ver_tf = ft.TextField(label="Version Name", value="1.0", dense=True, expand=True)
        sdk_dd = ft.Dropdown(
            label="Min / Target SDK",
            value="24 / 35",
            dense=True,
            expand=True,
            options=[
                ft.dropdown.Option("24 / 35"),
                ft.dropdown.Option("26 / 35"),
                ft.dropdown.Option("21 / 34"),
            ],
        )

        icon_row = ft.Row(spacing=6, wrap=True)
        color_row = ft.Row(spacing=8)
        icon_status = ft.Text("Emoji icon selected. Pick a PNG/JPG/WebP from Gallery if needed.", size=10, color="#94A3B8")

        async def pick_gallery_icon(ev):
            if asset_picker is None:
                icon_status.value = "Gallery picker is unavailable on this platform."
                page.update()
                return
            try:
                files = await asset_picker.pick_files(
                    dialog_title="Choose launcher icon from Gallery",
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["png", "jpg", "jpeg", "webp"],
                    allow_multiple=False,
                    with_data=True,
                )
                if files:
                    picked["icon_file"] = files[0]
                    icon_status.value = f"Gallery icon ready: {files[0].name}"
                    icon_status.color = "#34D399"
                    page.update()
            except Exception as ex:
                icon_status.value = f"Icon pick failed: {ex}"
                icon_status.color = "#F87171"
                page.update()

        def refresh_pickers():
            icon_row.controls = [
                ft.Container(
                    width=36,
                    height=36,
                    border_radius=10,
                    bgcolor="#162036",
                    border=ft.Border.all(2, "#06B6D4" if ic == picked["icon"] else "#22304D"),
                    alignment=ft.Alignment(0, 0),
                    content=ft.Text(ic, size=17),
                    on_click=lambda ev, x=ic: (picked.update({"icon": x}), refresh_pickers()),
                )
                for ic in ["🚀", "⚡", "🛡️", "🎮", "📱", "🔥"]
            ]
            color_row.controls = [
                ft.Container(
                    width=28,
                    height=28,
                    border_radius=14,
                    bgcolor=col,
                    border=ft.Border.all(3 if col == picked["theme"] else 1, "#FFFFFF"),
                    on_click=lambda ev, c=col: (picked.update({"theme": c}), refresh_pickers()),
                )
                for col in ["#2563EB", "#7C3AED", "#059669", "#D97706", "#E11D48"]
            ]
            page.update()

        def create_and_open(ev):
            app_name = (name_tf.value or "").strip() or "NewApp"
            pkg = (pkg_tf.value or "").strip() or "com.sketchpy.newapp"
            ver = (ver_tf.value or "").strip() or "1.0"
            sdk = sdk_dd.value or "24 / 35"
            new_proj = {
                "id": 601 + len(store.projects) + 1,
                "name": app_name,
                "pkg": pkg,
                "ver": ver,
                "sdk": sdk,
                "icon": picked["icon"],
                "theme": picked["theme"],
                "widgets": [
                    {"id": "textview1", "type": "TextView", "text": f"Hello {app_name}", "textColor": "#F8FAFC", "bg": "transparent", "size": "18sp"},
                    {"id": "button1", "type": "Button", "text": "Get Started", "textColor": "#FFFFFF", "bg": picked["theme"], "size": "14sp"},
                ],
                "components": [
                    {"name": "i", "type": "Intent", "icon": "🧭", "color": "#0284C7", "desc": "Open Activity, Browser URL, Share"},
                ],
                "events": {
                    "onCreate": [
                        {
                            "cat": "View",
                            "color": "#2563EB",
                            "label": "Toast",
                            "arg": f"{app_name} Launched!",
                            "code": f'Toast.makeText(getApplicationContext(), "{app_name} Launched!", Toast.LENGTH_SHORT).show();',
                        }
                    ],
                    "button1:onClick": [],
                },
            }
            store.projects.insert(0, new_proj)
            if picked.get("icon_file"):
                try:
                    new_proj["icon_asset"] = store.add_asset(picked["icon_file"].name, picked["icon_file"].bytes or b"")
                except Exception as ex:
                    icon_status.value = f"Project created, but icon import failed: {ex}"
                    icon_status.color = "#FBBF24"
            store.save()
            page.pop_dialog()
            open_project(0)

        refresh_pickers()
        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#101727",
            title=ft.Text("Create New Android Project", size=16, weight=ft.FontWeight.W_800),
            content=ft.Container(
                width=340,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        ft.Text("App Icon", size=11, color="#94A3B8"),
                        icon_row,
                        ft.Row(spacing=8, controls=[ft.OutlinedButton("Pick icon from Gallery", icon=ft.Icons.IMAGE_OUTLINED, on_click=pick_gallery_icon), icon_status]),
                        name_tf,
                        pkg_tf,
                        ft.Row([ver_tf, sdk_dd], spacing=8),
                        ft.Text("Primary Theme Color", size=11, color="#94A3B8"),
                        color_row,
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda ev: page.pop_dialog()),
                ft.Button(
                    content=ft.Text("Create & Open Canvas →", color="#FFFFFF", weight=ft.FontWeight.W_700),
                    bgcolor="#2563EB",
                    on_click=create_and_open,
                ),
            ],
        )
        page.show_dialog(dlg)

    topbar = ft.Container(
        height=56,
        padding=ft.Padding.symmetric(horizontal=12),
        bgcolor="#101727",
        border=ft.Border.only(bottom=ft.BorderSide(1, "#22304D")),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.Container(
                            width=34,
                            height=34,
                            border_radius=10,
                            gradient=ft.LinearGradient(colors=["#2563EB", "#06B6D4"]),
                            alignment=ft.Alignment(0, 0),
                            content=ft.Text("SP", size=12, weight=ft.FontWeight.W_900, color="#FFFFFF"),
                        ),
                        ft.Column(
                            spacing=1,
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[
                                ft.Text("SketchPy Studio Pro", size=15, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                                ft.Text("Offline Compiler • ARM64 Ready", size=10, color="#06B6D4", font_family="monospace"),
                            ],
                        ),
                    ],
                ),
                ft.IconButton(icon=ft.Icons.SETTINGS, icon_color="#CBD5E1", tooltip="Configuration", on_click=lambda e: navigate("config")),
            ],
        ),
    )

    engine_banner = ft.Container(
        bgcolor="#0D2626",
        border=ft.Border.all(1, "#10B981"),
        border_radius=14,
        padding=12,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text("Native Toolchain Active", size=13, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                        ft.Text("libaapt2.so • ECJ 3.32 • D8 • ApkSig v3", size=10, color="#94A3B8"),
                    ],
                ),
                ft.Container(
                    bgcolor="#064E3B",
                    border_radius=6,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                    content=ft.Text("READY", size=10, weight=ft.FontWeight.W_800, color="#34D399"),
                ),
            ],
        ),
    )

    fab = ft.Container(
        right=16,
        bottom=16,
        width=56,
        height=56,
        border_radius=18,
        gradient=ft.LinearGradient(colors=["#2563EB", "#06B6D4"]),
        alignment=ft.Alignment(0, 0),
        content=ft.Icon(ft.Icons.ADD, color="#FFFFFF", size=28),
        on_click=open_create_modal,
    )

    render_cards()
    return ft.Stack(
        expand=True,
        controls=[
            ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    topbar,
                    ft.Container(
                        expand=True,
                        padding=14,
                        content=ft.Column(
                            expand=True,
                            spacing=12,
                            controls=[
                                engine_banner,
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        count_txt,
                                        ft.Text("Tap card to open IDE", size=10, color="#06B6D4"),
                                    ],
                                ),
                                list_col,
                            ],
                        ),
                    ),
                ],
            ),
            fab,
        ],
    )
