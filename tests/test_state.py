import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

from src.state import AppStore, is_firebase_database_url, parse_google_services_json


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
