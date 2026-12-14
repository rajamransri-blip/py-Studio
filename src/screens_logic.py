import flet as ft
from state import BLOCK_CATEGORIES


def build_logic_screen(page: ft.Page, store, navigate):
    ev_key = store.active_event_key
    ev_title = store.active_event_title
    store.active_events.setdefault(ev_key, [])

    chain_col = ft.Column(spacing=7, scroll=ft.ScrollMode.AUTO, expand=True)
    cat_row = ft.Row(spacing=6, scroll=ft.ScrollMode.AUTO)
    pal_row = ft.Row(spacing=7, scroll=ft.ScrollMode.AUTO)

    def snap_block(cat: str, blk: dict):
        cat_col = BLOCK_CATEGORIES[cat]["color"]
        store.active_events[ev_key].append(
            {
                "cat": cat,
                "color": cat_col,
                "label": blk["label"],
                "arg": blk["arg"],
                "code": blk["code"],
            }
        )
        store.save()
        render_workspace()

    def remove_block(idx: int):
        store.active_events[ev_key].pop(idx)
        store.save()
        render_workspace()

    def edit_block_arg(idx: int):
        blk = store.active_events[ev_key][idx]
        arg_tf = ft.TextField(label="Argument Value", value=blk.get("arg", ""), dense=True)
        code_tf = ft.TextField(label="Java Code", value=blk.get("code", ""), multiline=True, min_lines=2, dense=True)

        def save_blk(e):
            old_arg = blk.get("arg", "")
            new_arg = arg_tf.value or ""
            blk["arg"] = new_arg
            if code_tf.value == blk.get("code", "") and old_arg and old_arg in blk["code"]:
                blk["code"] = blk["code"].replace(old_arg, new_arg, 1)
            else:
                blk["code"] = code_tf.value or ""
            store.save()
            page.pop_dialog()
            render_workspace()

        page.show_dialog(
            ft.AlertDialog(
                bgcolor="#101727",
                title=ft.Text(f"Edit Block: {blk['label']}", size=15, weight=ft.FontWeight.W_800),
                content=ft.Column(tight=True, spacing=8, controls=[arg_tf, code_tf]),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                    ft.Button(content=ft.Text("Save", color="#FFFFFF"), bgcolor="#2563EB", on_click=save_blk),
                ],
            )
        )

    def render_workspace():
        blocks = store.active_events.get(ev_key, [])
        chain_col.controls.clear()

        for idx, b in enumerate(blocks):
            chain_col.controls.append(
                ft.Container(
                    bgcolor=b.get("color", "#2563EB"),
                    border_radius=9,
                    padding=ft.Padding.symmetric(horizontal=11, vertical=9),
                    on_click=lambda e, i=idx: edit_block_arg(i),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=6,
                                wrap=True,
                                expand=True,
                                controls=[
                                    ft.Text(b["label"], size=11.5, weight=ft.FontWeight.W_700, color="#FFFFFF"),
                                    ft.Container(
                                        bgcolor="#33FFFFFF",
                                        border_radius=12,
                                        padding=ft.Padding.symmetric(horizontal=7, vertical=2),
                                        content=ft.Text(b["arg"], size=10.5, font_family="monospace", color="#FFFFFF"),
                                    ),
                                ],
                            ),
                            ft.Container(
                                bgcolor="#44000000",
                                border_radius=6,
                                padding=ft.Padding.symmetric(horizontal=7, vertical=3),
                                content=ft.Text("✕", size=11, color="#FFFFFF"),
                                on_click=lambda e, i=idx: remove_block(i),
                            ),
                        ],
                    ),
                )
            )

        if not blocks:
            chain_col.controls.append(
                ft.Text(f"Tap any block below to snap inside {ev_title}...", size=11.5, color="#94A3B8")
            )

        cat_row.controls = [
            ft.Container(
                bgcolor=BLOCK_CATEGORIES[c]["color"] if c == store.active_block_cat else "#162036",
                border=ft.Border.all(1, "transparent" if c == store.active_block_cat else "#22304D"),
                border_radius=8,
                padding=ft.Padding.symmetric(horizontal=11, vertical=6),
                content=ft.Text(
                    c,
                    size=11,
                    weight=ft.FontWeight.W_800,
                    color="#FFFFFF" if c == store.active_block_cat else "#94A3B8",
                ),
                on_click=lambda e, x=c: (setattr(store, "active_block_cat", x), render_workspace()),
            )
            for c in BLOCK_CATEGORIES.keys()
        ]

        cat_obj = BLOCK_CATEGORIES[store.active_block_cat]
        available_blocks = list(cat_obj["blocks"])
        if store.active_block_cat == "Component":
            for destination in store.activity_names():
                if destination != store.active_activity_name:
                    available_blocks.append({
                        "label": f"Open {destination}",
                        "arg": destination,
                        "code": f"openScreen({destination}.class);",
                    })
        pal_row.controls = [
            ft.Container(
                bgcolor=cat_obj["color"],
                border_radius=9,
                padding=ft.Padding.symmetric(horizontal=11, vertical=8),
                content=ft.Text(f"+ {blk['label']}", size=11, weight=ft.FontWeight.W_700, color="#FFFFFF"),
                on_click=lambda e, b=blk: snap_block(store.active_block_cat, b),
            )
            for blk in available_blocks
        ]
        page.update()

    topbar = ft.Container(
        height=54,
        padding=ft.Padding.symmetric(horizontal=10),
        bgcolor="#101727",
        border=ft.Border.only(bottom=ft.BorderSide(1, "#22304D")),
        content=ft.Row(
            spacing=8,
            controls=[
                ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color="#F8FAFC", on_click=lambda e: navigate("ide")),
                ft.Column(
                    spacing=1,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Text(ev_title, size=15, weight=ft.FontWeight.W_800, color="#F8FAFC"),
                        ft.Text(f"{store.project['name']} • {store.active_activity_name}.java", size=10, color="#06B6D4", font_family="monospace"),
                    ],
                ),
            ],
        ),
    )

    hat_block = ft.Container(
        gradient=ft.LinearGradient(colors=["#D97706", "#F59E0B"]),
        border_radius=ft.BorderRadius.only(top_left=16, top_right=16, bottom_left=4, bottom_right=4),
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        content=ft.Text(f"⚡ when {ev_title}", size=12.5, weight=ft.FontWeight.W_900, color="#1C1000"),
    )

    render_workspace()
    return ft.Column(
        expand=True,
        spacing=0,
        controls=[
            topbar,
            ft.Container(
                expand=True,
                bgcolor="#070B14",
                padding=14,
                content=ft.Column(
                    expand=True,
                    spacing=8,
                    controls=[
                        hat_block,
                        ft.Container(
                            expand=True,
                            margin=ft.Margin.only(left=8),
                            padding=ft.Padding.only(left=10, top=4),
                            border=ft.Border.only(left=ft.BorderSide(3, "#F59E0B")),
                            content=chain_col,
                        ),
                    ],
                ),
            ),
            ft.Container(
                bgcolor="#101727",
                border=ft.Border.only(top=ft.BorderSide(1, "#22304D")),
                padding=10,
                content=ft.Column(spacing=8, controls=[cat_row, pal_row]),
            ),
        ],
    )
