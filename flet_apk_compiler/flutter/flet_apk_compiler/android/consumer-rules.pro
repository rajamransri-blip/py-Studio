# Optional desktop-JDK APIs referenced by ECJ/R8 are not present on Android.
# ECJ runs with -proc:none; these annotation-processing APIs are not used.
-dontwarn javax.annotation.processing.**
-dontwarn javax.lang.model.**
-dontwarn javax.tools.**
-dontwarn javax.xml.stream.**
