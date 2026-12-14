import json
import os
import re
import tempfile
from xml.sax.saxutils import escape
from urllib.parse import urlparse


COMPONENT_CATALOG = [
    {"type": "Intent", "icon": "🧭", "color": "#0284C7", "defName": "i", "desc": "Open Activity, Browser URL, Share"},
    {"type": "SharedPreferences", "icon": "💾", "color": "#7C3AED", "defName": "sp", "desc": "Save offline key-value data"},
    {"type": "Dialog", "icon": "💬", "color": "#D97706", "defName": "d", "desc": "Material Alert Dialog popup"},
    {"type": "Timer", "icon": "⏱️", "color": "#059669", "defName": "t", "desc": "Delay / Repeating tasks"},
    {"type": "RequestNetwork", "icon": "🌐", "color": "#2563EB", "defName": "req", "desc": "HTTP GET / POST requests"},
    {"type": "Vibrator", "icon": "📳", "color": "#DB2777", "defName": "vib", "desc": "Device haptic feedback"},
    {"type": "FirebaseDB", "icon": "🔥", "color": "#EA580C", "defName": "fb", "desc": "Realtime Database REST get/set"},
]

BLOCK_CATEGORIES = {
    "View": {
        "color": "#2563EB",
        "blocks": [
            {
                "label": "Toast",
                "arg": "Hello from SketchPy!",
                "code": 'Toast.makeText(getApplicationContext(), "Hello from SketchPy!", Toast.LENGTH_SHORT).show();',
            },
            {
                "label": "textview1 setText",
                "arg": "Updated Text!",
                "code": 'if (textview1 != null) textview1.setText("Updated Text!");',
            },
            {
                "label": "button1 setBgColor",
                "arg": "#10B981",
                "code": 'if (button1 != null) button1.setBackgroundColor(Color.parseColor("#10B981"));',
            },
            {
                "label": "setVisibility GONE",
                "arg": "edittext1",
                "code": 'if (edittext1 != null) edittext1.setVisibility(View.GONE);',
            },
        ],
    },
    "Control": {
        "color": "#D97706",
        "blocks": [
            {"label": "if (true) then", "arg": "condition", "code": "if (true) { /* condition block */ }"},
            {"label": "repeat (5) times", "arg": "5", "code": "for (int _i = 0; _i < 5; _i++) { }"},
            {"label": "finishActivity()", "arg": "close", "code": "finish();"},
        ],
    },
    "Component": {
        "color": "#0891B2",
        "blocks": [
            {
                "label": "Intent Open URL",
                "arg": "https://github.com",
                "code": 'Intent _url = new Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com")); startActivity(_url);',
            },
            {
                "label": "SharedPref setKey",
                "arg": "user = Pro",
                "code": 'getSharedPreferences("sketchpy_prefs", MODE_PRIVATE).edit().putString("user", "Pro").apply();',
            },
            {
                "label": "Dialog Show",
                "arg": "Success!",
                "code": 'new AlertDialog.Builder(MainActivity.this).setTitle("Info").setMessage("Success!").setPositiveButton("OK", null).show();',
            },
            {
                "label": "Timer Delay",
                "arg": "1000 ms",
                "code": 'new Handler(Looper.getMainLooper()).postDelayed(new Runnable() { @Override public void run() { Toast.makeText(getApplicationContext(), "Timer Done!", Toast.LENGTH_SHORT).show(); } }, 1000);',
            },
            {
                "label": "FirebaseDB setValue",
                "arg": "users/name = Pysketch",
                "code": 'fb.setValue("users/name", "Pysketch");',
            },
            {
                "label": "FirebaseDB getValue",
                "arg": "users/name",
                "code": 'fb.getValue("users/name", new FirebaseValueCallback() { @Override public void onResult(final String value) { runOnUiThread(new Runnable() { @Override public void run() { Toast.makeText(MainActivity.this, value, Toast.LENGTH_SHORT).show(); } }); } });',
            },
        ],
    },
    "Variable": {
        "color": "#EA580C",
        "blocks": [
            {"label": "String str =", "arg": '"SketchPy"', "code": 'String str = "SketchPy";'},
            {"label": "double count =", "arg": "10", "code": "double count = 10;"},
        ],
    },
    "ASD Java": {
        "color": "#7C3AED",
        "blocks": [
            {
                "label": "StatusBar Dark Color",
                "arg": "#0F172A",
                "code": 'getWindow().setStatusBarColor(Color.parseColor("#0F172A"));',
            }
        ],
    },
}

DEFAULT_PROJECTS = [
    {
        "id": 601,
        "name": "MySketchApp",
        "pkg": "com.sketchpy.demo",
        "ver": "1.0",
        "sdk": "24 / 35",
        "icon": "🚀",
        "theme": "#2563EB",
        "widgets": [
            {"id": "textview1", "type": "TextView", "text": "Welcome to SketchPy Pro!", "textColor": "#F8FAFC", "bg": "transparent", "size": "18sp"},
            {"id": "edittext1", "type": "EditText", "text": "Enter your message...", "textColor": "#E2E8F0", "bg": "#1E293B", "size": "14sp"},
            {"id": "button1", "type": "Button", "text": "Show Toast", "textColor": "#FFFFFF", "bg": "#2563EB", "size": "14sp"},
        ],
        "components": [
            {"name": "i", "type": "Intent", "icon": "🧭", "color": "#0284C7", "desc": "Open Activity, Browser URL, Share"},
            {"name": "sp", "type": "SharedPreferences", "icon": "💾", "color": "#7C3AED", "desc": "Save offline key-value data"},
        ],
        "events": {
            "onCreate": [
                {
                    "cat": "View",
                    "color": "#2563EB",
                    "label": "Toast",
                    "arg": "App Started Offline!",
                    "code": 'Toast.makeText(getApplicationContext(), "App Started Offline!", Toast.LENGTH_SHORT).show();',
                },
                {
                    "cat": "View",
                    "color": "#2563EB",
                    "label": "textview1 setText",
                    "arg": "SketchPy Ready!",
                    "code": 'if (textview1 != null) textview1.setText("SketchPy Ready!");',
                },
            ],
            "button1:onClick": [
                {
                    "cat": "View",
                    "color": "#2563EB",
                    "label": "Toast",
                    "arg": "Button 1 Clicked!",
                    "code": 'Toast.makeText(getApplicationContext(), "Button 1 Clicked!", Toast.LENGTH_SHORT).show();',
                }
            ],
        },
    },
    {
        "id": 602,
        "name": "UPI QR Vault",
        "pkg": "com.rn.upivault",
        "ver": "2.1",
        "sdk": "26 / 35",
        "icon": "⚡",
        "theme": "#059669",
        "widgets": [
            {"id": "textview1", "type": "TextView", "text": "Quick UPI Generator", "textColor": "#34D399", "bg": "transparent", "size": "18sp"},
            {"id": "button1", "type": "Button", "text": "Generate QR", "textColor": "#FFFFFF", "bg": "#059669", "size": "14sp"},
        ],
        "components": [
            {"name": "d", "type": "Dialog", "icon": "💬", "color": "#D97706", "desc": "Material Alert Dialog popup"},
        ],
        "events": {"onCreate": [], "button1:onClick": []},
    },
]


def _safe_id(raw: str, fallback: str = "view1") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "_", (raw or "").strip())
    if not cleaned or cleaned[0].isdigit():
        cleaned = "v_" + cleaned
    return cleaned or fallback


def _safe_pkg(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_.]", "", (raw or "").strip().lower())
    parts = [p for p in cleaned.split(".") if p and p[0].isalpha()]
    return ".".join(parts) if len(parts) >= 2 else "com.sketchpy.demo"


def _parse_sdk(sdk_str: str) -> tuple[int, int]:
    nums = re.findall(r"\d+", sdk_str or "")
    if len(nums) >= 2:
        return int(nums[0]), int(nums[1])
    return 24, 34


def is_firebase_database_url(value: str) -> bool:
    parsed = urlparse((value or "").strip())
    host = (parsed.hostname or "").lower()
    return (
        parsed.scheme == "https"
        and bool(host)
        and (host.endswith(".firebaseio.com") or host.endswith(".firebasedatabase.app"))
    )


def parse_google_services_json(content: bytes | str, package_name: str) -> dict:
    """Extract public Firebase client settings for this Android application."""
    try:
        data = json.loads(content.decode("utf-8-sig") if isinstance(content, bytes) else content)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("The selected file is not valid UTF-8 Google services JSON.") from exc

    project_info = data.get("project_info") if isinstance(data, dict) else None
    if not isinstance(project_info, dict) or not project_info.get("project_id"):
        raise ValueError("Google services JSON is missing project_info.project_id.")

    client = None
    for candidate in data.get("client", []):
        android = (candidate.get("client_info") or {}).get("android_client_info") or {}
        if android.get("package_name") == package_name:
            client = candidate
            break
    if client is None:
        raise ValueError(f"No Firebase Android client matches package name {package_name}.")

    client_info = client.get("client_info") or {}
    app_id = client_info.get("mobilesdk_app_id")
    api_keys = client.get("api_key") or []
    api_key = next((entry.get("current_key") for entry in api_keys if entry.get("current_key")), None)
    if not app_id or not api_key:
        raise ValueError("The matching Firebase client is missing its app ID or API key.")

    return {
        "project_id": project_info["project_id"],
        "project_number": project_info.get("project_number", ""),
        "database_url": project_info.get("firebase_url", ""),
        "storage_bucket": project_info.get("storage_bucket", ""),
        "google_app_id": app_id,
        "api_key": api_key,
        "package_name": package_name,
    }


def _xml_type(w_type: str) -> tuple[str, str]:
    mapping = {
        "TextView": ("TextView", "TextView"),
        "Button": ("Button", "Button"),
        "EditText": ("EditText", "EditText"),
        "ImageView": ("ImageView", "ImageView"),
        "Switch": ("Switch", "Switch"),
        "ProgressBar": ("ProgressBar", "ProgressBar"),
        "WebView": ("WebView", "WebView"),
        "LinearH": ("LinearLayout", "LinearLayout"),
        "CardView": ("LinearLayout", "LinearLayout"),
    }
    return mapping.get(w_type, ("TextView", "TextView"))


class AppStore:
    def __init__(self):
        self.root_dir = os.environ.get("FLET_APP_STORAGE_DATA") or tempfile.gettempdir()
        os.makedirs(self.root_dir, exist_ok=True)
        self.db_path = os.path.join(self.root_dir, "sketchpy_projects.json")
        self.projects = self._load()
        self.current_idx = 0
        self.selected_widget_idx = 0
        self.ide_tab = "view"
        self.event_filter = "activity"
        self.active_event_key = "onCreate"
        self.active_event_title = "onCreate"
        self.active_block_cat = "View"
        self.perms = {"storage": False, "install": False, "notif": False}
        self.last_apk_path = None

    def _load(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list) and data:
                        return data
            except Exception:
                pass
        return json.loads(json.dumps(DEFAULT_PROJECTS))

    def save(self):
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump(self.projects, f, indent=2)
        except Exception:
            pass

    @property
    def project(self) -> dict:
        if self.current_idx >= len(self.projects):
            self.current_idx = 0
        return self.projects[self.current_idx]

    def generate_xml(self) -> str:
        p = self.project
        theme = p.get("theme", "#2563EB")
        app_title = escape(p.get("name", "MySketchApp"))
        lines = [
            '<?xml version="1.0" encoding="utf-8"?>',
            '<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"',
            '    android:layout_width="match_parent"',
            '    android:layout_height="match_parent"',
            '    android:orientation="vertical"',
            '    android:background="#0F172A">',
            f'    <LinearLayout android:layout_width="match_parent" android:layout_height="56dp" android:background="{theme}" android:gravity="center_vertical" android:paddingStart="16dp" android:paddingEnd="16dp">',
            f'        <TextView android:layout_width="wrap_content" android:layout_height="wrap_content" android:text="{app_title}" android:textColor="#FFFFFF" android:textSize="18sp" android:textStyle="bold" />',
            '    </LinearLayout>',
            '    <ScrollView android:layout_width="match_parent" android:layout_height="match_parent">',
            '        <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content" android:orientation="vertical" android:padding="16dp">',
        ]

        for idx, w in enumerate(p.get("widgets", [])):
            wid = _safe_id(w.get("id", f"view{idx+1}"))
            wtype = w.get("type", "TextView")
            txt = escape(w.get("text", ""))
            tcol = w.get("textColor", "#F8FAFC")
            bg = w.get("bg", "transparent")
            size = w.get("size", "16sp")

            if wtype == "TextView":
                lines.append(
                    f'            <TextView android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="wrap_content" '
                    f'android:text="{txt}" android:textColor="{tcol}" android:textSize="{size}" android:paddingBottom="12dp" />'
                )
            elif wtype == "Button":
                bg_hex = bg if bg.startswith("#") else theme
                lines.append(
                    f'            <Button android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="wrap_content" '
                    f'android:text="{txt}" android:textColor="{tcol}" android:background="{bg_hex}" android:layout_marginBottom="12dp" />'
                )
            elif wtype == "EditText":
                lines.append(
                    f'            <EditText android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="wrap_content" '
                    f'android:hint="{txt}" android:textColor="#FFFFFF" android:textColorHint="#94A3B8" android:layout_marginBottom="12dp" />'
                )
            elif wtype == "Switch":
                lines.append(
                    f'            <Switch android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="wrap_content" '
                    f'android:text="{txt}" android:textColor="#F8FAFC" android:layout_marginBottom="12dp" />'
                )
            elif wtype == "ProgressBar":
                lines.append(
                    f'            <ProgressBar android:id="@+id/{wid}" style="?android:attr/progressBarStyleHorizontal" '
                    f'android:layout_width="match_parent" android:layout_height="wrap_content" android:progress="65" android:layout_marginBottom="12dp" />'
                )
            elif wtype == "WebView":
                lines.append(
                    f'            <WebView android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="220dp" android:layout_marginBottom="12dp" />'
                )
            elif wtype == "ImageView":
                lines.append(
                    f'            <ImageView android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="120dp" android:background="#1E293B" android:layout_marginBottom="12dp" />'
                )
            elif wtype == "CardView":
                lines.append(
                    f'            <LinearLayout android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="wrap_content" '
                    f'android:orientation="vertical" android:background="#162036" android:padding="14dp" android:layout_marginBottom="12dp">'
                    f'<TextView android:layout_width="match_parent" android:layout_height="wrap_content" android:text="{txt}" android:textColor="{tcol}" /></LinearLayout>'
                )
            else:
                lines.append(
                    f'            <LinearLayout android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="48dp" '
                    f'android:orientation="horizontal" android:background="#162036" android:layout_marginBottom="12dp" />'
                )

        lines.extend(["        </LinearLayout>", "    </ScrollView>", "</LinearLayout>"])
        return "\n".join(lines)

    def generate_java(self) -> str:
        p = self.project
        pkg = _safe_pkg(p.get("pkg", "com.sketchpy.demo"))
        widgets = p.get("widgets", [])
        events = p.get("events", {})
        firebase = p.get("firebase", {})
        firebase_url = (firebase.get("database_url") or "").strip()
        firebase_enabled = bool(
            firebase.get("enabled")
            and firebase.get("google_app_id")
            and firebase.get("package_name") == pkg
            and is_firebase_database_url(firebase_url)
        )

        decls = []
        binds = []
        seen_ids = set()
        for idx, w in enumerate(widgets):
            wid = _safe_id(w.get("id", f"view{idx+1}"))
            if wid in seen_ids:
                continue
            seen_ids.add(wid)
            _, java_cls = _xml_type(w.get("type", "TextView"))
            decls.append(f"    private {java_cls} {wid};")
            binds.append(f"        {wid} = findViewById(R.id.{wid});")
            if w.get("type") == "WebView":
                url = (w.get("text") or "https://google.com").replace('"', '\\"')
                binds.append(f'        if ({wid} != null) {{ {wid}.getSettings().setJavaScriptEnabled(true); {wid}.loadUrl("{url}"); }}')

        # Ensure default helper refs exist for standard palette blocks so ECJ never fails
        for std_id, std_cls in [("textview1", "TextView"), ("button1", "Button"), ("edittext1", "EditText")]:
            if std_id not in seen_ids:
                decls.append(f"    private {std_cls} {std_id};")

        comp_decls = []
        comp_inits = []
        for c in p.get("components", []):
            cname = _safe_id(c.get("name", "comp1"))
            ctype = c.get("type", "Intent")
            if ctype == "Intent":
                comp_decls.append(f"    private Intent {cname} = new Intent();")
            elif ctype == "SharedPreferences":
                comp_decls.append(f"    private SharedPreferences {cname};")
                comp_inits.append(f'        {cname} = getSharedPreferences("sketchpy_prefs", MODE_PRIVATE);')
            elif ctype == "Dialog":
                comp_decls.append(f"    private AlertDialog.Builder {cname};")
                comp_inits.append(f"        {cname} = new AlertDialog.Builder(this);")
            elif ctype == "Timer":
                comp_decls.append(f"    private Handler {cname} = new Handler(Looper.getMainLooper());")
            elif ctype == "Vibrator":
                comp_decls.append(f"    private Vibrator {cname};")
                comp_inits.append(f"        {cname} = (Vibrator) getSystemService(VIBRATOR_SERVICE);")
            elif ctype == "FirebaseDB":
                comp_decls.append(f"    private FirebaseDBClient {cname};")
                comp_inits.append(
                    f"        {cname} = new FirebaseDBClient({json.dumps(firebase_url)}, {str(firebase_enabled).lower()});"
                )

        has_fb_alias = any(
            c.get("type") == "FirebaseDB" and _safe_id(c.get("name", "")) == "fb"
            for c in p.get("components", [])
        )
        if not has_fb_alias:
            comp_decls.append("    private FirebaseDBClient fb;")
            comp_inits.append(
                f"        fb = new FirebaseDBClient({json.dumps(firebase_url)}, {str(firebase_enabled).lower()});"
            )

        on_create_blocks = "\n".join(
            f"        {b.get('code', '')}" for b in events.get("onCreate", [])
        ) or "        // Add blocks inside onCreate"

        click_blocks = []
        for ev_key, blk_list in events.items():
            if ev_key.endswith(":onClick") and blk_list:
                wid = _safe_id(ev_key.split(":")[0])
                if wid in seen_ids:
                    body = "\n".join(f"                    {b.get('code', '')}" for b in blk_list)
                    click_blocks.append(
                        f"        if ({wid} != null) {{\n"
                        f"            {wid}.setOnClickListener(new View.OnClickListener() {{\n"
                        f"                @Override\n"
                        f"                public void onClick(View _view) {{\n"
                        f"{body}\n"
                        f"                }}\n"
                        f"            }});\n"
                        f"        }}"
                    )

        extra_lifecycle = []
        for lc_name in ("onStart", "onResume", "onBackPressed"):
            lc_blocks = events.get(lc_name, [])
            if lc_blocks:
                body = "\n".join(f"        {b.get('code', '')}" for b in lc_blocks)
                extra_lifecycle.append(
                    f"    @Override\n"
                    f"    protected void {lc_name}() {{\n"
                    f"        super.{lc_name}();\n"
                    f"{body}\n"
                    f"    }}"
                )

        all_decls = "\n".join(decls + comp_decls)
        all_binds = "\n".join(binds + comp_inits)
        all_clicks = "\n".join(click_blocks)
        all_lc = "\n\n".join(extra_lifecycle)
        firebase_nested_class = """
    public interface FirebaseValueCallback { void onResult(String value); }

    private static class FirebaseDBClient {
        private final String baseUrl;
        private final boolean enabled;
        FirebaseDBClient(String databaseUrl, boolean enabled) {
            String normalized = databaseUrl.trim();
            while (normalized.endsWith("/")) normalized = normalized.substring(0, normalized.length() - 1);
            this.baseUrl = normalized;
            this.enabled = enabled;
        }
        private String endpoint(String path) {
            StringBuilder encoded = new StringBuilder();
            for (String part : (path == null ? "" : path).split("/")) {
                if (!part.isEmpty()) encoded.append('/').append(Uri.encode(part));
            }
            return baseUrl + encoded + ".json";
        }
        public void setValue(String path, String value) {
            request("PUT", path, org.json.JSONObject.quote(value == null ? "" : value), null);
        }
        public void getValue(String path, FirebaseValueCallback callback) {
            request("GET", path, null, callback);
        }
        private void request(String method, String path, String body, FirebaseValueCallback callback) {
            if (!enabled) {
                if (callback != null) callback.onResult("Firebase is disabled in project settings.");
                return;
            }
            new Thread(new Runnable() {
                @Override public void run() {
                    HttpURLConnection connection = null;
                    try {
                        connection = (HttpURLConnection) new URL(endpoint(path)).openConnection();
                        connection.setRequestMethod(method);
                        connection.setConnectTimeout(10000);
                        connection.setReadTimeout(15000);
                        if (body != null) {
                            connection.setDoOutput(true);
                            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                            try (java.io.OutputStream output = connection.getOutputStream()) {
                                output.write(body.getBytes("UTF-8"));
                            }
                        }
                        int status = connection.getResponseCode();
                        java.io.InputStream stream = status < 400 ? connection.getInputStream() : connection.getErrorStream();
                        StringBuilder response = new StringBuilder();
                        if (stream != null) {
                            try (java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(stream))) {
                                String line;
                                while ((line = reader.readLine()) != null) response.append(line);
                            }
                        }
                        if (status < 200 || status >= 300) throw new java.io.IOException("HTTP " + status + ": " + response);
                        if (callback != null) callback.onResult(response.toString());
                    } catch (Exception error) {
                        android.util.Log.e("SketchPyFirebase", "Realtime Database request failed", error);
                        if (callback != null) callback.onResult("Firebase error: " + error.getMessage());
                    } finally {
                        if (connection != null) connection.disconnect();
                    }
                }
            }).start();
        }
    }
"""

        return f"""package {pkg};

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Vibrator;
import android.view.View;
import android.webkit.WebView;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends Activity {{
{all_decls}

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
{all_binds}

        // onCreate Blocks
{on_create_blocks}

        // View Click Listeners
{all_clicks}
    }}

{all_lc}

{firebase_nested_class}
}}
"""

    def generate_manifest(self) -> str:
        p = self.project
        pkg = _safe_pkg(p.get("pkg", "com.sketchpy.demo"))
        ver = escape(p.get("ver", "1.0"))
        return f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg}"
    android:versionCode="1"
    android:versionName="{ver}">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.VIBRATE" />

    <application
        android:label="@string/app_name"
        android:theme="@android:style/Theme.Material.NoActionBar">
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
"""

    def export_android_workspace(self) -> tuple[str, int, int]:
        p = self.project
        pkg = _safe_pkg(p.get("pkg", "com.sketchpy.demo"))
        min_sdk, target_sdk = _parse_sdk(p.get("sdk", "24 / 35"))
        proj_dir = os.path.join(self.root_dir, f"project_{p.get('id', 601)}")

        res_layout = os.path.join(proj_dir, "res", "layout")
        res_values = os.path.join(proj_dir, "res", "values")
        java_pkg_dir = os.path.join(proj_dir, "java", *pkg.split("."))
        for d in (res_layout, res_values, java_pkg_dir):
            os.makedirs(d, exist_ok=True)

        strings_xml = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            "<resources>\n"
            f'    <string name="app_name">{escape(p.get("name", "MySketchApp"))}</string>\n'
            "</resources>\n"
        )
        with open(os.path.join(proj_dir, "AndroidManifest.xml"), "w", encoding="utf-8") as f:
            f.write(self.generate_manifest())
        with open(os.path.join(res_values, "strings.xml"), "w", encoding="utf-8") as f:
            f.write(strings_xml)
        with open(os.path.join(res_layout, "activity_main.xml"), "w", encoding="utf-8") as f:
            f.write(self.generate_xml())
        with open(os.path.join(java_pkg_dir, "MainActivity.java"), "w", encoding="utf-8") as f:
            f.write(self.generate_java())

        firebase = p.get("firebase", {})
        database_url = (firebase.get("database_url") or "").strip()
        if firebase.get("enabled") and firebase.get("google_app_id") and is_firebase_database_url(database_url):
            values = {
                "google_app_id": firebase.get("google_app_id", ""),
                "google_api_key": firebase.get("api_key", ""),
                "project_id": firebase.get("project_id", ""),
                "gcm_defaultSenderId": firebase.get("project_number", ""),
                "google_storage_bucket": firebase.get("storage_bucket", ""),
                "firebase_database_url": database_url,
            }
            value_lines = [
                '<?xml version="1.0" encoding="utf-8"?>',
                "<resources>",
            ]
            for key, value in values.items():
                if value:
                    value_lines.append(f'    <string name="{key}" translatable="false">{escape(str(value))}</string>')
            value_lines.append("</resources>")
            with open(os.path.join(res_values, "firebase.xml"), "w", encoding="utf-8") as f:
                f.write("\n".join(value_lines) + "\n")

            raw_dir = os.path.join(proj_dir, "res", "raw")
            os.makedirs(raw_dir, exist_ok=True)
            sanitized_config = {
                "project_info": {
                    "project_id": values["project_id"],
                    "project_number": values["gcm_defaultSenderId"],
                    "firebase_url": database_url,
                    "storage_bucket": values["google_storage_bucket"],
                },
                "client": [{
                    "client_info": {
                        "mobilesdk_app_id": values["google_app_id"],
                        "android_client_info": {"package_name": firebase.get("package_name", pkg)},
                    },
                    "api_key": [{"current_key": values["google_api_key"]}],
                }],
            }
            with open(os.path.join(raw_dir, "google_services.json"), "w", encoding="utf-8") as f:
                json.dump(sanitized_config, f, indent=2)
        else:
            stale_files = [
                os.path.join(res_values, "firebase.xml"),
                os.path.join(proj_dir, "res", "raw", "google_services.json"),
            ]
            for stale_file in stale_files:
                if os.path.isfile(stale_file):
                    os.remove(stale_file)

        return proj_dir, min_sdk, target_sdk
