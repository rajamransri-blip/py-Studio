import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from src.state import AppStore, BLOCK_CATEGORIES, is_firebase_database_url, parse_google_services_json


SAMPLE_SERVICES = {
    "project_info": {
        "project_id": "studio-demo",
        "project_number": "123456789",
        "firebase_url": "https://studio-demo-default-rtdb.firebaseio.com",
        "storage_bucket": "studio-demo.appspot.com",
    },
    "client": [
        {
            "client_info": {
                "mobilesdk_app_id": "1:123456789:android:abcdef",
                "android_client_info": {"package_name": "com.sketchpy.demo"},
            },
            "api_key": [{"current_key": "AIzaExampleClientKey"}],
        }
    ],
}


class FirebaseConfigurationTests(unittest.TestCase):
    def test_import_requires_matching_android_package(self):
        parsed = parse_google_services_json(json.dumps(SAMPLE_SERVICES), "com.sketchpy.demo")
        self.assertEqual(parsed["project_id"], "studio-demo")
        self.assertEqual(parsed["package_name"], "com.sketchpy.demo")
        with self.assertRaisesRegex(ValueError, "No Firebase Android client matches"):
            parse_google_services_json(json.dumps(SAMPLE_SERVICES), "com.other.app")

    def test_rejects_invalid_or_incomplete_json(self):
        with self.assertRaisesRegex(ValueError, "not valid UTF-8"):
            parse_google_services_json(b"{bad json", "com.sketchpy.demo")
        with self.assertRaisesRegex(ValueError, "project_info.project_id"):
            parse_google_services_json("{}", "com.sketchpy.demo")

    def test_database_url_must_be_https_firebase_database(self):
        self.assertTrue(is_firebase_database_url("https://demo-default-rtdb.firebaseio.com"))
        self.assertTrue(is_firebase_database_url("https://demo.firebasedatabase.app"))
        self.assertFalse(is_firebase_database_url("http://demo.firebaseio.com"))
        self.assertFalse(is_firebase_database_url("https://example.com"))

    def test_firebase_enabled_exports_config_and_generates_rest_client(self):
        with tempfile.TemporaryDirectory() as data_dir:
            old = os.environ.get("FLET_APP_STORAGE_DATA")
            os.environ["FLET_APP_STORAGE_DATA"] = data_dir
            try:
                store = AppStore()
                config = parse_google_services_json(json.dumps(SAMPLE_SERVICES), "com.sketchpy.demo")
                store.project["firebase"] = {**config, "enabled": True}
                store.project["components"].append({"name": "fb", "type": "FirebaseDB"})
                store.project["events"]["button1:onClick"] = [
                    {"code": 'fb.setValue("users/name", "SketchPy");'},
                    {"code": 'fb.getValue("users/name", new FirebaseValueCallback() { @Override public void onResult(String value) { } });'},
                ]
                java = store.generate_java()
                self.assertIn("class FirebaseDBClient", java)
                self.assertIn("fb.setValue", java)
                self.assertIn("fb.getValue", java)

                project_dir, _, _ = store.export_android_workspace()
                ET.parse(os.path.join(project_dir, "AndroidManifest.xml"))
                ET.parse(os.path.join(project_dir, "res", "layout", "activity_main.xml"))
                ET.parse(os.path.join(project_dir, "res", "values", "firebase.xml"))
                with open(os.path.join(project_dir, "res", "raw", "google_services.json"), encoding="utf-8") as handle:
                    exported = json.load(handle)
                self.assertEqual(exported["project_info"]["project_id"], "studio-demo")
                store.project["firebase"]["enabled"] = False
                store.export_android_workspace()
                self.assertFalse(os.path.exists(os.path.join(project_dir, "res", "values", "firebase.xml")))
                self.assertFalse(os.path.exists(os.path.join(project_dir, "res", "raw", "google_services.json")))
            finally:
                if old is None:
                    os.environ.pop("FLET_APP_STORAGE_DATA", None)
                else:
                    os.environ["FLET_APP_STORAGE_DATA"] = old

    def test_package_change_disables_stale_firebase_client(self):
        with tempfile.TemporaryDirectory() as data_dir:
            old = os.environ.get("FLET_APP_STORAGE_DATA")
            os.environ["FLET_APP_STORAGE_DATA"] = data_dir
            try:
                store = AppStore()
                config = parse_google_services_json(json.dumps(SAMPLE_SERVICES), "com.sketchpy.demo")
                store.project["firebase"] = {**config, "enabled": True}
                store.project["pkg"] = "com.sketchpy.changed"
                java = store.generate_java()
                self.assertIn("new FirebaseDBClient(\"https://studio-demo-default-rtdb.firebaseio.com\", false)", java)
                self.assertIn("if (!enabled)", java)
            finally:
                if old is None:
                    os.environ.pop("FLET_APP_STORAGE_DATA", None)
                else:
                    os.environ["FLET_APP_STORAGE_DATA"] = old

    def test_disabling_firebase_keeps_existing_component_blocks_compile_safe(self):
        with tempfile.TemporaryDirectory() as data_dir:
            old = os.environ.get("FLET_APP_STORAGE_DATA")
            os.environ["FLET_APP_STORAGE_DATA"] = data_dir
            try:
                store = AppStore()
                store.project["components"].append({"name": "fb", "type": "FirebaseDB"})
                store.project["events"]["button1:onClick"] = [
                    {"code": 'fb.setValue("users/name", "SketchPy");'}
                ]
                java = store.generate_java()
                self.assertIn("private FirebaseDBClient fb;", java)
                self.assertIn("fb.setValue", java)
                self.assertIn("new FirebaseDBClient(\"\", false)", java)
                self.assertIn("Firebase is disabled in project settings.", java)
            finally:
                if old is None:
                    os.environ.pop("FLET_APP_STORAGE_DATA", None)
                else:
                    os.environ["FLET_APP_STORAGE_DATA"] = old


if __name__ == "__main__":
    unittest.main()


class ProjectFeatureRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_storage = os.environ.get("FLET_APP_STORAGE_DATA")
        os.environ["FLET_APP_STORAGE_DATA"] = self.temp_dir.name
        self.store = AppStore()

    def tearDown(self):
        if self.old_storage is None:
            os.environ.pop("FLET_APP_STORAGE_DATA", None)
        else:
            os.environ["FLET_APP_STORAGE_DATA"] = self.old_storage
        self.temp_dir.cleanup()

    def test_multiple_activities_generate_layout_java_manifest_and_navigation(self):
        login = self.store.add_activity("Login")
        self.assertEqual(login, "LoginActivity")
        self.store.active_events["onCreate"] = [{"code": 'Toast.makeText(this, "Login screen", Toast.LENGTH_SHORT).show();'}]
        self.store.project["events"]["button1:onClick"] = [{"code": "openScreen(LoginActivity.class);"}]

        login_java = self.store.generate_java(login)
        main_java = self.store.generate_java("MainActivity")
        self.assertIn("public class LoginActivity extends Activity", login_java)
        self.assertIn("setContentView(R.layout.activity_login)", login_java)
        self.assertIn('Toast.makeText(LoginActivity.this, "Login screen"', login_java)
        self.assertIn("openScreen(LoginActivity.class);", main_java)

        manifest = self.store.generate_manifest()
        root = ET.fromstring(manifest)
        android_name = "{http://schemas.android.com/apk/res/android}name"
        declared = {item.get(android_name) for item in root.findall(".//activity")}
        self.assertIn(".MainActivity", declared)
        self.assertIn(".LoginActivity", declared)

        project_dir, _, _ = self.store.export_android_workspace()
        java_dir = os.path.join(project_dir, "java", "com", "sketchpy", "demo")
        self.assertTrue(os.path.isfile(os.path.join(java_dir, "LoginActivity.java")))
        ET.parse(os.path.join(project_dir, "res", "layout", "activity_login.xml"))

    def test_custom_and_selected_permissions_are_emitted_to_manifest(self):
        self.store.project["permissions"] = ["android.permission.CAMERA", "android.permission.POST_NOTIFICATIONS"]
        self.store.project["custom_permissions"] = ["com.example.permission.CUSTOM_ACCESS"]
        root = ET.fromstring(self.store.generate_manifest())
        android_name = "{http://schemas.android.com/apk/res/android}name"
        values = {node.get(android_name) for node in root.findall("uses-permission")}
        self.assertIn("android.permission.INTERNET", values)
        self.assertIn("android.permission.CAMERA", values)
        self.assertIn("android.permission.POST_NOTIFICATIONS", values)
        self.assertIn("com.example.permission.CUSTOM_ACCESS", values)

    def test_video_asset_is_packaged_and_autoplay_logic_is_generated(self):
        filename = self.store.add_asset("welcome.mp4", b"not-a-real-video-but-a-bundled-test-payload")
        widget = {"id": "videoview1", "type": "VideoView", "text": "", "asset": filename}
        self.store.active_widgets.append(widget)
        self.store.active_events.setdefault("onCreate", []).append({
            "cat": "Component", "label": "VideoView auto play", "arg": "videoview1",
            "code": "if (videoview1 != null) videoview1.start();",
        })
        java = self.store.generate_java()
        self.assertIn("R.raw.welcome_mp4", java)
        self.assertIn("if (videoview1 != null) videoview1.start();", java)
        project_dir, _, _ = self.store.export_android_workspace()
        self.assertTrue(os.path.isfile(os.path.join(project_dir, "res", "raw", "welcome_mp4.mp4")))

    def test_jar_import_rejects_nonarchives_and_keeps_duplicate_files(self):
        import io
        import zipfile

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as jar:
            jar.writestr("example/Library.class", b"class")
        content = archive.getvalue()
        with self.assertRaisesRegex(ValueError, "not a valid ZIP/JAR"):
            self.store.add_library("bad.jar", b"not a jar")
        first = self.store.add_library("sample.jar", content)
        second = self.store.add_library("sample.jar", content)
        self.assertEqual(first, "sample.jar")
        self.assertEqual(second, "sample_2.jar")
        self.assertEqual(self.store.project_libraries(), ["sample.jar", "sample_2.jar"])

    def test_all_tool_workspace_bootstrap_has_editable_folders(self):
        expected = ["assets", "src/assets", "lib", "block", "blocks", "resources", "preinstall", "build", "temp"]
        for relative in expected:
            self.assertTrue(os.path.isdir(os.path.join(self.temp_dir.name, relative)), relative)
        project_dir = self.store.project_dir()
        self.assertTrue(os.path.isdir(os.path.join(project_dir, "src", "assets")))
        self.assertTrue(os.path.isdir(os.path.join(project_dir, "libs")))

    def test_manual_src_assets_video_is_discovered_and_packaged(self):
        source_dir = os.path.join(self.store.project_dir(), "src", "assets")
        os.makedirs(source_dir, exist_ok=True)
        with open(os.path.join(source_dir, "manual-video.mp4"), "wb") as handle:
            handle.write(b"manual-video-payload")
        self.store.active_widgets.append({"id": "video1", "type": "VideoView", "text": "", "asset": "manual-video.mp4"})
        self.assertIn("manual-video.mp4", self.store.project_assets())
        self.assertIn("R.raw.manual_video_mp4", self.store.generate_java())
        project_dir, _, _ = self.store.export_android_workspace()
        self.assertTrue(os.path.isfile(os.path.join(project_dir, "res", "raw", "manual_video_mp4.mp4")))

    def test_shared_lib_jars_are_synced_into_project_compiler_libs(self):
        import zipfile
        shared = os.path.join(self.temp_dir.name, "lib", "core-lambda-stubs.jar")
        with zipfile.ZipFile(shared, "w") as jar:
            jar.writestr("example/Stub.class", b"class")
        self.store.export_android_workspace()
        self.assertIn("core-lambda-stubs.jar", self.store.project_libraries())
        self.assertTrue(os.path.isfile(os.path.join(self.store.project_dir(), "libs", "core-lambda-stubs.jar")))

    def test_external_json_blocks_are_loaded_without_executing_code(self):
        block_file = os.path.join(self.temp_dir.name, "block", "custom.json")
        with open(block_file, "w", encoding="utf-8") as handle:
            json.dump({"Component": [{"label": "Custom safe block", "arg": "x", "code": "x = 1;"}]}, handle)
        blocks = self.store.external_blocks("Component")
        self.assertEqual(blocks[0]["label"], "Custom safe block")
        self.assertEqual(blocks[0]["code"], "x = 1;")

    def test_requestnetwork_component_and_logic_blocks_generate_client_methods(self):
        self.store.project["components"].append({"name": "req", "type": "RequestNetwork"})
        for block in BLOCK_CATEGORIES["Component"]["blocks"]:
            if block["label"].startswith("RequestNetwork"):
                self.store.active_events["onCreate"].append(block)
        java = self.store.generate_java()
        self.assertIn("class RequestNetworkClient", java)
        self.assertIn("public void get(String address", java)
        self.assertIn("public void post(String address", java)
        self.assertIn("req.get(\"https://api.example.com/data\"", java)
        self.assertIn("req.post(\"https://api.example.com/data\"", java)


class ResponsiveEditorAndBuildRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_storage = os.environ.get("FLET_APP_STORAGE_DATA")
        os.environ["FLET_APP_STORAGE_DATA"] = self.temp_dir.name
        self.store = AppStore()

    def tearDown(self):
        if self.old_storage is None:
            os.environ.pop("FLET_APP_STORAGE_DATA", None)
        else:
            os.environ["FLET_APP_STORAGE_DATA"] = self.old_storage
        self.temp_dir.cleanup()

    def test_bundled_block_catalog_exceeds_200_and_has_source_for_every_block(self):
        blocks = [block for category in BLOCK_CATEGORIES.values() for block in category["blocks"]]
        self.assertGreaterEqual(len(blocks), 200)
        self.assertGreaterEqual(len(BLOCK_CATEGORIES), 8)
        self.assertTrue(all(block.get("label") and block.get("code") for block in blocks))

    def test_context_dependent_blocks_are_qualified_for_click_and_nested_callbacks(self):
        lookup = {
            block["label"]: block
            for category in BLOCK_CATEGORIES.values()
            for block in category["blocks"]
        }
        self.store.active_events["button1:onClick"] = [
            lookup["Toast message 1"],
            lookup["Finish current screen"],
            lookup["Set status bar blue"],
            lookup["RequestNetwork GET"],
        ]
        java = self.store.generate_java()
        self.assertIn('Toast.makeText(MainActivity.this, "Action complete"', java)
        self.assertIn("MainActivity.this.finish();", java)
        self.assertIn("MainActivity.this.getWindow()", java)
        self.assertIn("MainActivity.this.runOnUiThread(", java)
        self.assertNotIn("Toast.makeText(this,", java)

    def test_widget_properties_generate_safe_responsive_xml_and_rename_event_references(self):
        self.store.active_events["button1:onClick"] = [{"code": "if (button1 != null) button1.setText(\"button1\");"}]
        self.store.update_widget_properties(2, {
            "id": "submitButton",
            "text": 'Submit "now" & continue',
            "size": "18sp",
            "bg": "#12ABEF",
            "textColor": "#FFFFFF",
            "autoResponsive": False,
            "width": "240dp",
            "height": "52dp",
            "margin": "8dp",
            "padding": "12dp",
        })
        self.assertIn("submitButton:onClick", self.store.active_events)
        self.assertIn("submitButton.setText", self.store.active_events["submitButton:onClick"][0]["code"])
        root = ET.fromstring(self.store.generate_xml())
        android_id = "{http://schemas.android.com/apk/res/android}id"
        node = next(item for item in root.iter() if item.attrib.get(android_id) == "@+id/submitButton")
        android = "{http://schemas.android.com/apk/res/android}"
        self.assertEqual(node.attrib[android + "layout_width"], "240dp")
        self.assertEqual(node.attrib[android + "layout_height"], "52dp")
        self.assertEqual(node.attrib[android + "layout_margin"], "8dp")
        self.assertEqual(node.attrib[android + "padding"], "12dp")
        self.assertEqual(node.attrib[android + "text"], 'Submit "now" & continue')
        self.store.update_widget_properties(2, {"autoResponsive": True, "width": "999999px"})
        responsive = ET.fromstring(self.store.generate_xml())
        node = next(item for item in responsive.iter() if item.attrib.get(android_id) == "@+id/submitButton")
        self.assertEqual(node.attrib[android + "layout_width"], "match_parent")
        self.assertEqual(node.attrib[android + "layout_height"], "wrap_content")

    def test_rejects_duplicate_widget_ids_and_persists_build_logs(self):
        with self.assertRaisesRegex(ValueError, "already in use"):
            self.store.update_widget_properties(1, {"id": "button1"})
        self.store.record_build_log("[4/6] D8 dexing failed", "#F87171")
        self.store.record_build_log("Failure to find a provider for the threading module", "#F87171")
        reopened = AppStore()
        rows = reopened.read_build_log()
        self.assertEqual(len(rows), 2)
        self.assertIn("threading module", rows[-1]["message"])
        self.assertTrue(rows[-1]["time"])

    def test_generated_launcher_icon_resource_and_icon_pack_are_exported(self):
        name = self.store.add_asset("brand.png", b"test-png-content")
        self.store.set_launcher_icon(name)
        project_dir, _, _ = self.store.export_android_workspace()
        manifest = ET.parse(os.path.join(project_dir, "AndroidManifest.xml")).getroot()
        android = "{http://schemas.android.com/apk/res/android}"
        application = manifest.find("application")
        self.assertEqual(application.attrib[android + "icon"], "@drawable/app_icon")
        self.assertTrue(os.path.isfile(os.path.join(project_dir, "res", "drawable-nodpi", "app_icon.png")))
        with open(os.path.join(project_dir, "build_assets", "icon.pack"), encoding="utf-8") as handle:
            icon_pack = json.load(handle)
        self.assertEqual(icon_pack["format"], "sketchpy.iconpack.v1")
        self.assertEqual(icon_pack["source_asset"], name)
        self.store.set_launcher_icon(None)
        self.store.export_android_workspace()
        self.assertTrue(os.path.isfile(os.path.join(project_dir, "res", "drawable-nodpi", "app_icon.xml")))
        self.assertFalse(os.path.exists(os.path.join(project_dir, "res", "drawable-nodpi", "app_icon.png")))

    def test_image_and_video_media_assets_bind_and_video_looping_option_generates(self):
        image_name = self.store.add_asset("hero.png", b"image-bytes")
        video_name = self.store.add_asset("clip.mp4", b"video-bytes")
        self.store.active_widgets.extend([
            {"id": "imageview1", "type": "ImageView", "text": "", "asset": image_name},
            {"id": "videoview1", "type": "VideoView", "text": "", "asset": video_name, "looping": True},
        ])
        java = self.store.generate_java()
        self.assertIn("R.raw.hero_png", java)
        self.assertIn("R.raw.clip_mp4", java)
        self.assertIn("setLooping(true)", java)
        self.assertIn("setMediaController(new android.widget.MediaController(this))", java)

    def test_r8_threading_providers_have_explicit_consumer_keep_rules(self):
        rules = Path(__file__).parents[1] / "flet_apk_compiler/flutter/flet_apk_compiler/android/consumer-rules.pro"
        content = rules.read_text(encoding="utf-8")
        self.assertIn("-keep class com.android.tools.r8.threading.providers.blocking.ThreadingModuleBlockingProvider { *; }", content)
        self.assertIn("-keep class com.android.tools.r8.threading.providers.singlethreaded.ThreadingModuleSingleThreadedProvider { *; }", content)


if __name__ == "__main__":
    unittest.main()
