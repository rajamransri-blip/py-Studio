from typing import Optional
import flet as ft


@ft.control("apk_compiler")
class ApkCompiler(ft.Service):
    on_log: Optional[ft.ControlEventHandler["ApkCompiler"]] = None
    on_complete: Optional[ft.ControlEventHandler["ApkCompiler"]] = None
    on_error: Optional[ft.ControlEventHandler["ApkCompiler"]] = None

    async def request_permission(self, perm_type: str):
        return await self._invoke_method(
            "request_permission",
            {"perm_type": perm_type},
        )

    async def check_permission(self, perm_type: str):
        return await self._invoke_method(
            "check_permission",
            {"perm_type": perm_type},
        )

    async def build_apk(
        self,
        project_dir: str,
        min_sdk: int = 24,
        target_sdk: int = 35,
    ):
        return await self._invoke_method(
            "build_apk",
            {
                "project_dir": project_dir,
                "min_sdk": min_sdk,
                "target_sdk": target_sdk,
            },
        )

    async def install_apk(self, apk_path: str):
        return await self._invoke_method(
            "install_apk",
            {"apk_path": apk_path},
        )
