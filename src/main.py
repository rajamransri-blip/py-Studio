import flet as ft
from flet_apk_compiler import ApkCompiler
from state import AppStore
from screens_setup import build_splash_screen, build_permissions_screen
from screens_home import build_home_screen
from screens_ide import build_ide_screen
from screens_logic import build_logic_screen
from screens_config import build_configuration_screen


def main(page: ft.Page):
    page.title = "SketchPy Studio Pro"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#080C16"
    page.padding = 0

    store = AppStore()
    firebase_picker = ft.FilePicker()
    asset_picker = ft.FilePicker()
    page.services.append(firebase_picker)
    page.services.append(asset_picker)
    navigation_stack = []

    # Live Build Modal State Refs
    build_ui = {
        "logs": None,
        "bar": None,
        "stages": {},
        "install_btn": None,
        "running": False,
    }

    def _set_stage(stage_num: int):
        bar = build_ui["bar"]
        stages = build_ui["stages"]
        if not bar or not stages:
            return
        pct_map = {1: 0.18, 2: 0.36, 3: 0.56, 4: 0.76, 5: 0.90, 6: 1.0}
        bar.value = pct_map.get(stage_num, 0.1)
        for idx, pill in stages.items():
            if idx < stage_num:
                pill.border = ft.Border.all(1, "#10B981")
                pill.bgcolor = "#0A2B24"
                pill.content.color = "#34D399"
            elif idx == stage_num:
                pill.border = ft.Border.all(1, "#F59E0B")
                pill.bgcolor = "#2B2008"
                pill.content.color = "#FBBF24"

    def append_build_log(msg: str, color: str = "#38BDF8"):
        store.record_build_log(msg, color)
        logs = build_ui["logs"]
        if logs is None:
            return
        for n in range(1, 7):
            if f"[{n}/6]" in msg:
                _set_stage(n)
        logs.controls.append(ft.Text(msg, size=10.5, font_family="monospace", color=color))
        if len(logs.controls) > 300:
            del logs.controls[: len(logs.controls) - 300]
        try:
            page.update()
        except Exception:
            pass

    def on_build_complete(e):
        build_ui["running"] = False
        apk_path = str(e.data)
        store.last_apk_path = apk_path
        for pill in build_ui["stages"].values():
            pill.border = ft.Border.all(1, "#10B981")
            pill.bgcolor = "#0A2B24"
            pill.content.color = "#34D399"
        if build_ui["bar"]:
            build_ui["bar"].value = 1.0
        append_build_log(f"✔ BUILD SUCCESSFUL: {apk_path}", "#10B981")
        if build_ui["install_btn"]:
            build_ui["install_btn"].visible = True
        page.update()

    def on_build_error(e):
        build_ui["running"] = False
        append_build_log(f"✖ ERROR: {e.data}", "#F87171")

    compiler = ApkCompiler(
        on_log=lambda e: append_build_log(str(e.data)),
        on_complete=on_build_complete,
        on_error=on_build_error,
    )
    page.services.append(compiler)

    def open_build_modal():
        if build_ui["running"]:
            append_build_log("A build is already running; wait for it to finish.", "#FBBF24")
            return
        build_ui["running"] = True
        logs_lv = ft.ListView(expand=True, spacing=3, auto_scroll=True)
        prog_bar = ft.ProgressBar(value=0.05, color="#10B981", bgcolor="#162036")
        stage_names = [
            (1, "1. AAPT2 Comp"),
            (2, "2. AAPT2 Link"),
            (3, "3. ECJ Java"),
            (4, "4. D8 Dex"),
            (5, "5. ZipAlign"),
            (6, "6. ApkSig v3"),
        ]
        stage_pills = {
            idx: ft.Container(
                expand=True,
                bgcolor="#0A101E",
                border=ft.Border.all(1, "#22304D"),
                border_radius=8,
                padding=6,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(lbl, size=9.5, weight=ft.FontWeight.W_800, color="#94A3B8"),
            )
            for idx, lbl in stage_names
        }

        async def on_install_tap(e):
            if not store.last_apk_path:
                append_build_log("No signed APK is available to install yet.", "#F87171")
                return
            try:
                await compiler.install_apk(store.last_apk_path)
            except Exception as ex:
                append_build_log(f"Install failed: {ex}", "#F87171")

        install_btn = ft.Container(
            visible=False,
            gradient=ft.LinearGradient(colors=["#059669", "#10B981"]),
            border_radius=12,
            padding=ft.Padding.symmetric(vertical=12),
            alignment=ft.Alignment(0, 0),
            content=ft.Text("📦 INSTALL SIGNED APK", size=13, weight=ft.FontWeight.W_800, color="#FFFFFF"),
            on_click=on_install_tap,
        )

        build_ui["logs"] = logs_lv
        build_ui["bar"] = prog_bar
        build_ui["stages"] = stage_pills
        build_ui["install_btn"] = install_btn

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#101727",
            title=ft.Text("⚡ Offline APK Compiler", size=15, weight=ft.FontWeight.W_800),
            content=ft.Container(
                width=350,
                height=330,
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Row(spacing=6, controls=[stage_pills[1], stage_pills[2], stage_pills[3]]),
                        ft.Row(spacing=6, controls=[stage_pills[4], stage_pills[5], stage_pills[6]]),
                        prog_bar,
                        ft.Container(
                            expand=True,
                            bgcolor="#04070E",
                            border=ft.Border.all(1, "#1E293B"),
                            border_radius=10,
                            padding=10,
                            content=logs_lv,
                        ),
                        install_btn,
                    ],
                ),
            ),
            actions=[ft.TextButton("Close", on_click=lambda e: page.pop_dialog())],
        )
        page.show_dialog(dlg)

        async def kick_off_build():
            append_build_log("Generating Android project files...", "#FBBF24")
            try:
                proj_dir, min_sdk, target_sdk = store.export_android_workspace()
                append_build_log(f"Workspace: {proj_dir} (min={min_sdk}, target={target_sdk})", "#94A3B8")
                await compiler.build_apk(project_dir=proj_dir, min_sdk=min_sdk, target_sdk=target_sdk)
            except Exception as ex:
                build_ui["running"] = False
                append_build_log(f"Build trigger failed: {ex}", "#F87171")

        page.run_task(kick_off_build)

    def open_build_logs():
        navigate("buildlog")

    def build_log_screen():
        rows = ft.Column(expand=True, spacing=5, scroll=ft.ScrollMode.AUTO)

        def render_logs():
            rows.controls.clear()
            for entry in store.read_build_log():
                timestamp = entry.get("time", "")
                rows.controls.append(ft.Container(
                    bgcolor="#101727",
                    border=ft.Border.all(1, "#22304D"),
                    border_radius=8,
                    padding=8,
                    content=ft.Column(spacing=3, controls=[
                        ft.Text(timestamp, size=9, color="#64748B"),
                        ft.Text(entry.get("message", ""), size=10.5, font_family="monospace", color=entry.get("color", "#CBD5E1"), selectable=True),
                    ]),
                ))
            if not rows.controls:
                rows.controls.append(ft.Text("No build output yet. Build an APK to keep logs and compiler diagnostics here.", size=12, color="#94A3B8"))
            page.update()

        def clear_logs(e):
            store.clear_build_log()
            render_logs()

        render_logs()
        return ft.Column(expand=True, spacing=0, controls=[
            ft.Container(height=54, bgcolor="#101727", border=ft.Border.only(bottom=ft.BorderSide(1, "#22304D")), content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(controls=[ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color="#F8FAFC", on_click=lambda e: navigate("back")), ft.Text("Build log & problems", size=15, weight=ft.FontWeight.W_800, color="#F8FAFC")]),
                    ft.TextButton("Clear", on_click=clear_logs),
                ],
            )),
            ft.Container(expand=True, padding=10, content=rows),
        ])

    def open_logic(event_key: str, event_title: str):
        store.active_event_key = event_key
        store.active_event_title = event_title
        navigate("logic")

    def screen_content(screen: str):
        if screen == "splash":
            return build_splash_screen(page, store, navigate)
        elif screen == "perms":
            return build_permissions_screen(page, store, compiler, navigate)
        elif screen == "home":
            return build_home_screen(page, store, navigate, open_build_modal, firebase_picker, asset_picker)
        elif screen == "ide":
            return build_ide_screen(page, store, navigate, open_logic, open_build_modal, asset_picker, open_build_logs)
        elif screen == "logic":
            return build_logic_screen(page, store, navigate)
        elif screen == "buildlog":
            return build_log_screen()
        elif screen == "config":
            return build_configuration_screen(
                page,
                store,
                lambda: navigate("back"),
                firebase_picker,
                asset_picker,
            )
        return ft.Container(expand=True, alignment=ft.Alignment(0, 0), content=ft.Text("Unknown screen"))

    def navigate(screen: str):
        if screen == "back":
            if len(navigation_stack) > 1:
                navigation_stack.pop()
                page.views.pop()
                page.update()
            return

        if screen in ("perms", "home"):
            # Setup flow should not remain behind Home in the phone-back stack.
            navigation_stack[:] = [screen]
            page.views.clear()
        elif navigation_stack and screen == navigation_stack[-1]:
            return
        elif len(navigation_stack) > 1 and screen == navigation_stack[-2]:
            navigation_stack.pop()
            page.views.pop()
            page.update()
            return
        else:
            navigation_stack.append(screen)

        view = ft.View(
            route=f"/{screen}",
            bgcolor="#080C16",
            padding=0,
            controls=[ft.SafeArea(content=screen_content(screen), expand=True)],
        )
        page.views.append(view)
        page.update()

    def on_view_pop(e):
        if len(page.views) > 1:
            page.views.pop()
            if navigation_stack:
                navigation_stack.pop()
            page.update()

    page.on_view_pop = on_view_pop

    navigate("home" if store.setup_complete else "splash")


ft.run(main)
