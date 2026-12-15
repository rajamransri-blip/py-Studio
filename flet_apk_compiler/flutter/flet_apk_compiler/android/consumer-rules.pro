# Optional desktop-JDK APIs referenced by ECJ/R8 are not present on Android.
# ECJ runs with -proc:none; these annotation-processing APIs are not used.
-dontwarn javax.annotation.processing.**
-dontwarn javax.lang.model.**
-dontwarn javax.tools.**
-dontwarn javax.xml.stream.**

# D8 discovers these classes by their string names in ThreadingModule.Loader.
# Keep the constructors and methods despite the reflective-only reference.
-keep class com.android.tools.r8.threading.ThreadingModule { *; }
-keep class com.android.tools.r8.threading.ThreadingModuleProvider { *; }
-keep class com.android.tools.r8.threading.providers.blocking.ThreadingModuleBlockingProvider { *; }
-keep class com.android.tools.r8.threading.providers.singlethreaded.ThreadingModuleSingleThreadedProvider { *; }
