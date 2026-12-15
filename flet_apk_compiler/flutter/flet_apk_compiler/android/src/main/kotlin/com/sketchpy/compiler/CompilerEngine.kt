package com.sketchpy.compiler

import android.content.Context
import com.android.apksig.ApkSigner
import com.android.tools.r8.D8
import com.android.tools.r8.D8Command
import com.android.tools.r8.OutputMode
import org.eclipse.jdt.internal.compiler.batch.Main as EcjMain
import java.io.BufferedOutputStream
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.io.PrintWriter
import java.io.StringWriter
import java.nio.file.Path
import java.security.KeyStore
import java.security.PrivateKey
import java.security.cert.X509Certificate
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import java.util.zip.ZipOutputStream

class CompilerEngine(
    private val context: Context,
    private val onLog: (String) -> Unit
) {
    private val nativeLibDir = context.applicationInfo.nativeLibraryDir
    private val sdkDir = File(context.filesDir, "sketchpy_sdk").apply { mkdirs() }

    private fun ensureAsset(assetName: String): File {
        val outFile = File(sdkDir, assetName)
        if (!outFile.exists() || outFile.length() == 0L) {
            onLog("[SDK] Extracting $assetName (first run only)...")
            context.assets.open(assetName).use { input ->
                FileOutputStream(outFile).use { output -> input.copyTo(output) }
            }
        }
        return outFile
    }

    private fun runBinary(cmd: List<String>, stageName: String) {
        val pb = ProcessBuilder(cmd).redirectErrorStream(true)
        val proc = pb.start()
        val outputLines = ArrayDeque<String>()
        proc.inputStream.bufferedReader().useLines { lines ->
            lines.forEach { line ->
                if (line.isNotBlank()) {
                    onLog("  $line")
                    outputLines.addLast(line)
                    if (outputLines.size > 80) outputLines.removeFirst()
                }
            }
        }
        val code = proc.waitFor()
        if (code != 0) {
            throw RuntimeException("$stageName failed (exit code $code)\n${outputLines.joinToString("\n")}")
        }
    }

    fun buildApk(projectDirPath: String, minSdk: Int, targetSdk: Int): File {
        val safeMinSdk = minSdk.coerceIn(21, 35)
        val safeTargetSdk = targetSdk.coerceIn(safeMinSdk, 35)

        val projectDir = File(projectDirPath)
        if (!projectDir.exists()) {
            throw RuntimeException("Project directory not found: $projectDirPath")
        }

        val buildDir = File(projectDir, "build").apply {
            deleteRecursively()
            mkdirs()
        }
        val genDir = File(buildDir, "gen").apply { mkdirs() }
        val classesDir = File(buildDir, "classes").apply { mkdirs() }
        val dexDir = File(buildDir, "dex").apply { mkdirs() }

        val androidJar = ensureAsset("android.jar")
        val keystoreFile = ensureAsset("debug.p12")

        val aapt2 = File(nativeLibDir, "libaapt2.so")
        val zipalign = File(nativeLibDir, "libzipalign.so")
        if (!aapt2.isFile || !aapt2.canExecute()) {
            throw RuntimeException("Offline AAPT2 tool is missing or not executable: ${aapt2.absolutePath}")
        }
        if (!zipalign.isFile || !zipalign.canExecute()) {
            throw RuntimeException("Offline zipalign tool is missing or not executable: ${zipalign.absolutePath}")
        }
        if (!androidJar.isFile || androidJar.length() == 0L) {
            throw RuntimeException("Bundled Android platform android.jar is missing or empty")
        }
        if (!keystoreFile.isFile || keystoreFile.length() == 0L) {
            throw RuntimeException("Bundled APK signing keystore is missing or empty")
        }
        val resDir = File(projectDir, "res")
        val manifestFile = File(projectDir, "AndroidManifest.xml")
        val compiledResZip = File(buildDir, "compiled_res.zip")
        val resourcesAp = File(buildDir, "resources.ap_")
        if (!resDir.isDirectory || !manifestFile.isFile) {
            throw RuntimeException("Android workspace is incomplete: res/ or AndroidManifest.xml is missing")
        }

        // STAGE 1: AAPT2 Compile
        onLog("[1/6] AAPT2 compiling XML & resources...")
        runBinary(
            listOf(
                aapt2.absolutePath,
                "compile",
                "--dir", resDir.absolutePath,
                "-o", compiledResZip.absolutePath
            ),
            "AAPT2 compile"
        )

        // STAGE 2: AAPT2 Link
        onLog("[2/6] AAPT2 linking manifest & generating R.java...")
        runBinary(
            listOf(
                aapt2.absolutePath,
                "link",
                "-I", androidJar.absolutePath,
                "--manifest", manifestFile.absolutePath,
                "--java", genDir.absolutePath,
                "--min-sdk-version", safeMinSdk.toString(),
                "--target-sdk-version", safeTargetSdk.toString(),
                "--auto-add-overlay",
                "-o", resourcesAp.absolutePath,
                compiledResZip.absolutePath
            ),
            "AAPT2 link"
        )

        // STAGE 3: ECJ Java Compilation
        onLog("[3/6] ECJ 3.18.0 compiling Java sources...")
        val javaFiles = mutableListOf<String>()
        File(projectDir, "java").walkTopDown()
            .filter { it.isFile && it.extension == "java" }
            .forEach { javaFiles.add(it.absolutePath) }
        genDir.walkTopDown()
            .filter { it.isFile && it.extension == "java" }
            .forEach { javaFiles.add(it.absolutePath) }

        val libsDir = File(projectDir, "libs")
        val dependencyJars = libsDir.listFiles()
            ?.filter { it.isFile && it.extension.equals("jar", ignoreCase = true) }
            ?.sortedBy { it.name }
            ?: emptyList()
        if (dependencyJars.isNotEmpty()) {
            onLog("[DEPENDENCIES] ${dependencyJars.size} imported JAR file(s) on ECJ/D8 classpaths; AAR/transitive resolution is not supported.")
        }

        if (javaFiles.isEmpty()) {
            throw RuntimeException("No .java source files found in workspace")
        }

        val ecjArgs = mutableListOf(
            "-1.8",
            "-nowarn",
            "-proc:none",
            "-bootclasspath", androidJar.absolutePath,
        )
        if (dependencyJars.isNotEmpty()) {
            ecjArgs.add("-classpath")
            ecjArgs.add(dependencyJars.joinToString(File.pathSeparator) { it.absolutePath })
        }
        ecjArgs.addAll(listOf("-d", classesDir.absolutePath))
        ecjArgs.addAll(javaFiles)

        val outWriter = StringWriter()
        val errWriter = StringWriter()
        val compiledOk = EcjMain.compile(
            ecjArgs.toTypedArray(),
            PrintWriter(outWriter),
            PrintWriter(errWriter),
            null
        )
        if (outWriter.toString().isNotBlank()) {
            onLog(outWriter.toString().trim())
        }
        if (!compiledOk) {
            throw RuntimeException("ECJ compilation failed:\n$errWriter")
        }

        // STAGE 4: D8 Dexing
        onLog("[4/6] D8 converting .class bytecode to classes.dex...")
        val classPaths: List<Path> = classesDir.walkTopDown()
            .filter { it.isFile && it.extension == "class" }
            .map { it.toPath() }
            .toList()

        if (classPaths.isEmpty()) {
            throw RuntimeException("No .class files produced by ECJ")
        }

        val programFiles = classPaths + dependencyJars.map { it.toPath() }
        val d8Command = D8Command.builder()
            .addProgramFiles(programFiles)
            .addLibraryFiles(androidJar.toPath())
            .setMinApiLevel(safeMinSdk)
            .setOutput(dexDir.toPath(), OutputMode.DexIndexed)
            .build()
        try {
            D8.run(d8Command)
        } catch (error: Exception) {
            val causeMessages = mutableListOf<String>()
            var cause: Throwable? = error
            while (cause != null && causeMessages.size < 6) {
                causeMessages.add("${cause.javaClass.simpleName}: ${cause.message ?: "no detail"}")
                cause = cause.cause
            }
            val causes = causeMessages.joinToString(" <- ")
            onLog("[D8 ERROR] Dexing failed. Cause chain: $causes")
            throw RuntimeException("D8 dexing failed. $causes", error)
        }

        // STAGE 5: Package APK & 4-Byte ZipAlign
        onLog("[5/6] Packaging APK & running libzipalign.so...")
        val unsignedApk = File(buildDir, "app-unsigned.apk")
        mergeApk(resourcesAp, dexDir, File(projectDir, "build_assets"), unsignedApk)

        val alignedApk = File(buildDir, "app-aligned.apk")
        runBinary(
            listOf(
                zipalign.absolutePath,
                "-p", "-f", "4",
                unsignedApk.absolutePath,
                alignedApk.absolutePath
            ),
            "ZipAlign"
        )

        // STAGE 6: Google ApkSig v1 + v2 + v3 Signing
        onLog("[6/6] Signing APK with Google ApkSig (v1/v2/v3)...")
        val signedApk = File(buildDir, "app-signed.apk")
        signApk(alignedApk, signedApk, keystoreFile)

        onLog("APK Ready: ${signedApk.absolutePath}")
        return signedApk
    }

    private fun mergeApk(resourcesAp: File, dexDir: File, buildAssetsDir: File, outputApk: File) {
        ZipOutputStream(BufferedOutputStream(FileOutputStream(outputApk))).use { zos ->
            ZipFile(resourcesAp).use { zf ->
                val entries = zf.entries()
                while (entries.hasMoreElements()) {
                    val entry = entries.nextElement()
                    if (entry.isDirectory) continue
                    val newEntry = ZipEntry(entry.name)
                    if (entry.method == ZipEntry.STORED) {
                        newEntry.method = ZipEntry.STORED
                        newEntry.size = entry.size
                        newEntry.compressedSize = entry.compressedSize
                        newEntry.crc = entry.crc
                    }
                    zos.putNextEntry(newEntry)
                    zf.getInputStream(entry).use { it.copyTo(zos) }
                    zos.closeEntry()
                }
            }

            dexDir.listFiles { f -> f.isFile && f.extension == "dex" }?.forEach { dexFile ->
                zos.putNextEntry(ZipEntry(dexFile.name))
                FileInputStream(dexFile).use { it.copyTo(zos) }
                zos.closeEntry()
            }

            if (buildAssetsDir.isDirectory) {
                buildAssetsDir.walkTopDown()
                    .filter { it.isFile }
                    .forEach { assetFile ->
                        val relative = assetFile.relativeTo(buildAssetsDir).invariantSeparatorsPath
                        zos.putNextEntry(ZipEntry("assets/$relative"))
                        FileInputStream(assetFile).use { it.copyTo(zos) }
                        zos.closeEntry()
                    }
            }
        }
    }

    private fun signApk(inputApk: File, outputApk: File, keystoreFile: File) {
        val ks = KeyStore.getInstance("PKCS12")
        FileInputStream(keystoreFile).use { ks.load(it, "android".toCharArray()) }
        val privateKey = ks.getKey("sketchpy", "android".toCharArray()) as PrivateKey
        val certs = ks.getCertificateChain("sketchpy").map { it as X509Certificate }

        val signerConfig = ApkSigner.SignerConfig.Builder("sketchpy", privateKey, certs).build()
        ApkSigner.Builder(listOf(signerConfig))
            .setInputApk(inputApk)
            .setOutputApk(outputApk)
            .setV1SigningEnabled(true)
            .setV2SigningEnabled(true)
            .setV3SigningEnabled(true)
            .build()
            .sign()
    }
}
