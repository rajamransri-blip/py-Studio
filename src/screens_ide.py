import flet as ft
from state import COMPONENT_CATALOG


WIDGET_PALETTE = [
    ("LAYOUTS", None, None),
    ("LinearH", "H", "#1D4ED8"),
    ("LinearV", "V", "#1D4ED8"),
    ("CardView", "C", "#0284C7"),
    ("WIDGETS", None, None),
    ("TextView", "T", "#7C3AED"),
    ("Button", "B", "#2563EB"),
    ("EditText", "E", "#059669"),
    ("CheckBox", "✓", "#D97706"),
    ("RadioButton", "R", "#D97706"),
    ("Switch", "S", "#0891B2"),
    ("SeekBar", "↔", "#DB2777"),
    ("RatingBar", "★", "#D97706"),
    ("Spinner", "▾", "#0284C7"),
    ("ProgressBar", "P", "#DB2777"),
    ("MEDIA", None, None),
    ("ImageView", "I", "#D97706"),
    ("VideoView", "▶", "#DC2626"),
    ("WebView", "W", "#4F46E5"),
]


def build_ide_screen(page: ft.Page, store, navigate, open_logic, open_build_modal, asset_picker=None, open_build_logs=None):
    p = store.project
    body_host = ft.Container(expand=True)
    tab_buttons = {}
    active_screen_label = ft.Text(store.active_activity_name, size=10, color="#06B6D4", font_family="monospace")
    active_layout_label = ft.Text(f"{store.active_activity_name}.xml ▾", size=11, weight=ft.FontWeight.W_700, color="#CBD5E1", font_family="monospace")

    # ---------- LIVE SOURCE CODE MODAL ----------
    def open_code_modal(initial_tab: str = "xml"):
        code_txt = ft.TextField(value="", multiline=True, min_lines=18, max_lines=28, text_size=10.5, font_family="monospace", color="#93C5FD", border_color="#22304D")
        tab_state = {"tab": initial_tab}
        tab_row = ft.Row(spacing=6)
        status = ft.Text("XML changes are validated before saving.", size=10, color="#94A3B8")

        def render_src(tab: str):
            tab_state["tab"] = tab
            if tab == "xml":
                code_txt.value = store.generate_xml()
            elif tab == "java":
                code_txt.value = store.generate_java()
            else:
                code_txt.value = store.generate_manifest()
            code_txt.read_only = tab != "xml"

            tab_row.controls = [
                ft.Container(
                    expand=True,
                    padding=ft.Padding.symmetric(vertical=7),
                    border_radius=8,
                    bgcolor="#1D4ED8" if t == tab else "#162036",
                    alignment=ft.Alignment(0, 0),
                    content=ft.Text(lbl, size=11, weight=ft.FontWeight.W_700, color="#FFFFFF" if t == tab else "#94A3B8"),
                    on_click=lambda e, x=t: render_src(x),
                )
                for t, lbl in [("xml", f"{store.active_activity_name}.xml"), ("java", f"{store.active_activity_name}.java"), ("manifest", "Manifest")]
            ]
            page.update()

        def save_source(e):
            if tab_state["tab"] != "xml":
                status.value = "Only XML source is editable; Java and Manifest remain generated views."
                status.color = "#FBBF24"
            else:
                try:
                    store.save_xml_override(store.active_activity_name, code_txt.value or "")
                    status.value = "XML saved and will be used by the next APK build."
                    status.color = "#34D399"
                except Exception as ex:
                    status.value = str(ex)
                    status.color = "#F87171"
            page.update()

        def reset_source(e):
            if tab_state["tab"] == "xml":
                store.clear_xml_override(store.active_activity_name)
                render_src("xml")
                status.value = "XML reset to the visual canvas generator."
                status.color = "#34D399"

        render_src(initial_tab)
        dlg = ft.AlertDialog(
            bgcolor="#101727",
            title=ft.Text("Generated Source Code", size=15, weight=ft.FontWeight.W_800),
            content=ft.Container(
                width=350,
                height=380,
                content=ft.Column(
                    spacing=8,
                    controls=[
                        tab_row,
                        ft.Container(
                            expand=True,
                            bgcolor="#04070E",
                            border=ft.Border.all(1, "#22304D"),
                            border_radius=10,
                            padding=10,
                            content=ft.Column([code_txt], scroll=ft.ScrollMode.AUTO),
                        ),
                        status,
                    ],
                ),
            ),
            actions=[ft.TextButton("Reset XML", on_click=reset_source), ft.TextButton("Save", on_click=save_source), ft.TextButton("Close", on_click=lambda e: page.pop_dialog())],
        )
        page.show_dialog(dlg)

    # ---------- TAB 1: VIEW (Left Drawer + Center Canvas + Bottom Property Dock) ----------
    def build_view_tab():
        canvas_col = ft.ReorderableListView(
            controls=[],
            spacing=8,
            expand=True,
            show_default_drag_handles=True,
            on_reorder=lambda e: reorder_widgets(e),
        )
        prop_head = ft.Text("", size=11, weight=ft.FontWeight.W_800, color="#06B6D4")
        prop_strip = ft.Row(spacing=6, scroll=ft.ScrollMode.AUTO)

        def ensure_video_logic(widget_id: str):
            blocks = store.active_events.setdefault("onCreate", [])
            code = f"if ({widget_id} != null) {widget_id}.start();"
            if not any(block.get("code") == code for block in blocks):
                blocks.append({"cat": "Component", "color": "#DC2626", "label": f"{widget_id} auto play", "arg": widget_id, "code": code})

        def reorder_widgets(e):
            old, new = e.old_index, e.new_index
            ws = store.active_widgets
            if old is None or new is None or old < 0 or old >= len(ws):
                return
            if old < new:
                new -= 1
            if new < 0 or new >= len(ws):
                return
            ws.insert(new, ws.pop(old))
            store.selected_widget_idx = new
            store.save()
            refresh_canvas()

        def add_widget(w_type: str):
            ws = store.active_widgets
            used_ids = {str(item.get("id", "")) for item in ws}
            cnt = 1
            while f"{w_type.lower()}{cnt}" in used_ids:
                cnt += 1
            wid = f"{w_type.lower()}{cnt}"
            widget = {
                    "id": wid,
                    "type": w_type,
                    "text": "https://google.com" if w_type == "WebView" else "Dark Mode" if w_type == "Switch" else f"New {w_type}",
                    "textColor": "#F8FAFC",
                    "bg": store.project.get("theme", "#2563EB") if w_type == "Button" else "#1E293B" if w_type == "EditText" else "#06B6D4",
                    "size": "14sp",
                    "autoResponsive": True,
                    "width": "match_parent",
                    "height": "220dp" if w_type == "VideoView" else "120dp" if w_type == "ImageView" else "wrap_content",
                    "margin": "0dp",
                    "padding": "0dp",
                    "scaleType": "CENTER_CROP",
                    "adjustViewBounds": True,
                    "looping": False,
                }
            asset_types = {"VideoView": (".mp4", ".m4v", ".3gp", ".webm", ".mkv"), "ImageView": (".png", ".jpg", ".jpeg", ".webp", ".gif")}
            if w_type in asset_types:
                candidate = next((f for f in store.project_assets() if f.lower().endswith(asset_types[w_type])), None)
                if candidate:
                    widget["asset"] = candidate
            ws.append(widget)
            store.selected_widget_idx = len(ws) - 1
            if w_type == "VideoView" and widget.get("asset"):
                ensure_video_logic(wid)
            store.save()
            refresh_canvas()

        def handle_palette_drop(e):
            source = getattr(e, "src", None)
            widget_type = getattr(source, "data", None)
            if widget_type in {name for name, letter, _ in WIDGET_PALETTE if letter is not None}:
                add_widget(widget_type)

        def select_activity(name: str):
            store.set_active_activity(name)
            active_screen_label.value = name
            active_layout_label.value = f"{name}.xml ▾"
            switch_tab("view")

        def open_add_activity(e):
            name_tf = ft.TextField(label="New screen / Activity", hint_text="Login or LoginActivity", dense=True)
            message = ft.Text("Creates a separate Android Activity, layout and event workspace.", size=10, color="#94A3B8")

            def create_activity(ev):
                try:
                    name = store.add_activity(name_tf.value or "")
                    page.pop_dialog()
                    select_activity(name)
                except Exception as ex:
                    message.value = str(ex)
                    message.color = "#F87171"
                    page.update()

            page.show_dialog(ft.AlertDialog(
                modal=True,
                bgcolor="#101727",
                title=ft.Text("Add Android screen", size=15, weight=ft.FontWeight.W_800),
                content=ft.Column(tight=True, spacing=8, controls=[name_tf, message]),
                actions=[ft.TextButton("Cancel", on_click=lambda ev: page.pop_dialog()), ft.Button("Create Activity", on_click=create_activity)],
            ))

        def choose_widget_asset(widget_idx: int, media_type: str):
            ws = store.active_widgets
            if not 0 <= widget_idx < len(ws):
                return
            extensions = (".mp4", ".m4v", ".3gp", ".webm", ".mkv") if media_type == "video" else (".png", ".jpg", ".jpeg", ".webp", ".gif")
            assets = [name for name in store.project_assets() if name.lower().endswith(extensions)]
            choices = [
                ft.Container(
                    padding=10,
                    bgcolor="#162036",
                    border_radius=8,
                    content=ft.Text(name, size=12, color="#E2E8F0"),
                    on_click=lambda e, asset=name: apply_widget_asset(widget_idx, asset),
                )
                for name in assets
            ]
            if not choices:
                choices = [ft.Text(f"No {media_type} assets found. Open ⋮ → Configuration → Assets and import one from your phone.", size=11, color="#94A3B8")]
            async def pick_from_phone(e):
                if asset_picker is None:
                    return
                try:
                    files = await asset_picker.pick_files(
                        dialog_title=f"Choose {media_type} from phone",
                        file_type=ft.FilePickerFileType.CUSTOM,
                        allowed_extensions=[ext.lstrip(".") for ext in extensions],
                        allow_multiple=False,
                        with_data=True,
                    )
                    if files:
                        filename = store.add_asset(files[0].name, files[0].bytes or b"")
                        apply_widget_asset(widget_idx, filename)
                except Exception as ex:
                    page.pop_dialog()
                    page.show_dialog(ft.AlertDialog(
                        title=ft.Text("Media import failed"),
                        content=ft.Text(str(ex), selectable=True),
                        actions=[ft.TextButton("Close", on_click=lambda _: page.pop_dialog())],
                    ))
            page.show_dialog(ft.AlertDialog(
                bgcolor="#101727",
                title=ft.Text(f"Choose {media_type} asset", size=15, weight=ft.FontWeight.W_800),
                content=ft.Container(width=330, height=300, content=ft.Column(scroll=ft.ScrollMode.AUTO, controls=[
                    ft.Button(f"Pick {media_type} from phone gallery", on_click=pick_from_phone),
                    ft.Text("Project Assets", size=11, weight=ft.FontWeight.W_700, color="#06B6D4"),
                    *choices,
                ])),
                actions=[ft.TextButton("Close", on_click=lambda e: page.pop_dialog())],
            ))

        def apply_widget_asset(widget_idx: int, asset: str):
            ws = store.active_widgets
            if not 0 <= widget_idx < len(ws):
                return
            ws[widget_idx]["asset"] = asset
            if ws[widget_idx].get("type") == "VideoView":
                ensure_video_logic(ws[widget_idx]["id"])
            store.save()
            page.pop_dialog()
            refresh_canvas()

        def move_selected(delta: int):
            ws = store.active_widgets
            i = store.selected_widget_idx
            j = i + delta
            if 0 <= j < len(ws):
                ws[i], ws[j] = ws[j], ws[i]
                store.selected_widget_idx = j
                store.save()
                refresh_canvas()

        def delete_selected():
            ws = store.active_widgets
            if not ws:
                return
            ws.pop(store.selected_widget_idx)
            store.selected_widget_idx = max(0, store.selected_widget_idx - 1)
            store.save()
            refresh_canvas()

        def open_prop_dialog(prop_key: str, label: str, is_color: bool = False):
            ws = store.active_widgets
            if not ws:
                return
            w = ws[store.selected_widget_idx]
            val_tf = ft.TextField(label=label, value=str(w.get(prop_key, "")), dense=True)

            swatches = []
            if is_color:
                swatches = [
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        controls=[
                            ft.Container(
                                width=26,
                                height=26,
                                border_radius=13,
                                bgcolor=col,
                                border=ft.Border.all(1, "#FFFFFF"),
                                on_click=lambda e, c=col: (setattr(val_tf, "value", c), page.update()),
                            )
                            for col in ["#2563EB", "#10B981", "#7C3AED", "#F59E0B", "#EF4444", "#06B6D4", "#1E293B", "#F8FAFC"]
                        ],
                    )
                ]

            def apply_val(e):
                w[prop_key] = (val_tf.value or "").strip()
                store.save()
                page.pop_dialog()
                refresh_canvas()

            page.show_dialog(
                ft.AlertDialog(
                    bgcolor="#101727",
                    title=ft.Text(f"Edit {w['id']} → {prop_key}", size=15, weight=ft.FontWeight.W_800),
                    content=ft.Column(tight=True, spacing=10, controls=[val_tf] + swatches),
                    actions=[
                        ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                        ft.Button(content=ft.Text("Apply", color="#FFFFFF"), bgcolor="#2563EB", on_click=apply_val),
                    ],
                )
            )

        def open_full_properties():
            widgets = store.active_widgets
            if not widgets:
                return
            idx = store.selected_widget_idx
            widget = widgets[idx]
            fields = {
                key: ft.TextField(label=label, value=str(value), dense=True)
                for key, label, value in (
                    ("id", "Widget ID", widget.get("id", "view1")),
                    ("text", "Text / Hint / URL", widget.get("text", "")),
                    ("size", "Text size (e.g. 16sp)", widget.get("size", "16sp")),
                    ("bg", "Background color", widget.get("bg", "transparent")),
                    ("textColor", "Text color", widget.get("textColor", "#F8FAFC")),
                    ("width", "Width (match_parent / wrap_content / dp)", widget.get("width", "match_parent")),
                    ("height", "Height (match_parent / wrap_content / dp)", widget.get("height", "220dp" if widget.get("type") == "VideoView" else "wrap_content")),
                    ("margin", "Outer margin (dp)", widget.get("margin", "0dp")),
                    ("padding", "Inner padding (dp)", widget.get("padding", "0dp")),
                )
            }
            responsive = ft.Switch(label="Auto responsive sizing", value=bool(widget.get("autoResponsive", True)))
            looping = ft.Switch(label="Loop video playback", value=bool(widget.get("looping", False)), visible=widget.get("type") == "VideoView")
            adjust_bounds = ft.Switch(label="Adjust image bounds", value=bool(widget.get("adjustViewBounds", True)), visible=widget.get("type") == "ImageView")
            scale_type = ft.Dropdown(
                label="Image scale type",
                value=widget.get("scaleType", "CENTER_CROP"),
                options=[ft.dropdown.Option(x) for x in ("CENTER_CROP", "CENTER_INSIDE", "FIT_CENTER", "FIT_XY", "FIT_START", "FIT_END", "CENTER")],
                visible=widget.get("type") == "ImageView",
                dense=True,
            )
            status = ft.Text("Auto responsive uses match-parent width and content/media height.", size=10, color="#94A3B8")

            def save_properties(e):
                changes = {key: field.value for key, field in fields.items()}
                changes.update({"autoResponsive": responsive.value, "looping": looping.value, "adjustViewBounds": adjust_bounds.value})
                if scale_type.value:
                    changes["scaleType"] = scale_type.value
                try:
                    store.update_widget_properties(idx, changes)
                    page.pop_dialog()
                    refresh_canvas()
                except Exception as ex:
                    status.value = str(ex)
                    status.color = "#F87171"
                    page.update()

            controls = [fields["id"], fields["text"], fields["size"], fields["bg"], fields["textColor"], responsive]
            controls.extend([fields["width"], fields["height"], fields["margin"], fields["padding"], scale_type, adjust_bounds, looping])
            if widget.get("type") in ("ImageView", "VideoView"):
                media_type = "video" if widget.get("type") == "VideoView" else "image"
                controls.extend([
                    ft.Text(f"Selected {media_type}: {widget.get('asset', 'none')}", size=10, color="#CBD5E1"),
                    ft.OutlinedButton(f"Choose {media_type} from phone or project Assets", on_click=lambda e, i=idx, m=media_type: choose_widget_asset(i, m)),
                ])
            controls.append(status)
            page.show_dialog(ft.AlertDialog(
                modal=True,
                bgcolor="#101727",
                title=ft.Text(f"Properties · {widget.get('id')} ({widget.get('type')})", size=15, weight=ft.FontWeight.W_800),
                content=ft.Container(width=320, height=480, content=ft.Column(scroll=ft.ScrollMode.AUTO, spacing=8, controls=controls)),
                actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()), ft.Button("Save properties", on_click=save_properties)],
            ))


        def prop_chip(label: str, val: str, on_tap, danger: bool = False):
            return ft.Container(
                bgcolor="#3B1219" if danger else "#162036",
                border=ft.Border.all(1, "#F43F5E" if danger else "#22304D"),
                border_radius=9,
                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                on_click=on_tap,
                content=ft.Column(
                    spacing=1,
                    controls=[
                        ft.Text(label.upper(), size=9, color="#94A3B8"),
                        ft.Text(val, size=11, weight=ft.FontWeight.W_700, color="#FDA4AF" if danger else "#F8FAFC"),
                    ],
                ),
            )

        def refresh_canvas():
            ws = store.active_widgets
            if store.selected_widget_idx >= len(ws):
                store.selected_widget_idx = max(0, len(ws) - 1)
            canvas_col.controls.clear()

            for idx, w in enumerate(ws):
                sel = idx == store.selected_widget_idx
                wt = w["type"]
                if wt == "TextView":
                    inner = ft.Text(w["text"], color=w["textColor"], size=15, weight=ft.FontWeight.W_700)
                elif wt == "Button":
                    inner = ft.Container(
                        bgcolor=w["bg"] if w["bg"].startswith("#") else "#2563EB",
                        border_radius=8,
                        padding=9,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(w["text"], color=w["textColor"], size=12, weight=ft.FontWeight.W_700),
                    )
                elif wt == "EditText":
                    inner = ft.Container(
                        bgcolor="#1E293B",
                        border=ft.Border.all(1, "#334155"),
                        border_radius=8,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                        content=ft.Text(w["text"], color="#94A3B8", size=12),
                    )
                elif wt == "CardView":
                    inner = ft.Container(
                        bgcolor="#162036",
                        border=ft.Border.only(left=ft.BorderSide(4, w["bg"] if w["bg"].startswith("#") else "#06B6D4")),
                        border_radius=9,
                        padding=10,
                        content=ft.Text(w["text"], color=w["textColor"], size=12),
                    )
                elif wt == "LinearH":
                    inner = ft.Container(
                        border=ft.Border.all(1, "#3B82F6"),
                        border_radius=8,
                        padding=10,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text("[ LinearLayout Horizontal ]", color="#60A5FA", size=10),
                    )
                elif wt == "LinearV":
                    inner = ft.Container(
                        border=ft.Border.all(1, "#3B82F6"),
                        border_radius=8,
                        padding=10,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text("[ LinearLayout Vertical ]", color="#60A5FA", size=10),
                    )
                elif wt == "ImageView":
                    inner = ft.Container(
                        height=60,
                        bgcolor="#1E293B",
                        border_radius=8,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text("🖼️ ImageView", size=13, color="#CBD5E1"),
                    )
                elif wt == "Switch":
                    inner = ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(w["text"], size=12, color="#F8FAFC"),
                            ft.Container(
                                bgcolor="#10B981",
                                border_radius=12,
                                padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                                content=ft.Text("ON", size=9, weight=ft.FontWeight.W_800, color="#FFFFFF"),
                            ),
                        ],
                    )
                elif wt in ("CheckBox", "RadioButton", "SeekBar", "RatingBar", "Spinner"):
                    inner = ft.Container(
                        bgcolor="#101727",
                        border=ft.Border.all(1, "#334155"),
                        border_radius=8,
                        padding=9,
                        content=ft.Text(f"{wt}: {w['text']}", size=11, color="#CBD5E1"),
                    )
                elif wt == "VideoView":
                    inner = ft.Container(
                        height=78,
                        bgcolor="#111827",
                        border=ft.Border.all(1, "#7F1D1D"),
                        border_radius=8,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(f"▶ VideoView • {w.get('asset', 'choose an asset')}", size=10, color="#FCA5A5"),
                    )
                elif wt == "ProgressBar":
                    inner = ft.ProgressBar(value=0.65, color="#06B6D4", bgcolor="#1E293B")
                else:
                    inner = ft.Container(
                        height=68,
                        bgcolor="#0A0F1D",
                        border=ft.Border.all(1, "#334155"),
                        border_radius=8,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(f"🌐 WebView ({w['text']})", size=11, color="#94A3B8"),
                    )

                node = ft.Container(
                    key=ft.ValueKey(w["id"]),
                    padding=6,
                    border_radius=9,
                    bgcolor="#0A2233" if sel else None,
                    border=ft.Border.all(1.5 if sel else 1, "#06B6D4" if sel else "#1E293B"),
                    on_click=lambda e, i=idx: (setattr(store, "selected_widget_idx", i), refresh_canvas()),
                    content=ft.Column(
                        spacing=3,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.END,
                                visible=sel,
                                controls=[
                                    ft.Container(
                                        bgcolor="#06B6D4",
                                        border_radius=4,
                                        padding=ft.Padding.symmetric(horizontal=5, vertical=1),
                                        content=ft.Text(w["id"], size=9, weight=ft.FontWeight.W_800, color="#02121A"),
                                    )
                                ],
                            ),
                            inner,
                        ],
                    ),
                )
                canvas_col.controls.append(node)

            if not ws:
                canvas_col.controls.append(
                    ft.Text("Tap any widget on the left panel to add to Canvas", size=11, color="#64748B")
                )
                prop_head.value = "No widget selected"
                prop_strip.controls.clear()
            else:
                w = ws[store.selected_widget_idx]
                prop_head.value = f"{w['id']} ({w['type']})"
                chips = [
                    prop_chip("properties", "Full editor", lambda e: open_full_properties()),
                    prop_chip("id", w["id"], lambda e: open_full_properties()),
                    prop_chip("text", w["text"][:16], lambda e: open_prop_dialog("text", "Text / Hint")),
                    prop_chip("bgColor", w["bg"], lambda e: open_prop_dialog("bg", "Background Color", True)),
                    prop_chip("textColor", w["textColor"], lambda e: open_prop_dialog("textColor", "Text Color", True)),
                    prop_chip("textSize", w["size"], lambda e: open_prop_dialog("size", "Text Size (e.g. 16sp)")),
                    prop_chip("event", "onClick →", lambda e, wid=w["id"]: open_logic(f"{wid}:onClick", f"{wid} : onClick")),
                    prop_chip("action", "Delete", lambda e: delete_selected(), danger=True),
                ]
                if w["type"] in ("ImageView", "VideoView"):
                    media_kind = "video" if w["type"] == "VideoView" else "image"
                    chips.insert(5, prop_chip("asset", w.get("asset", "Choose asset")[:16], lambda e, i=store.selected_widget_idx, m=media_kind: choose_widget_asset(i, m)))
                prop_strip.controls = chips
            page.update()

        drawer_items = [
            ft.Text("SCREENS", size=9, weight=ft.FontWeight.W_800, color="#06B6D4"),
        ]
        for activity_name in store.activity_names():
            selected = activity_name == store.active_activity_name
            drawer_items.append(ft.Container(
                bgcolor="#0D2030" if selected else "#101727",
                border=ft.Border.all(1, "#06B6D4" if selected else "#22304D"),
                border_radius=7,
                padding=5,
                on_click=lambda e, n=activity_name: select_activity(n),
                content=ft.Text(activity_name.replace("Activity", ""), size=9, weight=ft.FontWeight.W_700, color="#E2E8F0", max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
            ))
        drawer_items.append(ft.Container(
            bgcolor="#162036",
            border=ft.Border.all(1, "#334155"),
            border_radius=7,
            padding=5,
            on_click=open_add_activity,
            content=ft.Text("+ Activity", size=9, weight=ft.FontWeight.W_800, color="#67E8F9"),
        ))
        drawer_items.append(ft.Divider(height=1, color="#22304D"))
        for name, letter, col in WIDGET_PALETTE:
            if letter is None:
                drawer_items.append(
                    ft.Container(
                        padding=ft.Padding.only(top=6, bottom=2, left=2),
                        content=ft.Text(name, size=9, weight=ft.FontWeight.W_800, color="#06B6D4"),
                    )
                )
            else:
                drawer_items.append(
                    ft.Draggable(
                        group="palette-widget",
                        data=name,
                        content=ft.Container(
                            bgcolor="#162036",
                            border=ft.Border.all(1, "#22304D"),
                            border_radius=9,
                            padding=6,
                            on_click=lambda e, t=name: add_widget(t),
                            content=ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Container(
                                        width=20,
                                        height=20,
                                        border_radius=6,
                                        bgcolor=col,
                                        alignment=ft.Alignment(0, 0),
                                        content=ft.Text(letter, size=10, weight=ft.FontWeight.W_800, color="#FFFFFF"),
                                    ),
                                    ft.Text(name, size=10.5, weight=ft.FontWeight.W_600, color="#E2E8F0"),
                                ],
                            ),
                        ),
                    )
                )

        screen_count = len(store.activity_names())
        activity_items = drawer_items[: screen_count + 2]
        widget_items = drawer_items[screen_count + 3 :]
        activity_strip = ft.Container(
            height=40,
            bgcolor="#0C1220",
            padding=ft.Padding.symmetric(horizontal=6, vertical=3),
            content=ft.Row(spacing=5, scroll=ft.ScrollMode.AUTO, controls=activity_items),
        )
        palette_strip = ft.Container(
            height=56,
            bgcolor="#0C1220",
            padding=ft.Padding.symmetric(horizontal=6, vertical=3),
            content=ft.Row(spacing=5, scroll=ft.ScrollMode.AUTO, controls=widget_items),
        )

        device_frame = ft.Container(
            expand=True,
            bgcolor="#0F172A",
            border=ft.Border.all(2, "#2C3E66"),
            border_radius=18,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Column(
                spacing=0,
                expand=True,
                controls=[
                    ft.Container(
                        bgcolor="#0B1222",
                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("9:41", size=9, color="#94A3B8"),
                                ft.Text("5G 100%", size=9, color="#94A3B8"),
                            ],
                        ),
                    ),
                    ft.Container(
                        bgcolor=store.project.get("theme", "#2563EB"),
                        padding=ft.Padding.symmetric(horizontal=11, vertical=9),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(f"{store.project.get('name', 'App')} · {store.active_activity_name}", size=11, weight=ft.FontWeight.W_700, color="#FFFFFF"),
                                ft.Text("⋮", size=13, color="#FFFFFF"),
                            ],
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        padding=10,
                        content=ft.DragTarget(
                            group="palette-widget",
                            content=canvas_col,
                            on_accept=handle_palette_drop,
                        ),
                    ),
                ],
            ),
        )

        prop_dock = ft.Container(
            bgcolor="#101727",
            border=ft.Border.only(top=ft.BorderSide(1, "#22304D")),
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            prop_head,
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Container(
                                        bgcolor="#162036",
                                        border=ft.Border.all(1, "#22304D"),
                                        border_radius=6,
                                        padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                        content=ft.Text("↑ Up", size=10, color="#CBD5E1"),
                                        on_click=lambda e: move_selected(-1),
                                    ),
                                    ft.Container(
                                        bgcolor="#162036",
                                        border=ft.Border.all(1, "#22304D"),
                                        border_radius=6,
                                        padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                        content=ft.Text("↓ Down", size=10, color="#CBD5E1"),
                                        on_click=lambda e: move_selected(1),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    prop_strip,
                ],
            ),
        )

        refresh_canvas()
        return ft.Column(
            expand=True,
            spacing=0,
            controls=[
                activity_strip,
                palette_strip,
                ft.Container(expand=True, bgcolor="#070B13", padding=ft.Padding.symmetric(horizontal=8, vertical=5), content=device_frame),
                prop_dock,
            ],
        )

    # ---------- TAB 2: EVENT ----------
    def build_event_tab():
        grid_col = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
        filter_row = ft.Row(spacing=6)

        def render_events():
            f = store.event_filter
            filter_row.controls = [
                ft.Container(
                    expand=True,
                    padding=ft.Padding.symmetric(vertical=7),
                    border_radius=9,
                    bgcolor="#172554" if x == f else "#101727",
                    border=ft.Border.all(1, "#3B82F6" if x == f else "#22304D"),
                    alignment=ft.Alignment(0, 0),
                    content=ft.Text(lbl, size=11, weight=ft.FontWeight.W_700, color="#93C5FD" if x == f else "#94A3B8"),
                    on_click=lambda e, v=x: (setattr(store, "event_filter", v), render_events()),
                )
                for x, lbl in [("activity", "Activity"), ("view", "View"), ("component", "Component")]
            ]

            if f == "activity":
                items = [
                    ("onCreate", "onCreate", "When activity starts", "⚡", "#D97706"),
                    ("onStart", "onStart", "Activity visible", "▶️", "#059669"),
                    ("onResume", "onResume", "App resumed", "🔄", "#2563EB"),
                    ("onBackPressed", "onBackPressed", "Back button pressed", "↩️", "#7C3AED"),
                ]
            elif f == "view":
                items = [
                    (f"{w['id']}:onClick", w["id"], "onClick listener", "👆", "#2563EB")
                    for w in store.active_widgets
                ]
            else:
                items = [
                    (f"{c['name']}:onTrigger", f"{c['name']} ({c['type']})", "Component callback", c["icon"], c["color"])
                    for c in store.project.get("components", [])
                ]

            evs = store.active_events
            grid_col.controls.clear()
            for i in range(0, len(items), 2):
                row_cards = []
                for key, title, desc, ico, col in items[i : i + 2]:
                    cnt = len(evs.get(key, []))
                    row_cards.append(
                        ft.Container(
                            expand=True,
                            bgcolor="#101727",
                            border=ft.Border.all(1, "#22304D"),
                            border_radius=14,
                            padding=12,
                            on_click=lambda e, k=key, t=title: open_logic(k, t),
                            content=ft.Column(
                                spacing=6,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Container(
                                                width=34,
                                                height=34,
                                                border_radius=10,
                                                bgcolor="#162036",
                                                border=ft.Border.all(1, col),
                                                alignment=ft.Alignment(0, 0),
                                                content=ft.Text(ico, size=16),
                                            ),
                                            ft.Container(
                                                bgcolor="#2E2009",
                                                border_radius=10,
                                                padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                                                content=ft.Text(f"{cnt} blocks", size=9.5, weight=ft.FontWeight.W_800, color="#FBBF24"),
                                            ),
                                        ],
                                    ),
                                    ft.Text(title, size=12.5, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                                    ft.Text(desc, size=10, color="#94A3B8"),
                                ],
                            ),
                        )
                    )
                if len(row_cards) == 1:
                    row_cards.append(ft.Container(expand=True))
                grid_col.controls.append(ft.Row(spacing=10, controls=row_cards))
            page.update()

        render_events()
        return ft.Container(
            expand=True,
            padding=12,
            content=ft.Column(expand=True, spacing=12, controls=[filter_row, grid_col]),
        )

    # ---------- TAB 3: COMPONENT ----------
    def build_component_tab():
        comp_col = ft.Column(spacing=9, scroll=ft.ScrollMode.AUTO, expand=True)

        def remove_comp(idx: int):
            store.project["components"].pop(idx)
            store.save()
            render_comps()

        def open_add_comp_modal(e):
            var_tf = ft.TextField(label="Component Variable Name", value=f"comp{len(store.project['components']) + 1}", dense=True)
            firebase = store.project.get("firebase", {})

            def available_component(component):
                kind = component["type"]
                if kind in ("FirebaseDB", "FirebaseAuth", "FirebaseStorage"):
                    if not firebase.get("enabled") or not firebase.get("api_key"):
                        return False
                    if kind == "FirebaseDB":
                        return bool(firebase.get("database_enabled", firebase.get("database_url")))
                    if kind == "FirebaseStorage":
                        return bool(firebase.get("storage_enabled", True) and firebase.get("storage_bucket"))
                    return bool(firebase.get("auth_enabled", True))
                return True

            def add_c(meta: dict):
                cname = (var_tf.value or "").strip() or meta["defName"]
                store.project["components"].append(
                    {
                        "name": cname,
                        "type": meta["type"],
                        "icon": meta["icon"],
                        "color": meta["color"],
                        "desc": meta["desc"],
                    }
                )
                store.save()
                page.pop_dialog()
                render_comps()

            cat_items = [
                ft.Container(
                    bgcolor="#162036",
                    border=ft.Border.all(1, "#22304D"),
                    border_radius=12,
                    padding=10,
                    on_click=lambda ev, m=c: add_c(m),
                    content=ft.Row(
                        spacing=10,
                        controls=[
                            ft.Container(
                                width=36,
                                height=36,
                                border_radius=10,
                                bgcolor="#101727",
                                border=ft.Border.all(1, c["color"]),
                                alignment=ft.Alignment(0, 0),
                                content=ft.Text(c["icon"], size=17),
                            ),
                            ft.Column(
                                expand=True,
                                spacing=1,
                                controls=[
                                    ft.Text(c["type"], size=13, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                                    ft.Text(c["desc"], size=10, color="#94A3B8"),
                                ],
                            ),
                            ft.Text("+ Add", size=11, weight=ft.FontWeight.W_700, color="#06B6D4"),
                        ],
                    ),
                )
                for c in COMPONENT_CATALOG
                if available_component(c)
            ]
            firebase_hint = [] if all(available_component(c) for c in COMPONENT_CATALOG if c["type"].startswith("Firebase")) else [
                ft.Container(
                    bgcolor="#172554",
                    border=ft.Border.all(1, "#3B82F6"),
                    border_radius=9,
                    padding=10,
                    content=ft.Text(
                        "Firebase Database/Auth/Storage appear after importing google-services.json and enabling each service in ⋮ → Configuration → Firebase.",
                        size=10,
                        color="#BFDBFE",
                    ),
                )
            ]

            page.show_dialog(
                ft.AlertDialog(
                    bgcolor="#101727",
                    title=ft.Text("Add Sketchware Component", size=15, weight=ft.FontWeight.W_800),
                    content=ft.Container(
                        width=340,
                        height=380,
                        content=ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, controls=[var_tf] + firebase_hint + cat_items),
                    ),
                    actions=[ft.TextButton("Close", on_click=lambda ev: page.pop_dialog())],
                )
            )

        def render_comps():
            comp_col.controls.clear()
            comps = store.project.get("components", [])
            if not store.project.get("app_components_enabled", True):
                comp_col.controls.append(ft.Text("AppComponent palette is turned off. Enable it in ⋮ → Configuration → Libraries.", size=12, color="#94A3B8"))
                page.update()
                return
            for idx, c in enumerate(comps):
                comp_col.controls.append(
                    ft.Container(
                        bgcolor="#101727",
                        border=ft.Border.all(1, "#22304D"),
                        border_radius=14,
                        padding=12,
                        content=ft.Row(
                            spacing=12,
                            controls=[
                                ft.Container(
                                    width=40,
                                    height=40,
                                    border_radius=12,
                                    bgcolor="#162036",
                                    border=ft.Border.all(1, c["color"]),
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.Text(c["icon"], size=18),
                                ),
                                ft.Column(
                                    expand=True,
                                    spacing=2,
                                    controls=[
                                        ft.Text(f"{c['name']} ({c['type']})", size=13, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                                        ft.Text(c["desc"], size=11, color="#94A3B8"),
                                    ],
                                ),
                                ft.IconButton(icon=ft.Icons.CLOSE, icon_color="#FDA4AF", on_click=lambda e, i=idx: remove_comp(i)),
                            ],
                        ),
                    )
                )
            if not comps:
                comp_col.controls.append(
                    ft.Text("Tap + to add Intent, Dialog, SharedPreferences, Timer...", size=12, color="#94A3B8")
                )
            page.update()

        render_comps()
        return ft.Stack(
            expand=True,
            controls=[
                ft.Container(expand=True, padding=12, content=comp_col),
                ft.Container(
                    right=14,
                    bottom=14,
                    width=50,
                    height=50,
                    border_radius=16,
                    gradient=ft.LinearGradient(colors=["#2563EB", "#06B6D4"]),
                    alignment=ft.Alignment(0, 0),
                        content=ft.Icon(ft.Icons.ADD, color="#FFFFFF", size=24),
                        on_click=open_add_comp_modal,
                        visible=store.project.get("app_components_enabled", True),
                    ),
            ],
        )

    # ---------- TAB SWITCHER ----------
    def switch_tab(tab_name: str):
        store.ide_tab = tab_name
        for k, btn in tab_buttons.items():
            active = k == tab_name
            btn.border = ft.Border.only(bottom=ft.BorderSide(2.5, "#06B6D4" if active else "transparent"))
            btn.bgcolor = "#0D2030" if active else "#101727"
            btn.content.color = "#06B6D4" if active else "#94A3B8"
        if tab_name == "view":
            body_host.content = build_view_tab()
        elif tab_name == "event":
            body_host.content = build_event_tab()
        else:
            body_host.content = build_component_tab()
        page.update()

    for t_key, t_lbl in [("view", "VIEW"), ("event", "EVENT"), ("component", "COMPONENT")]:
        tab_buttons[t_key] = ft.Container(
            expand=True,
            padding=ft.Padding.symmetric(vertical=11),
            alignment=ft.Alignment(0, 0),
            bgcolor="#101727",
            content=ft.Text(t_lbl, size=12, weight=ft.FontWeight.W_800, color="#94A3B8"),
            on_click=lambda e, k=t_key: switch_tab(k),
        )

    topbar = ft.Container(
        height=54,
        padding=ft.Padding.symmetric(horizontal=10),
        bgcolor="#101727",
        border=ft.Border.only(bottom=ft.BorderSide(1, "#22304D")),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color="#F8FAFC", on_click=lambda e: navigate("home")),
                        ft.Column(
                            spacing=1,
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[
                                ft.Text(p.get("name", "App"), size=14.5, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                                ft.Text(p.get("pkg", "com.app"), size=10, color="#06B6D4", font_family="monospace"),
                                active_screen_label,
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    spacing=4,
                    controls=[
                        ft.IconButton(icon=ft.Icons.CODE, icon_color="#CBD5E1", tooltip="Source Code", on_click=lambda e: open_code_modal("xml")),
                        ft.IconButton(icon=ft.Icons.DESCRIPTION_OUTLINED, icon_color="#CBD5E1", tooltip="Manifest", on_click=lambda e: open_code_modal("manifest")),
                        ft.IconButton(icon=ft.Icons.BUILD_OUTLINED, icon_color="#CBD5E1", tooltip="Build logs and errors", on_click=lambda e: open_build_logs() if open_build_logs else None),
                        ft.IconButton(icon=ft.Icons.MORE_VERT, icon_color="#06B6D4", tooltip="Configuration", on_click=lambda e: navigate("config")),
                    ],
                ),
            ],
        ),
    )

    footer = ft.Container(
        height=48,
        padding=ft.Padding.symmetric(horizontal=12),
        bgcolor="#0B1120",
        border=ft.Border.only(top=ft.BorderSide(1, "#22304D")),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Container(
                    bgcolor="#162036",
                    border=ft.Border.all(1, "#22304D"),
                    border_radius=8,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                    content=active_layout_label,
                ),
                ft.PopupMenuButton(
                    icon=ft.Icons.MORE_VERT,
                    icon_color="#06B6D4",
                    tooltip="Run and build options",
                    items=[
                        ft.PopupMenuItem(content="▶ Run APK", on_click=lambda e: open_build_modal()),
                        ft.PopupMenuItem(content="Build settings", on_click=lambda e: navigate("config")),
                        ft.PopupMenuItem(content="Build error log", on_click=lambda e: open_build_logs() if open_build_logs else None),
                        ft.PopupMenuItem(content="XML editor", on_click=lambda e: open_code_modal("xml")),
                    ],
                ),
            ],
        ),
    )

    switch_tab(store.ide_tab)
    return ft.Column(
        expand=True,
        spacing=0,
        controls=[
            topbar,
            ft.Row(spacing=0, controls=list(tab_buttons.values())),
            body_host,
            footer,
        ],
    )
