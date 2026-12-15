import json
import os
import re
import shutil
import tempfile
from datetime import datetime
import xml.etree.ElementTree as ET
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
    {"type": "FirebaseAuth", "icon": "🔐", "color": "#7C3AED", "defName": "auth", "desc": "Firebase email/password sign-in and sign-up"},
    {"type": "FirebaseStorage", "icon": "☁️", "color": "#0284C7", "defName": "storage", "desc": "Upload bundled app assets to Firebase Storage"},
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
            {"label": "SharedPreferences putString", "arg": "key = value", "code": 'sp.edit().putString("key", "value").apply();'},
            {"label": "SharedPreferences getString", "arg": "key", "code": 'String savedValue = sp.getString("key", "");'},
            {"label": "SharedPreferences putBoolean", "arg": "key = true", "code": 'sp.edit().putBoolean("key", true).apply();'},
            {"label": "SharedPreferences getBoolean", "arg": "key", "code": 'boolean savedFlag = sp.getBoolean("key", false);'},
            {"label": "SharedPreferences getInt", "arg": "key", "code": 'int savedNumber = sp.getInt("key", 0);'},
            {"label": "SharedPreferences putInt", "arg": "key = 1", "code": 'sp.edit().putInt("key", 1).apply();'},
            {"label": "SharedPreferences getLong", "arg": "key", "code": 'long savedLong = sp.getLong("key", 0L);'},
            {"label": "SharedPreferences putLong", "arg": "key = 1", "code": 'sp.edit().putLong("key", 1L).apply();'},
            {"label": "SharedPreferences getFloat", "arg": "key", "code": 'float savedFloat = sp.getFloat("key", 0f);'},
            {"label": "SharedPreferences putFloat", "arg": "key = 1.5", "code": 'sp.edit().putFloat("key", 1.5f).apply();'},
            {"label": "SharedPreferences contains", "arg": "key", "code": 'boolean hasKey = sp.contains("key");'},
            {"label": "SharedPreferences remove", "arg": "key", "code": 'sp.edit().remove("key").apply();'},
            {"label": "SharedPreferences clear all", "arg": "clear", "code": 'sp.edit().clear().apply();'},
            {"label": "VideoView play", "arg": "videoview1", "code": 'if (videoview1 != null) videoview1.start();'},
            {"label": "VideoView pause", "arg": "videoview1", "code": 'if (videoview1 != null) videoview1.pause();'},
            {
                "label": "Timer Delay",
                "arg": "1000 ms",
                "code": 'new Handler(Looper.getMainLooper()).postDelayed(new Runnable() { @Override public void run() { Toast.makeText(getApplicationContext(), "Timer Done!", Toast.LENGTH_SHORT).show(); } }, 1000);',
            },
            {
                "label": "RequestNetwork GET",
                "arg": "https://api.example.com/data",
                "code": 'req.get("https://api.example.com/data", new RequestNetworkCallback() { @Override public void onResult(final int statusCode, final String response) { runOnUiThread(new Runnable() { @Override public void run() { Toast.makeText(MainActivity.this, response, Toast.LENGTH_SHORT).show(); } }); } });',
            },
            {
                "label": "RequestNetwork POST JSON",
                "arg": "https://api.example.com/data",
                "code": 'req.post("https://api.example.com/data", "{\\"name\\":\\"SketchPy\\"}", new RequestNetworkCallback() { @Override public void onResult(final int statusCode, final String response) { runOnUiThread(new Runnable() { @Override public void run() { Toast.makeText(MainActivity.this, response, Toast.LENGTH_SHORT).show(); } }); } });',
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
            {"label": "FirebaseAuth signUp", "arg": "email, password", "code": 'auth.signUp("user@example.com", "password", new FirebaseAuthCallback() { @Override public void onResult(final String result) { runOnUiThread(new Runnable() { @Override public void run() { Toast.makeText(MainActivity.this, result, Toast.LENGTH_SHORT).show(); } }); } });'},
            {"label": "FirebaseAuth signIn", "arg": "email, password", "code": 'auth.signIn("user@example.com", "password", new FirebaseAuthCallback() { @Override public void onResult(final String result) { runOnUiThread(new Runnable() { @Override public void run() { Toast.makeText(MainActivity.this, result, Toast.LENGTH_SHORT).show(); } }); } });'},
            {"label": "FirebaseAuth signOut", "arg": "sign out", "code": 'auth.signOut(); fb.setAuthToken("");'},
            {"label": "FirebaseDB use Auth token", "arg": "fb.setAuthToken(auth.getIdToken())", "code": 'fb.setAuthToken(auth.getIdToken());'},
            {"label": "FirebaseStorage upload asset", "arg": "image = uploads/image.png", "code": 'storage.uploadResource(auth.getIdToken(), "image", "uploads/image.png", new FirebaseStorageCallback() { @Override public void onResult(final String result) { runOnUiThread(new Runnable() { @Override public void run() { Toast.makeText(MainActivity.this, result, Toast.LENGTH_SHORT).show(); } }); } });'},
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

SHARED_WORKSPACE_DIRS = (
    "assets",
    "src/assets",
    "lib",
    "block",
    "blocks",
    "resources",
    "preinstall",
    "build",
    "temp",
)


def _add_block(category: str, label: str, arg: str, code: str):
    BLOCK_CATEGORIES[category]["blocks"].append({
        "label": label,
        "arg": arg,
        "code": code,
    })


def _build_bundled_block_library():
    """Add reusable, source-backed blocks using fields always declared by the generator."""
    BLOCK_CATEGORIES.update({
        "Text": {"color": "#8B5CF6", "blocks": []},
        "Math": {"color": "#F97316", "blocks": []},
        "Layout": {"color": "#0EA5E9", "blocks": []},
        "Device": {"color": "#10B981", "blocks": []},
    })

    common_ids = ("textview1", "button1", "edittext1")
    colors = (
        ("Blue", "#2563EB"), ("Green", "#10B981"), ("Purple", "#7C3AED"),
        ("Amber", "#F59E0B"), ("Red", "#EF4444"), ("Cyan", "#06B6D4"),
        ("White", "#FFFFFF"), ("Black", "#000000"), ("Slate", "#334155"),
        ("Pink", "#EC4899"), ("Indigo", "#4F46E5"), ("Orange", "#F97316"),
    )
    for widget_id in common_ids:
        _add_block("View", f"{widget_id} setText", "Hello!", f'if ({widget_id} != null) {widget_id}.setText("Hello!");')
        for title, message in (
            ("Welcome", "Welcome to the app"), ("Saved", "Saved successfully"),
            ("Loading", "Please wait..."), ("Done", "Task complete"),
            ("Try Again", "Please try again"), ("No Data", "No data found"),
            ("Connected", "Connected"), ("Offline", "You are offline"),
            ("Copied", "Copied to clipboard"), ("Good Morning", "Good morning"),
            ("Good Evening", "Good evening"), ("Thank You", "Thank you!"),
        ):
            escaped = json.dumps(message)
            _add_block("Text", f"{widget_id} text: {title}", message, f"if ({widget_id} != null) {widget_id}.setText({escaped});")
        for title, color in colors:
            _add_block("View", f"{widget_id} textColor {title}", color, f'if ({widget_id} != null) {widget_id}.setTextColor(Color.parseColor("{color}"));')
            _add_block("View", f"{widget_id} background {title}", color, f'if ({widget_id} != null) {widget_id}.setBackgroundColor(Color.parseColor("{color}"));')
        for size in (10, 12, 14, 16, 18, 20, 24, 28):
            _add_block("View", f"{widget_id} textSize {size}sp", f"{size}sp", f"if ({widget_id} != null) {widget_id}.setTextSize({size}f);")
        for method, value, label in (
            ("setVisibility", "View.VISIBLE", "Show"),
            ("setVisibility", "View.INVISIBLE", "Hide but keep space"),
            ("setVisibility", "View.GONE", "Hide and remove space"),
            ("setEnabled", "true", "Enable"),
            ("setEnabled", "false", "Disable"),
            ("setAlpha", "1.0f", "Full opacity"),
            ("setAlpha", "0.5f", "Half opacity"),
            ("setPadding", "16, 16, 16, 16", "Padding 16dp"),
        ):
            call = f"{widget_id}.{method}({value})" if method != "setPadding" else f"{widget_id}.setPadding(16, 16, 16, 16)"
            _add_block("View", f"{widget_id} {label}", value, f"if ({widget_id} != null) {call};")
        _add_block("View", f"{widget_id} requestFocus", "focus", f"if ({widget_id} != null) {widget_id}.requestFocus();")
        _add_block("View", f"{widget_id} clearFocus", "clear focus", f"if ({widget_id} != null) {widget_id}.clearFocus();")
        _add_block("View", f"{widget_id} setContentDescription", "Accessible control", f'if ({widget_id} != null) {widget_id}.setContentDescription("Accessible control");')
        _add_block("View", f"{widget_id} append text", " More", f'if ({widget_id} != null) {widget_id}.append(" More");')
        for dp in (4, 8, 12, 24):
            _add_block("Layout", f"{widget_id} padding {dp}dp", f"{dp}dp", f"if ({widget_id} != null) {widget_id}.setPadding({dp}, {dp}, {dp}, {dp});")

    for index, message in enumerate((
        "Action complete", "Please wait", "Network request started", "Network request finished",
        "Form submitted", "Login successful", "Welcome back", "Item added", "Item removed",
        "Settings saved", "Permission needed", "File selected", "Video ready", "Image loaded",
        "Connection lost", "Connection restored", "Copied", "Share this app", "Good job",
        "Something went wrong", "Check your input", "Try again later", "No results",
        "Updated", "Deleted", "Created", "Sync complete", "Download complete",
        "Upload complete", "Tap to continue", "Please enter a value", "Thanks for using this app",
    ), start=1):
        _add_block("Text", f"Toast message {index}", message, f"Toast.makeText(this, {json.dumps(message)}, Toast.LENGTH_SHORT).show();")

    for index, value in enumerate((0, 1, 2, 5, 10, 25, 50, 100, -1, 3, 7, 12, 16, 24, 32, 64), start=1):
        _add_block("Math", f"Show number {value}", str(value), f"Toast.makeText(this, String.valueOf({value}), Toast.LENGTH_SHORT).show();")
        _add_block("Math", f"Show square of {value}", str(value), f"Toast.makeText(this, String.valueOf({value} * {value}), Toast.LENGTH_SHORT).show();")
    for label, expr in (
        ("Maximum of 8 and 12", "Math.max(8, 12)"), ("Minimum of 8 and 12", "Math.min(8, 12)"),
        ("Round 3.6", "Math.round(3.6f)"), ("Absolute value of -9", "Math.abs(-9)"),
        ("Random number 0 to 99", "(int) (Math.random() * 100)"),
        ("Pi", "Math.PI"), ("Square root of 81", "Math.sqrt(81)"),
        ("Current time milliseconds", "System.currentTimeMillis()"),
    ):
        _add_block("Math", label, expr, f"Toast.makeText(this, String.valueOf({expr}), Toast.LENGTH_SHORT).show();")

    control_snippets = (
        ("If textview1 exists", "textview1 != null", "if (textview1 != null) { textview1.setVisibility(View.VISIBLE); }"),
        ("If button1 exists", "button1 != null", "if (button1 != null) { button1.setEnabled(true); }"),
        ("If edittext1 has text", "edittext1 != null", "if (edittext1 != null && edittext1.getText().length() > 0) { Toast.makeText(this, \"Has text\", Toast.LENGTH_SHORT).show(); }"),
        ("If edittext1 is empty", "edittext1 != null", "if (edittext1 != null && edittext1.getText().length() == 0) { edittext1.setError(\"Required\"); }"),
        ("Else example", "condition", "if (textview1 != null) { textview1.setText(\"True\"); } else { Toast.makeText(this, \"False\", Toast.LENGTH_SHORT).show(); }"),
        ("Repeat 3 times", "3", "for (int repeat3 = 0; repeat3 < 3; repeat3++) { }"),
        ("Repeat 5 times", "5", "for (int repeat5 = 0; repeat5 < 5; repeat5++) { }"),
        ("Repeat 10 times", "10", "for (int repeat10 = 0; repeat10 < 10; repeat10++) { }"),
        ("Finish current screen", "finish", "finish();"),
        ("Recreate current screen", "recreate", "recreate();"),
        ("Close keyboard focus", "clear", "if (edittext1 != null) edittext1.clearFocus();"),
        ("Enable button when input exists", "button1", "if (button1 != null && edittext1 != null) button1.setEnabled(edittext1.getText().length() > 0);"),
        ("Set default text if empty", "Welcome", "if (textview1 != null && textview1.getText().length() == 0) textview1.setText(\"Welcome\");"),
        ("Toast if input exists", "edittext1", "if (edittext1 != null && edittext1.getText().length() > 0) Toast.makeText(this, edittext1.getText().toString(), Toast.LENGTH_SHORT).show();"),
        ("Toast current Activity", "getClass", "Toast.makeText(this, getClass().getSimpleName(), Toast.LENGTH_SHORT).show();"),
        ("Hide keyboard focus", "edittext1", "if (edittext1 != null) { edittext1.clearFocus(); }"),
    )
    for label, arg, code in control_snippets:
        _add_block("Control", label, arg, code)

    device_snippets = (
        ("Set status bar blue", 'getWindow().setStatusBarColor(Color.parseColor("#2563EB"));'),
        ("Set status bar green", 'getWindow().setStatusBarColor(Color.parseColor("#10B981"));'),
        ("Set status bar dark", 'getWindow().setStatusBarColor(Color.parseColor("#0F172A"));'),
        ("Set navigation bar dark", 'getWindow().setNavigationBarColor(Color.parseColor("#0F172A"));'),
        ("Keep screen on", "getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);"),
        ("Allow screen sleep", "getWindow().clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);"),
        ("Vibrate briefly", "((android.os.Vibrator) getSystemService(VIBRATOR_SERVICE)).vibrate(100);"),
        ("Share app text", 'startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, "Hello!"), "Share"));'),
        ("Open app settings", 'startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));'),
        ("Show current package", "Toast.makeText(this, getPackageName(), Toast.LENGTH_SHORT).show();"),
    )
    for label, code in device_snippets:
        _add_block("Device", label, label, code)


_build_bundled_block_library()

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


def _safe_activity_name(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "", (raw or "").strip())
    if not cleaned or not cleaned[0].isalpha():
        cleaned = "Screen" + cleaned
    if not cleaned.endswith("Activity"):
        cleaned += "Activity"
    if cleaned == "Activity":
        cleaned = "ScreenActivity"
    return cleaned


def _activity_layout_name(raw: str) -> str:
    activity = _safe_activity_name(raw)
    if activity == "MainActivity":
        return "activity_main"
    base = activity.removesuffix("Activity").lower()
    return f"activity_{base or 'screen'}"


def _safe_pkg(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_.]", "", (raw or "").strip().lower())
    parts = [p for p in cleaned.split(".") if p and p[0].isalpha()]
    return ".".join(parts) if len(parts) >= 2 else "com.sketchpy.demo"


def _safe_filename(raw: str, fallback: str = "asset.bin") -> str:
    base = os.path.basename(raw or fallback)
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base).strip("._")
    return cleaned or fallback


def _safe_resource_name(raw: str) -> str:
    filename = _safe_filename(raw, "asset")
    stem, extension = os.path.splitext(filename)
    cleaned = re.sub(r"[^a-z0-9_]", "_", stem)
    if not cleaned or not cleaned[0].isalpha():
        cleaned = "asset_" + cleaned
    suffix = re.sub(r"[^a-z0-9_]", "_", extension.lstrip(".").lower())
    return f"{cleaned}_{suffix}" if suffix else cleaned


def _safe_color(value: str, fallback: str = "#F8FAFC") -> str:
    value = str(value or "").strip()
    return value if value == "transparent" or re.fullmatch(r"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?", value) else fallback


def _safe_layout_dimension(value: str, fallback: str) -> str:
    value = str(value or "").strip().lower()
    if value in ("match_parent", "wrap_content"):
        return value
    if re.fullmatch(r"[1-9][0-9]{0,3}(?:dp|px)", value):
        return value
    return fallback


def _safe_spacing(value: str, fallback: str = "0dp") -> str:
    value = str(value or "").strip().lower()
    if re.fullmatch(r"(?:0|[1-9][0-9]{0,2})(?:dp|px)", value):
        return value
    return fallback


def _safe_text_size(value: str, fallback: str = "16sp") -> str:
    value = str(value or "").strip().lower()
    return value if re.fullmatch(r"[1-9][0-9]{0,2}sp", value) else fallback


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
        "CheckBox": ("CheckBox", "CheckBox"),
        "RadioButton": ("RadioButton", "RadioButton"),
        "SeekBar": ("SeekBar", "SeekBar"),
        "RatingBar": ("RatingBar", "RatingBar"),
        "Spinner": ("Spinner", "Spinner"),
        "VideoView": ("VideoView", "VideoView"),
        "ProgressBar": ("ProgressBar", "ProgressBar"),
        "WebView": ("WebView", "WebView"),
        "LinearH": ("LinearLayout", "LinearLayout"),
        "LinearV": ("LinearLayout", "LinearLayout"),
        "CardView": ("LinearLayout", "LinearLayout"),
    }
    return mapping.get(w_type, ("TextView", "TextView"))


class AppStore:
    def __init__(self):
        self.app_data_root = os.environ.get("FLET_APP_STORAGE_DATA") or tempfile.gettempdir()
        self.root_dir = self.app_data_root
        os.makedirs(self.root_dir, exist_ok=True)
        self.db_path = os.path.join(self.root_dir, "sketchpy_projects.json")
        self.projects, self.setup_complete = self._load()
        self.current_idx = 0
        self.selected_widget_idx = 0
        self.ide_tab = "view"
        self.event_filter = "activity"
        self.active_event_key = "onCreate"
        self.active_event_title = "onCreate"
        self.active_block_cat = "View"
        self.perms = {"storage": False, "install": False, "notif": False}
        self.last_apk_path = None
        self.build_log_path = os.path.join(self.root_dir, "sketchpy_build_log.json")
        self.ensure_workspace_layout()

    def _load(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict) and isinstance(data.get("projects"), list) and data["projects"]:
                        return data["projects"], bool(data.get("setup_complete", False))
                    if isinstance(data, list) and data:
                        return data, False
            except Exception:
                pass
        return json.loads(json.dumps(DEFAULT_PROJECTS)), False

    def save(self):
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump({"projects": self.projects, "setup_complete": self.setup_complete}, f, indent=2)
        except Exception:
            pass

    def complete_setup(self):
        self.setup_complete = True
        self.save()

    def ensure_workspace_layout(self, root: str | None = None) -> None:
        """Create the editable All-Tool/Pys-style workspace folders."""
        root = root or self.root_dir
        for relative in SHARED_WORKSPACE_DIRS:
            os.makedirs(os.path.join(root, relative), exist_ok=True)
        project_root = os.path.join(root, f"project_{self.project.get('id', 601)}")
        for relative in ("assets", os.path.join("src", "assets"), "libs", "lib", "block"):
            os.makedirs(os.path.join(project_root, relative), exist_ok=True)

    def external_blocks(self, category: str) -> list[dict]:
        """Load optional block JSON files from the shared block folder."""
        loaded = []
        for folder in (os.path.join(self.root_dir, "block"), os.path.join(self.root_dir, "blocks")):
            if not os.path.isdir(folder):
                continue
            for filename in sorted(os.listdir(folder)):
                if not filename.lower().endswith(".json"):
                    continue
                try:
                    with open(os.path.join(folder, filename), "r", encoding="utf-8") as handle:
                        data = json.load(handle)
                    rows = data.get(category, []) if isinstance(data, dict) else []
                    if isinstance(rows, list):
                        loaded.extend(row for row in rows if isinstance(row, dict) and row.get("label") and row.get("code"))
                except (OSError, json.JSONDecodeError):
                    continue
        return loaded

    def record_build_log(self, message: str, color: str = "#38BDF8"):
        rows = self.read_build_log()
        rows.append({
            "time": datetime.now().astimezone().isoformat(timespec="seconds"),
            "message": str(message)[:6000],
            "color": _safe_color(color, "#CBD5E1"),
        })
        rows = rows[-500:]
        temp_path = self.build_log_path + ".tmp"
        try:
            with open(temp_path, "w", encoding="utf-8") as handle:
                json.dump(rows, handle, ensure_ascii=False, indent=2)
            os.replace(temp_path, self.build_log_path)
        except OSError:
            try:
                os.remove(temp_path)
            except OSError:
                pass

    def read_build_log(self) -> list[dict]:
        try:
            with open(self.build_log_path, "r", encoding="utf-8") as handle:
                rows = json.load(handle)
            return rows[-500:] if isinstance(rows, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def clear_build_log(self):
        try:
            os.remove(self.build_log_path)
        except OSError:
            pass

    def update_widget_properties(self, widget_idx: int, changes: dict) -> None:
        widgets = self.active_widgets
        if not 0 <= widget_idx < len(widgets):
            raise ValueError("Select a canvas widget before editing its properties.")
        widget = widgets[widget_idx]
        if "id" in changes:
            new_id = _safe_id(changes["id"])
            if any(i != widget_idx and _safe_id(row.get("id", "")) == new_id for i, row in enumerate(widgets)):
                raise ValueError(f"Widget ID {new_id} is already in use on this screen.")
            old_id = _safe_id(widget.get("id", "view1"))
            if new_id != old_id:
                events = self.active_events
                for key in list(events):
                    for block in events.get(key, []):
                        block["code"] = re.sub(rf"\b{re.escape(old_id)}\b", new_id, block.get("code", ""))
                if f"{old_id}:onClick" in events:
                    events[f"{new_id}:onClick"] = events.pop(f"{old_id}:onClick")
                widget["id"] = new_id
        for key in ("text", "scaleType"):
            if key in changes:
                widget[key] = str(changes[key] or "")[:4000]
        for key in ("bg", "textColor"):
            if key in changes:
                widget[key] = _safe_color(changes[key], widget.get(key, "#F8FAFC"))
        if "size" in changes:
            widget["size"] = _safe_text_size(changes["size"], widget.get("size", "16sp"))
        for key in ("width", "height"):
            if key in changes:
                default = "match_parent" if key == "width" else ("220dp" if widget.get("type") == "VideoView" else "wrap_content")
                widget[key] = _safe_layout_dimension(changes[key], default)
        for key in ("margin", "padding"):
            if key in changes:
                widget[key] = _safe_spacing(changes[key])
        for key in ("autoResponsive", "looping", "adjustViewBounds"):
            if key in changes:
                widget[key] = bool(changes[key])
        if "scaleType" in changes and widget.get("scaleType") not in {
            "FIT_CENTER", "CENTER_CROP", "CENTER_INSIDE", "FIT_XY", "FIT_START", "FIT_END", "CENTER"
        }:
            widget["scaleType"] = "CENTER_CROP"
        self.save()

    def use_pys_folder(self) -> bool:
        """Move project state/workspaces into public All-Tool storage when Android grants access."""
        target = os.environ.get("FLET_SHARED_STORAGE_ROOT", "/storage/emulated/0/All-Tool")
        old_root = self.root_dir
        try:
            os.makedirs(target, exist_ok=True)
            self.ensure_workspace_layout(target)
            probe = os.path.join(target, ".write_test")
            with open(probe, "w", encoding="utf-8") as handle:
                handle.write("ok")
            os.remove(probe)

            target_db = os.path.join(target, "sketchpy_projects.json")
            target_logs = os.path.join(target, "sketchpy_build_log.json")
            if os.path.isfile(self.build_log_path) and not os.path.exists(target_logs):
                shutil.copy2(self.build_log_path, target_logs)
            if os.path.isfile(target_db):
                try:
                    with open(target_db, "r", encoding="utf-8") as handle:
                        saved_projects = json.load(handle)
                    if isinstance(saved_projects, dict) and isinstance(saved_projects.get("projects"), list) and saved_projects["projects"]:
                        self.projects = saved_projects["projects"]
                        self.setup_complete = bool(saved_projects.get("setup_complete", self.setup_complete))
                    elif isinstance(saved_projects, list) and saved_projects:
                        self.projects = saved_projects
                except (OSError, json.JSONDecodeError):
                    pass

            if os.path.abspath(old_root) != os.path.abspath(target):
                for entry in os.listdir(old_root):
                    if not entry.startswith("project_"):
                        continue
                    source = os.path.join(old_root, entry)
                    destination = os.path.join(target, entry)
                    if os.path.isdir(source) and not os.path.exists(destination):
                        shutil.copytree(source, destination)

            shared_assets = os.path.join(target, "assets")
            for project_name in os.listdir(target):
                for relative in ("assets", os.path.join("src", "assets")):
                    project_assets = os.path.join(target, project_name, relative)
                    if not os.path.isdir(project_assets):
                        continue
                    for asset_name in os.listdir(project_assets):
                        source = os.path.join(project_assets, asset_name)
                        destination = os.path.join(shared_assets, asset_name)
                        if os.path.isfile(source) and not os.path.exists(destination):
                            shutil.copy2(source, destination)

            self.root_dir = target
            self.db_path = target_db
            self.build_log_path = os.path.join(target, "sketchpy_build_log.json")
            self.ensure_workspace_layout(target)
            self.save()
            return True
        except (OSError, PermissionError):
            self.root_dir = old_root
            self.db_path = os.path.join(old_root, "sketchpy_projects.json")
            self.build_log_path = os.path.join(old_root, "sketchpy_build_log.json")
            return False

    def project_dir(self) -> str:
        return os.path.join(self.root_dir, f"project_{self.project.get('id', 601)}")

    def project_assets(self) -> list[str]:
        names = set()
        for relative in ("assets", os.path.join("src", "assets")):
            folder = os.path.join(self.project_dir(), relative)
            if os.path.isdir(folder):
                names.update(name for name in os.listdir(folder) if os.path.isfile(os.path.join(folder, name)))
        return sorted(names)

    def _find_project_asset(self, filename: str) -> str:
        safe_name = _safe_filename(filename)
        for relative in ("assets", os.path.join("src", "assets")):
            candidate = os.path.join(self.project_dir(), relative, safe_name)
            if os.path.isfile(candidate):
                return candidate
        return os.path.join(self.project_dir(), "assets", safe_name)

    def add_asset(self, filename: str, content: bytes) -> str:
        if not content or len(content) > 150 * 1024 * 1024:
            raise ValueError("Choose a non-empty asset smaller than 150 MB.")
        safe_name = _safe_filename(filename, "asset.bin")
        folder = os.path.join(self.project_dir(), "src", "assets")
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, safe_name)
        stem, ext = os.path.splitext(safe_name)
        suffix = 2
        while os.path.exists(target):
            target = os.path.join(folder, f"{stem}_{suffix}{ext}")
            suffix += 1
        with open(target, "wb") as handle:
            handle.write(content)
        if os.path.basename(os.path.normpath(self.root_dir)) == "All-Tool":
            shared_folder = os.path.join(self.root_dir, "assets")
            os.makedirs(shared_folder, exist_ok=True)
            shared_target = os.path.join(shared_folder, os.path.basename(target))
            if os.path.abspath(shared_target) != os.path.abspath(target):
                shutil.copyfile(target, shared_target)
        # Keep the legacy project/assets path in sync for existing exporters and tools.
        legacy_folder = os.path.join(self.project_dir(), "assets")
        os.makedirs(legacy_folder, exist_ok=True)
        legacy_target = os.path.join(legacy_folder, os.path.basename(target))
        if os.path.abspath(legacy_target) != os.path.abspath(target):
            shutil.copyfile(target, legacy_target)
        return os.path.basename(target)

    def remove_asset(self, filename: str):
        safe_name = _safe_filename(filename)
        for relative in ("assets", os.path.join("src", "assets")):
            target = os.path.join(self.project_dir(), relative, safe_name)
            if os.path.isfile(target):
                os.remove(target)
        if self.project.get("icon_asset") == _safe_filename(filename):
            self.project.pop("icon_asset", None)
            self.save()

    def set_launcher_icon(self, filename: str | None):
        if not filename:
            self.project.pop("icon_asset", None)
            self.save()
            return
        safe_name = _safe_filename(filename)
        if os.path.splitext(safe_name)[1].lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise ValueError("Launcher icons must be PNG, JPEG or WebP images.")
        if safe_name not in self.project_assets():
            raise ValueError("Select an image that exists in this project's Assets.")
        self.project["icon_asset"] = safe_name
        self.save()

    def project_libraries(self) -> list[str]:
        names = set()
        for relative in ("libs", "lib"):
            folder = os.path.join(self.project_dir(), relative)
            if os.path.isdir(folder):
                names.update(name for name in os.listdir(folder) if name.lower().endswith(".jar") and os.path.isfile(os.path.join(folder, name)))
        return sorted(names)

    def sync_shared_libraries(self) -> list[str]:
        """Copy valid JARs from All-Tool/lib into the project's compiler libs."""
        destination_dir = os.path.join(self.project_dir(), "libs")
        os.makedirs(destination_dir, exist_ok=True)
        copied = []
        for source_dir in (os.path.join(self.root_dir, "lib"), os.path.join(self.root_dir, "libs")):
            if not os.path.isdir(source_dir):
                continue
            for name in sorted(os.listdir(source_dir)):
                source = os.path.join(source_dir, name)
                if not name.lower().endswith(".jar") or not os.path.isfile(source):
                    continue
                destination = os.path.join(destination_dir, _safe_filename(name, "library.jar"))
                if os.path.abspath(source) != os.path.abspath(destination):
                    shutil.copy2(source, destination)
                copied.append(os.path.basename(destination))
        return sorted(set(copied))

    def add_library(self, filename: str, content: bytes) -> str:
        if not filename.lower().endswith(".jar"):
            raise ValueError("Only .jar libraries are supported (AAR files are not yet supported).")
        if not content or len(content) > 50 * 1024 * 1024:
            raise ValueError("Choose a non-empty JAR smaller than 50 MB.")
        if not content.startswith(b"PK\x03\x04"):
            raise ValueError("The selected file is not a valid ZIP/JAR archive.")
        safe_name = _safe_filename(filename, "library.jar")
        folder = os.path.join(self.project_dir(), "libs")
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, safe_name)
        stem, ext = os.path.splitext(safe_name)
        suffix = 2
        while os.path.exists(target):
            target = os.path.join(folder, f"{stem}_{suffix}{ext}")
            suffix += 1
        with open(target, "wb") as handle:
            handle.write(content)
        return os.path.basename(target)

    def remove_library(self, filename: str):
        target = os.path.join(self.project_dir(), "libs", _safe_filename(filename, "library.jar"))
        if os.path.isfile(target):
            os.remove(target)

    @property
    def project(self) -> dict:
        if self.current_idx >= len(self.projects):
            self.current_idx = 0
        return self.projects[self.current_idx]

    def activity_names(self) -> list[str]:
        names = ["MainActivity"]
        names.extend(
            item.get("name", "")
            for item in self.project.get("activities", [])
            if isinstance(item, dict) and item.get("name") and item.get("name") != "MainActivity"
        )
        return list(dict.fromkeys(names))

    @property
    def active_activity_name(self) -> str:
        selected = self.project.get("active_activity", "MainActivity")
        return selected if selected in self.activity_names() else "MainActivity"

    def set_active_activity(self, name: str):
        if name not in self.activity_names():
            raise ValueError(f"Unknown activity: {name}")
        self.project["active_activity"] = name
        self.selected_widget_idx = 0
        self.save()

    def add_activity(self, raw_name: str) -> str:
        name = _safe_activity_name(raw_name)
        if name in self.activity_names():
            raise ValueError(f"{name} already exists in this project.")
        self.project.setdefault("activities", []).append({
            "name": name,
            "widgets": [
                {"id": "textview1", "type": "TextView", "text": name.replace("Activity", ""), "textColor": "#F8FAFC", "bg": "transparent", "size": "18sp"},
                {"id": "button1", "type": "Button", "text": "Continue", "textColor": "#FFFFFF", "bg": self.project.get("theme", "#2563EB"), "size": "14sp"},
            ],
            "events": {"onCreate": [], "button1:onClick": []},
        })
        self.set_active_activity(name)
        return name

    def activity_widgets_for(self, name: str) -> list[dict]:
        if name == "MainActivity":
            return self.project.setdefault("widgets", [])
        for item in self.project.setdefault("activities", []):
            if item.get("name") == name:
                return item.setdefault("widgets", [])
        raise ValueError(f"Unknown activity: {name}")

    def activity_events_for(self, name: str) -> dict:
        if name == "MainActivity":
            return self.project.setdefault("events", {})
        for item in self.project.setdefault("activities", []):
            if item.get("name") == name:
                return item.setdefault("events", {})
        raise ValueError(f"Unknown activity: {name}")

    @property
    def active_widgets(self) -> list[dict]:
        return self.activity_widgets_for(self.active_activity_name)

    @property
    def active_events(self) -> dict:
        return self.activity_events_for(self.active_activity_name)

    def generate_xml(self, activity_name: str | None = None) -> str:
        p = self.project
        activity_name = activity_name or self.active_activity_name
        overrides = p.get("xml_overrides", {})
        if isinstance(overrides, dict) and overrides.get(activity_name):
            return str(overrides[activity_name])
        widgets = self.activity_widgets_for(activity_name)
        theme = _safe_color(p.get("theme", "#2563EB"), "#2563EB")
        app_title = escape(str(p.get("name", "MySketchApp")), {'"': "&quot;"})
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

        for idx, w in enumerate(widgets):
            wid = _safe_id(w.get("id", f"view{idx+1}"))
            wtype = w.get("type", "TextView")
            txt = escape(str(w.get("text", "")), {'"': "&quot;"})
            tcol = w.get("textColor", "#F8FAFC")
            bg = _safe_color(w.get("bg", "transparent"), "transparent")
            tcol = _safe_color(tcol)
            size = _safe_text_size(w.get("size", "16sp"))
            auto = bool(w.get("autoResponsive", True))
            width = "match_parent" if auto else _safe_layout_dimension(w.get("width", "match_parent"), "match_parent")
            height = ("220dp" if wtype == "VideoView" else "wrap_content") if auto else _safe_layout_dimension(w.get("height", "wrap_content"), "wrap_content")
            margin = _safe_spacing(w.get("margin", "0dp"))
            padding = _safe_spacing(w.get("padding", "0dp"))
            bg_attr = f'android:background="{bg}" ' if bg != "transparent" else ""
            shared_layout = f'android:layout_width="{width}" android:layout_height="{height}" android:layout_margin="{margin}" android:padding="{padding}"'

            if wtype == "TextView":
                lines.append(
                    f'            <TextView android:id="@+id/{wid}" {shared_layout} {bg_attr}'
                    f'android:text="{txt}" android:textColor="{tcol}" android:textSize="{size}" />'
                )
            elif wtype == "Button":
                bg_hex = bg if bg.startswith("#") else theme
                lines.append(
                    f'            <Button android:id="@+id/{wid}" {shared_layout} '
                    f'android:text="{txt}" android:textColor="{tcol}" android:textSize="{size}" android:background="{bg_hex}" />'
                )
            elif wtype == "EditText":
                lines.append(
                    f'            <EditText android:id="@+id/{wid}" {shared_layout} {bg_attr}'
                    f'android:hint="{txt}" android:textColor="{tcol}" android:textColorHint="#94A3B8" android:textSize="{size}" />'
                )
            elif wtype == "Switch":
                lines.append(
                    f'            <Switch android:id="@+id/{wid}" {shared_layout} {bg_attr}'
                    f'android:text="{txt}" android:textColor="{tcol}" android:textSize="{size}" />'
                )
            elif wtype in ("CheckBox", "RadioButton"):
                lines.append(
                    f'            <{wtype} android:id="@+id/{wid}" {shared_layout} {bg_attr}'
                    f'android:text="{txt}" android:textColor="{tcol}" android:textSize="{size}" />'
                )
            elif wtype == "SeekBar":
                lines.append(
                    f'            <SeekBar android:id="@+id/{wid}" {shared_layout} {bg_attr}'
                    'android:max="100" android:progress="40" />'
                )
            elif wtype == "RatingBar":
                lines.append(
                    f'            <RatingBar android:id="@+id/{wid}" {shared_layout} {bg_attr}'
                    'android:numStars="5" android:rating="3" android:stepSize="1" />'
                )
            elif wtype == "Spinner":
                lines.append(
                    f'            <Spinner android:id="@+id/{wid}" {shared_layout} {bg_attr} />'
                )
            elif wtype == "VideoView":
                lines.append(
                    f'            <VideoView android:id="@+id/{wid}" {shared_layout} {bg_attr} />'
                )
            elif wtype in ("LinearH", "LinearV"):
                orientation = "horizontal" if wtype == "LinearH" else "vertical"
                lines.append(
                    f'            <LinearLayout android:id="@+id/{wid}" {shared_layout} '
                    f'android:orientation="{orientation}" android:background="{bg if bg.startswith("#") else "#162036"}" />'
                )
            elif wtype == "ProgressBar":
                lines.append(
                    f'            <ProgressBar android:id="@+id/{wid}" style="?android:attr/progressBarStyleHorizontal" '
                    f'{shared_layout} {bg_attr}android:progress="65" />'
                )
            elif wtype == "WebView":
                lines.append(
                    f'            <WebView android:id="@+id/{wid}" {shared_layout} {bg_attr} />'
                )
            elif wtype == "ImageView":
                scale_type = w.get("scaleType", "CENTER_CROP")
                if scale_type not in {"FIT_CENTER", "CENTER_CROP", "CENTER_INSIDE", "FIT_XY", "FIT_START", "FIT_END", "CENTER"}:
                    scale_type = "CENTER_CROP"
                lines.append(
                    f'            <ImageView android:id="@+id/{wid}" {shared_layout} android:background="{bg if bg.startswith("#") else "#1E293B"}" android:scaleType="{scale_type}" android:adjustViewBounds="{str(bool(w.get("adjustViewBounds", True))).lower()}" />'
                )
            elif wtype == "CardView":
                lines.append(
                    f'            <LinearLayout android:id="@+id/{wid}" {shared_layout} '
                    f'android:orientation="vertical" android:background="{bg if bg.startswith("#") else "#162036"}">'
                    f'<TextView android:layout_width="match_parent" android:layout_height="wrap_content" android:text="{txt}" android:textColor="{tcol}" /></LinearLayout>'
                )
            else:
                lines.append(
                    f'            <LinearLayout android:id="@+id/{wid}" android:layout_width="match_parent" android:layout_height="48dp" '
                    f'android:orientation="horizontal" android:background="#162036" android:layout_marginBottom="12dp" />'
                )

        lines.extend(["        </LinearLayout>", "    </ScrollView>", "</LinearLayout>"])
        return "\n".join(lines)

    def save_xml_override(self, activity_name: str, source: str) -> None:
        try:
            root = ET.fromstring(source)
        except ET.ParseError as exc:
            raise ValueError(f"XML is not valid: {exc}") from exc
        root_name = root.tag.split("}")[-1]
        if root_name not in {"LinearLayout", "ScrollView", "FrameLayout", "RelativeLayout", "ConstraintLayout"}:
            raise ValueError("The root must be an Android layout container.")
        self.project.setdefault("xml_overrides", {})[activity_name] = source.strip()
        self.save()

    def clear_xml_override(self, activity_name: str) -> None:
        overrides = self.project.get("xml_overrides", {})
        if isinstance(overrides, dict):
            overrides.pop(activity_name, None)
            if not overrides:
                self.project.pop("xml_overrides", None)
            self.save()

    def generate_java(self, activity_name: str | None = None) -> str:
        p = self.project
        activity_name = activity_name or self.active_activity_name
        class_name = _safe_activity_name(activity_name)
        layout_name = _activity_layout_name(activity_name)
        pkg = _safe_pkg(p.get("pkg", "com.sketchpy.demo"))
        widgets = self.activity_widgets_for(activity_name)
        events = self.activity_events_for(activity_name)
        firebase = p.get("firebase", {})
        firebase_url = (firebase.get("database_url") or "").strip()
        firebase_enabled = bool(
            firebase.get("enabled")
            and firebase.get("google_app_id")
            and firebase.get("api_key")
            and firebase.get("package_name") == pkg
        )
        firebase_db_enabled = bool(
            firebase_enabled
            and firebase.get("database_enabled", is_firebase_database_url(firebase_url))
            and is_firebase_database_url(firebase_url)
        )
        firebase_auth_enabled = bool(firebase_enabled and firebase.get("auth_enabled", True))
        firebase_storage_enabled = bool(
            firebase_enabled and firebase.get("storage_enabled", True) and firebase.get("storage_bucket")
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
            asset_name = _safe_filename(w.get("asset", "")) if w.get("asset") else ""
            asset_path = self._find_project_asset(asset_name) if asset_name else ""
            if asset_name and os.path.isfile(asset_path):
                resource = _safe_resource_name(asset_name)
                if w.get("type") == "VideoView":
                    binds.append(
                        f'        if ({wid} != null) {{ {wid}.setVideoURI(Uri.parse("android.resource://" + getPackageName() + "/" + R.raw.{resource})); '
                        f'        {wid}.setMediaController(new android.widget.MediaController(this)); '
                        f'        {wid}.setOnPreparedListener(new android.media.MediaPlayer.OnPreparedListener() {{ '
                        f'@Override public void onPrepared(android.media.MediaPlayer player) {{ player.setLooping({str(bool(w.get("looping", False))).lower()}); }} }}); }}'
                    )
                elif w.get("type") == "ImageView":
                    binds.append(
                        f'        if ({wid} != null) {wid}.setImageURI(Uri.parse("android.resource://" + getPackageName() + "/" + R.raw.{resource}));'
                    )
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
            elif ctype == "RequestNetwork":
                comp_decls.append(f"    private RequestNetworkClient {cname} = new RequestNetworkClient();")
            elif ctype == "FirebaseDB":
                comp_decls.append(f"    private FirebaseDBClient {cname};")
                comp_inits.append(
                    f"        {cname} = new FirebaseDBClient({json.dumps(firebase_url)}, {str(firebase_db_enabled).lower()});"
                )
            elif ctype == "FirebaseAuth":
                comp_decls.append(f"    private FirebaseAuthClient {cname};")
                comp_inits.append(
                    f"        {cname} = new FirebaseAuthClient({json.dumps(firebase.get('api_key', ''))}, {str(firebase_auth_enabled).lower()});"
                )
            elif ctype == "FirebaseStorage":
                comp_decls.append(f"    private FirebaseStorageClient {cname};")
                comp_inits.append(
                    f"        {cname} = new FirebaseStorageClient(this, {json.dumps(firebase.get('storage_bucket', ''))}, {str(firebase_storage_enabled).lower()});"
                )

        has_fb_alias = any(
            c.get("type") == "FirebaseDB" and _safe_id(c.get("name", "")) == "fb"
            for c in p.get("components", [])
        )
        if not has_fb_alias:
            comp_decls.append("    private FirebaseDBClient fb;")
            comp_inits.append(
                f"        fb = new FirebaseDBClient({json.dumps(firebase_url)}, {str(firebase_db_enabled).lower()});"
            )
        if not any(c.get("type") == "FirebaseAuth" and _safe_id(c.get("name", "")) == "auth" for c in p.get("components", [])):
            comp_decls.append("    private FirebaseAuthClient auth;")
            comp_inits.append(
                f"        auth = new FirebaseAuthClient({json.dumps(firebase.get('api_key', ''))}, {str(firebase_auth_enabled).lower()});"
            )
        if not any(c.get("type") == "FirebaseStorage" and _safe_id(c.get("name", "")) == "storage" for c in p.get("components", [])):
            comp_decls.append("    private FirebaseStorageClient storage;")
            comp_inits.append(
                f"        storage = new FirebaseStorageClient(this, {json.dumps(firebase.get('storage_bucket', ''))}, {str(firebase_storage_enabled).lower()});"
            )
        if not any(c.get("type") == "RequestNetwork" and _safe_id(c.get("name", "")) == "req" for c in p.get("components", [])):
            comp_decls.append("    private RequestNetworkClient req = new RequestNetworkClient();")

        def screen_code(block):
            code = str(block.get("code", ""))
            code = code.replace("Toast.makeText(this,", "Toast.makeText(MainActivity.this,")
            code = code.replace("new Intent(this,", "new Intent(MainActivity.this,")
            for method in ("getWindow()", "getPackageName()", "getClass()", "getSystemService(", "startActivity(", "finish(", "recreate(", "runOnUiThread("):
                code = re.sub(rf"(?<![.\w]){re.escape(method)}", f"MainActivity.this.{method}", code)
            return code.replace("MainActivity.this", f"{class_name}.this")

        on_create_blocks = "\n".join(
            f"        {screen_code(b)}" for b in events.get("onCreate", [])
        ) or "        // Add blocks inside onCreate"

        click_blocks = []
        for ev_key, blk_list in events.items():
            if ev_key.endswith(":onClick") and blk_list:
                wid = _safe_id(ev_key.split(":")[0])
                if wid in seen_ids:
                    body = "\n".join(f"                    {screen_code(b)}" for b in blk_list)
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
                body = "\n".join(f"        {screen_code(b)}" for b in lc_blocks)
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
    public interface RequestNetworkCallback { void onResult(int statusCode, String response); }

    private static class RequestNetworkClient {
        public void get(String address, RequestNetworkCallback callback) { request("GET", address, null, callback); }
        public void post(String address, String jsonBody, RequestNetworkCallback callback) { request("POST", address, jsonBody, callback); }
        private void request(String method, String address, String body, RequestNetworkCallback callback) {
            new Thread(new Runnable() {
                @Override public void run() {
                    HttpURLConnection connection = null;
                    try {
                        connection = (HttpURLConnection) new URL(address).openConnection();
                        connection.setRequestMethod(method);
                        connection.setConnectTimeout(10000);
                        connection.setReadTimeout(15000);
                        if (body != null) {
                            connection.setDoOutput(true);
                            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                            try (java.io.OutputStream output = connection.getOutputStream()) { output.write(body.getBytes("UTF-8")); }
                        }
                        int status = connection.getResponseCode();
                        java.io.InputStream stream = status < 400 ? connection.getInputStream() : connection.getErrorStream();
                        StringBuilder response = new StringBuilder();
                        if (stream != null) try (java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(stream))) {
                            String line; while ((line = reader.readLine()) != null) response.append(line);
                        }
                        if (callback != null) callback.onResult(status, response.toString());
                    } catch (Exception error) {
                        if (callback != null) callback.onResult(-1, error.getMessage() == null ? "Network request failed" : error.getMessage());
                    } finally { if (connection != null) connection.disconnect(); }
                }
            }).start();
        }
    }

    public interface FirebaseValueCallback { void onResult(String value); }
    public interface FirebaseAuthCallback { void onResult(String result); }
    public interface FirebaseStorageCallback { void onResult(String result); }

    private static class FirebaseDBClient {
        private final String baseUrl;
        private final boolean enabled;
        private volatile String idToken;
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
            String result = baseUrl + encoded + ".json";
            return idToken == null || idToken.isEmpty() ? result : result + "?auth=" + Uri.encode(idToken);
        }
        public void setAuthToken(String token) { this.idToken = token; }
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
                        android.util.Log.e("SketchPyFirebase", "Realtime Database request failed.");
                        if (callback != null) callback.onResult("Firebase error: " + error.getMessage());
                    } finally {
                        if (connection != null) connection.disconnect();
                    }
                }
            }).start();
        }
    }

    private static class FirebaseAuthClient {
        private final String apiKey;
        private final boolean enabled;
        private volatile String idToken = "";
        FirebaseAuthClient(String apiKey, boolean enabled) { this.apiKey = apiKey; this.enabled = enabled; }
        public String getIdToken() { return idToken; }
        public void signUp(String email, String password, FirebaseAuthCallback callback) {
            authenticate("accounts:signUp", email, password, callback);
        }
        public void signIn(String email, String password, FirebaseAuthCallback callback) {
            authenticate("accounts:signInWithPassword", email, password, callback);
        }
        public void signOut() { idToken = ""; }
        private void authenticate(String endpoint, String email, String password, FirebaseAuthCallback callback) {
            if (!enabled) { if (callback != null) callback.onResult("Firebase Auth is disabled or not configured."); return; }
            new Thread(new Runnable() {
                @Override public void run() {
                    HttpURLConnection connection = null;
                    try {
                        connection = (HttpURLConnection) new URL("https://identitytoolkit.googleapis.com/v1/" + endpoint + "?key=" + Uri.encode(apiKey)).openConnection();
                        connection.setRequestMethod("POST");
                        connection.setConnectTimeout(10000);
                        connection.setReadTimeout(15000);
                        connection.setDoOutput(true);
                        connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                        org.json.JSONObject payload = new org.json.JSONObject();
                        payload.put("email", email == null ? "" : email);
                        payload.put("password", password == null ? "" : password);
                        payload.put("returnSecureToken", true);
                        try (java.io.OutputStream output = connection.getOutputStream()) { output.write(payload.toString().getBytes("UTF-8")); }
                        int status = connection.getResponseCode();
                        java.io.InputStream stream = status < 400 ? connection.getInputStream() : connection.getErrorStream();
                        StringBuilder response = new StringBuilder();
                        if (stream != null) try (java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(stream))) {
                            String line; while ((line = reader.readLine()) != null) response.append(line);
                        }
                        if (status < 200 || status >= 300) throw new java.io.IOException("HTTP " + status + ": " + response);
                        idToken = new org.json.JSONObject(response.toString()).optString("idToken", "");
                        if (callback != null) callback.onResult("Firebase Auth success");
                    } catch (Exception error) {
                        android.util.Log.e("SketchPyFirebase", "Firebase Auth request failed.");
                        if (callback != null) callback.onResult("Firebase Auth error: " + error.getMessage());
                    } finally { if (connection != null) connection.disconnect(); }
                }
            }).start();
        }
    }

    private static class FirebaseStorageClient {
        private final Activity activity;
        private final String bucket;
        private final boolean enabled;
        FirebaseStorageClient(Activity activity, String bucket, boolean enabled) {
            this.activity = activity; this.bucket = bucket; this.enabled = enabled;
        }
        public void uploadResource(String idToken, String resourceName, String objectPath, FirebaseStorageCallback callback) {
            if (!enabled) { if (callback != null) callback.onResult("Firebase Storage is disabled or not configured."); return; }
            new Thread(new Runnable() {
                @Override public void run() {
                    HttpURLConnection connection = null;
                    try {
                        int resourceId = activity.getResources().getIdentifier(resourceName, "raw", activity.getPackageName());
                        if (resourceId == 0) throw new java.io.IOException("No packaged raw asset named " + resourceName);
                        String url = "https://firebasestorage.googleapis.com/v0/b/" + Uri.encode(bucket) + "/o?uploadType=media&name=" + Uri.encode(objectPath == null ? resourceName : objectPath);
                        connection = (HttpURLConnection) new URL(url).openConnection();
                        connection.setRequestMethod("POST");
                        connection.setConnectTimeout(10000);
                        connection.setReadTimeout(30000);
                        connection.setDoOutput(true);
                        connection.setRequestProperty("Content-Type", "application/octet-stream");
                        if (idToken != null && !idToken.isEmpty()) connection.setRequestProperty("Authorization", "Firebase " + idToken);
                        try (java.io.InputStream input = activity.getResources().openRawResource(resourceId); java.io.OutputStream output = connection.getOutputStream()) {
                            byte[] buffer = new byte[8192]; int count;
                            while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
                        }
                        int status = connection.getResponseCode();
                        java.io.InputStream stream = status < 400 ? connection.getInputStream() : connection.getErrorStream();
                        StringBuilder response = new StringBuilder();
                        if (stream != null) try (java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(stream))) {
                            String line; while ((line = reader.readLine()) != null) response.append(line);
                        }
                        if (status < 200 || status >= 300) throw new java.io.IOException("HTTP " + status + ": " + response);
                        if (callback != null) callback.onResult("Firebase Storage upload successful");
                    } catch (Exception error) {
                        android.util.Log.e("SketchPyFirebase", "Firebase Storage upload failed.");
                        if (callback != null) callback.onResult("Firebase Storage error: " + error.getMessage());
                    } finally { if (connection != null) connection.disconnect(); }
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
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.MediaController;
import android.widget.ProgressBar;
import android.widget.RatingBar;
import android.widget.RadioButton;
import android.widget.SeekBar;
import android.widget.Spinner;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;
import android.widget.VideoView;
import java.net.HttpURLConnection;
import java.net.URL;

public class {class_name} extends Activity {{
{all_decls}

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        setContentView(R.layout.{layout_name});
{all_binds}

        // onCreate Blocks
{on_create_blocks}

        // View Click Listeners
{all_clicks}
    }}

    public void openScreen(Class<? extends Activity> destination) {{
        startActivity(new Intent(this, destination));
    }}

{all_lc}

{firebase_nested_class}
}}
"""

    def generate_manifest(self) -> str:
        p = self.project
        pkg = _safe_pkg(p.get("pkg", "com.sketchpy.demo"))
        ver = escape(p.get("ver", "1.0"))
        selected_permissions = {"android.permission.INTERNET"}
        for permission in p.get("permissions", ["android.permission.VIBRATE"]):
            name = str(permission).strip()
            if re.fullmatch(r"(?:android\.permission\.)?[A-Z][A-Z0-9_]*", name):
                selected_permissions.add(name if "." in name else f"android.permission.{name}")
        for permission in p.get("custom_permissions", []):
            name = str(permission).strip()
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", name):
                selected_permissions.add(name if "." in name else f"android.permission.{name}")
        permission_xml = "\n".join(
            f'    <uses-permission android:name="{escape(permission)}" />'
            for permission in sorted(selected_permissions)
        )
        additional_activities = []
        for entry in p.get("activities", []):
            if not isinstance(entry, dict) or not entry.get("name"):
                continue
            activity_name = _safe_activity_name(entry["name"])
            if activity_name != "MainActivity" and activity_name not in additional_activities:
                additional_activities.append(activity_name)
        activity_xml = "\n".join(
            f'        <activity android:name=".{name}" android:exported="false" />'
            for name in additional_activities
        )
        return f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg}"
    android:versionCode="1"
    android:versionName="{ver}">

{permission_xml}

        <application
            android:label="@string/app_name"
            android:icon="@drawable/app_icon"
            android:theme="@android:style/Theme.Material.NoActionBar">
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
{activity_xml}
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
        res_drawable = os.path.join(proj_dir, "res", "drawable-nodpi")
        java_pkg_dir = os.path.join(proj_dir, "java", *pkg.split("."))
        build_assets_dir = os.path.join(proj_dir, "build_assets")
        for d in (res_layout, res_values, res_drawable, build_assets_dir, java_pkg_dir):
            os.makedirs(d, exist_ok=True)

        for old_icon in os.listdir(res_drawable):
            if old_icon.startswith("app_icon."):
                os.remove(os.path.join(res_drawable, old_icon))
        icon_asset = p.get("icon_asset")
        icon_extension = os.path.splitext(icon_asset or "")[1].lower()
        if icon_asset in self.project_assets() and icon_extension in {".png", ".jpg", ".jpeg", ".webp"}:
            shutil.copyfile(
                self._find_project_asset(icon_asset),
                os.path.join(res_drawable, "app_icon" + icon_extension),
            )
        else:
            icon_asset = None
            vector_icon = '''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="48dp" android:height="48dp" android:viewportWidth="48" android:viewportHeight="48">
    <path android:fillColor="#2563EB" android:pathData="M0,0h48v48h-48z" />
    <path android:fillColor="#FFFFFF" android:pathData="M11,10h14c8,0 12,4 12,11s-4,11 -12,11h-6v7h-8zM19,17v8h6c3,0 4,-1 4,-4s-1,-4 -4,-4z" />
</vector>
'''
            with open(os.path.join(res_drawable, "app_icon.xml"), "w", encoding="utf-8") as handle:
                handle.write(vector_icon)
        icon_pack = {
            "format": "sketchpy.iconpack.v1",
            "android_resource": "@drawable/app_icon",
            "source_asset": icon_asset,
            "adaptive_icon": False,
        }
        with open(os.path.join(build_assets_dir, "icon.pack"), "w", encoding="utf-8") as handle:
            json.dump(icon_pack, handle, ensure_ascii=False, indent=2)

        raw_dir = os.path.join(proj_dir, "res", "raw")
        if os.path.isdir(raw_dir):
            shutil.rmtree(raw_dir)
        os.makedirs(raw_dir, exist_ok=True)
        for asset_name in self.project_assets():
            source = self._find_project_asset(asset_name)
            extension = os.path.splitext(asset_name)[1].lower()
            resource_file = f"{_safe_resource_name(asset_name)}{extension}"
            shutil.copyfile(source, os.path.join(raw_dir, resource_file))

        # All-Tool/lib is an editable shared dependency drop-in. The Kotlin
        # compiler consumes project/libs for both ECJ and D8, so sync it here.
        self.sync_shared_libraries()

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
            f.write(self.generate_xml("MainActivity"))
        with open(os.path.join(java_pkg_dir, "MainActivity.java"), "w", encoding="utf-8") as f:
            f.write(self.generate_java("MainActivity"))

        for activity_name in self.activity_names():
            if activity_name == "MainActivity":
                continue
            class_name = _safe_activity_name(activity_name)
            layout_name = _activity_layout_name(class_name)
            with open(os.path.join(res_layout, f"{layout_name}.xml"), "w", encoding="utf-8") as f:
                f.write(self.generate_xml(class_name))
            with open(os.path.join(java_pkg_dir, f"{class_name}.java"), "w", encoding="utf-8") as f:
                f.write(self.generate_java(class_name))

        firebase = p.get("firebase", {})
        database_url = (firebase.get("database_url") or "").strip()
        firebase_ready = bool(
            firebase.get("enabled")
            and firebase.get("google_app_id")
            and firebase.get("api_key")
            and firebase.get("package_name") == pkg
        )
        if firebase_ready:
            values = {
                "google_app_id": firebase.get("google_app_id", ""),
                "google_api_key": firebase.get("api_key", ""),
                "project_id": firebase.get("project_id", ""),
                "gcm_defaultSenderId": firebase.get("project_number", ""),
                "google_storage_bucket": firebase.get("storage_bucket", ""),
            }
            if is_firebase_database_url(database_url):
                values["firebase_database_url"] = database_url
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

            sanitized_config = {
                "project_info": {
                    "project_id": values["project_id"],
                    "project_number": values["gcm_defaultSenderId"],
                    "firebase_url": database_url if is_firebase_database_url(database_url) else "",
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
