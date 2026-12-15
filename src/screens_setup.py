import asyncio
import flet as ft


def build_splash_screen(page: ft.Page, store, navigate):
    progress = ft.ProgressBar(width=220, value=0.05, color="#06B6D4", bgcolor="#162036")
    status_txt = ft.Text("Booting Python Runtime...", size=11, color="#94A3B8", font_family="monospace")

    logo = ft.Stack(
        width=94,
        height=94,
        controls=[
            ft.Container(
                width=86,
                height=86,
                border_radius=24,
                gradient=ft.LinearGradient(colors=["#2563EB", "#06B6D4"]),
                alignment=ft.Alignment(0, 0),
                content=ft.Text("SP", size=34, weight=ft.FontWeight.W_900, color="#FFFFFF"),
            ),
            ft.Container(
                right=0,
                bottom=0,
                bgcolor="#10B981",
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=7, vertical=2),
                border=ft.Border.all(2, "#080C16"),
                content=ft.Text("PRO", size=10, weight=ft.FontWeight.W_900, color="#041A12"),
            ),
        ],
    )

    async def run_boot_sequence():
        steps = [
            (0.25, "Initializing Flet 1.x UI Engine..."),
            (0.55, "Checking libaapt2.so & libzipalign.so..."),
            (0.85, "Mounting ECJ + D8 + ApkSig Runtime..."),
            (1.00, "Toolchain Ready!"),
        ]
        for val, msg in steps:
            await asyncio.sleep(0.4)
            progress.value = val
            status_txt.value = msg
            page.update()
        await asyncio.sleep(0.3)
        navigate("perms")

    view = ft.Container(
        expand=True,
        bgcolor="#080C16",
        alignment=ft.Alignment(0, 0),
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=10,
            controls=[
                logo,
                ft.Text("SketchPy Studio", size=24, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                ft.Text("Offline Android IDE • Powered by Flet & ART", size=12, color="#06B6D4"),
                ft.Container(height=16),
                progress,
                status_txt,
            ],
        ),
    )
    page.run_task(run_boot_sequence)
    return view


def build_permissions_screen(page: ft.Page, store, compiler, navigate):
    perm_buttons = {}
    perm_states = {}
    status_txt = ft.Text("Checking optional Android access…", size=10, color="#94A3B8")

    def refresh_card(key):
        granted = bool(store.perms.get(key, False))
        button = perm_buttons.get(key)
        state = perm_states.get(key)
        if button:
            button.bgcolor = "#0D332B" if granted else "#3B82F6"
            button.border = ft.Border.all(1, "#10B981") if granted else None
            button.content = ft.Text("✓ Granted" if granted else "Allow / Verify", size=11, weight=ft.FontWeight.W_700, color="#34D399" if granted else "#FFFFFF")
        if state:
            state.value = "Granted" if granted else "Not granted (optional)"
            state.color = "#34D399" if granted else "#94A3B8"

    async def verify_permissions(e=None):
        results = {}
        for key in ("storage", "install", "notif"):
            try:
                results[key] = bool(await compiler.check_permission(key))
            except Exception:
                results[key] = False
            store.perms[key] = results[key]
            refresh_card(key)
        if results.get("storage"):
            moved = store.use_pys_folder()
            status_txt.value = "All Files Access verified; projects and shared assets use /storage/emulated/0/All-Tool/assets." if moved else "All Files Access is granted, but the shared All-Tool folder could not be written; private app storage remains active."
            status_txt.color = "#34D399" if moved else "#FBBF24"
        else:
            status_txt.value = "APK building and SharedPreferences work without these optional permissions."
            status_txt.color = "#94A3B8"
        page.update()

    def make_request_handler(key):
        async def request_access(e):
            try:
                await compiler.request_permission(key)
                granted = bool(await compiler.check_permission(key))
            except Exception as ex:
                granted = False
                status_txt.value = f"Permission check failed: {ex}"
                status_txt.color = "#F87171"
            store.perms[key] = granted
            refresh_card(key)
            if key == "storage" and granted:
                moved = store.use_pys_folder()
                status_txt.value = "Access verified; All-Tool/assets is ready." if moved else "Access granted, but All-Tool could not be written; app-private storage remains active."
                status_txt.color = "#34D399" if moved else "#FBBF24"
            elif not granted:
                status_txt.value = "Android may have opened Settings or a consent dialog. Grant access there, return, then tap Allow / Verify again."
                status_txt.color = "#FBBF24"
            else:
                status_txt.value = "Permission grant verified."
                status_txt.color = "#34D399"
            page.update()
        return request_access

    def perm_card(key, icon, title, subtitle):
        state = ft.Text("Checking…", size=9, color="#94A3B8")
        button = ft.Container(
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            bgcolor="#3B82F6",
            content=ft.Text("Allow / Verify", size=11, weight=ft.FontWeight.W_700, color="#FFFFFF"),
            on_click=make_request_handler(key),
        )
        perm_buttons[key] = button
        perm_states[key] = state
        return ft.Container(
            bgcolor="#101727",
            border=ft.Border.all(1, "#22304D"),
            border_radius=16,
            padding=14,
            content=ft.Row(
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(width=44, height=44, border_radius=13, bgcolor="#162036", alignment=ft.Alignment(0, 0), content=ft.Text(icon, size=20)),
                    ft.Column(
                        expand=True,
                        spacing=3,
                        controls=[
                            ft.Text(title, size=13, weight=ft.FontWeight.W_700, color="#F8FAFC"),
                            ft.Text(subtitle, size=10, color="#94A3B8"),
                            state,
                        ],
                    ),
                    button,
                ],
            ),
        )

    continue_btn = ft.Container(
        border_radius=14,
        padding=ft.Padding.symmetric(vertical=14),
        alignment=ft.Alignment(0, 0),
        gradient=ft.LinearGradient(colors=["#2563EB", "#06B6D4"]),
        content=ft.Text("Continue to SketchPy Studio →", size=14, weight=ft.FontWeight.W_800, color="#FFFFFF"),
        on_click=lambda e: (store.complete_setup(), navigate("home")),
    )

    page.run_task(verify_permissions)
    return ft.Container(
        expand=True,
        bgcolor="#080C16",
        padding=18,
        content=ft.Column(
            expand=True,
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                    border_radius=6,
                    bgcolor="#162036",
                    border=ft.Border.all(1, "#06B6D4"),
                    content=ft.Text("FIRST-TIME SETUP • OPTIONAL ACCESS", size=10, weight=ft.FontWeight.W_800, color="#06B6D4"),
                ),
                ft.Text("Permissions & Storage", size=22, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                ft.Text(
                    "This setup screen appears only once. APK building and SharedPreferences use app-private storage and need no storage permission. Grant All Files Access only if you want projects, downloaded JAR libraries and shared assets in /storage/emulated/0/All-Tool/assets. Install and notification access are optional too.",
                    size=11,
                    color="#94A3B8",
                ),
                perm_card("storage", "📂", "All Files Access → shared All-Tool/assets", "Optional. On Android 11+, Android Settings opens; verify again after returning."),
                perm_card("install", "📦", "Install unknown apps", "Optional. Needed only for direct APK installation from this app."),
                perm_card("notif", "🔔", "Build notifications", "Optional. Used for build notifications on Android 13+."),
                status_txt,
                ft.Container(expand=True),
                continue_btn,
            ],
        ),
    )
