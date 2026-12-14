import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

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
        self.assertIn('Toast.makeText(this, "Login screen"', login_java)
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
