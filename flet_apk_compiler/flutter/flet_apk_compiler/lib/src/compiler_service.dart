import 'dart:async';
import 'package:flet/flet.dart';
import 'package:flutter/services.dart';

class CompilerService extends FletService {
  static const MethodChannel _channel =
      MethodChannel('com.sketchpy.compiler/methods');
  static const EventChannel _logChannel =
      EventChannel('com.sketchpy.compiler/logs');

  StreamSubscription? _logSub;

  CompilerService({required super.control});

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_onInvokeMethod);
    _logSub = _logChannel.receiveBroadcastStream().listen(
      (dynamic event) {
        control.triggerEvent("log", event.toString());
      },
      onError: (dynamic err) {
        control.triggerEvent("error", err.toString());
      },
    );
  }

  Future<dynamic> _onInvokeMethod(String name, dynamic args) async {
    try {
      if (name == "request_permission") {
        return await _channel.invokeMethod<bool>(
          'requestPermission',
          {'permType': args['perm_type'] ?? 'storage'},
        );
      } else if (name == "check_permission") {
        return await _channel.invokeMethod<bool>(
          'checkPermission',
          {'permType': args['perm_type'] ?? 'storage'},
        );
      } else if (name == "build_apk") {
        final String? apkPath = await _channel.invokeMethod<String>(
          'buildApk',
          {
            'projectDir': args['project_dir'],
            'minSdk': args['min_sdk'] ?? 24,
            'targetSdk': args['target_sdk'] ?? 35,
          },
        );
        if (apkPath != null) {
          control.triggerEvent("complete", apkPath);
        }
        return apkPath;
      } else if (name == "install_apk") {
        return await _channel.invokeMethod<bool>(
          'installApk',
          {'apkPath': args['apk_path']},
        );
      }
    } on PlatformException catch (e) {
      final msg = "${e.code}: ${e.message}";
      control.triggerEvent("error", msg);
      return null;
    } catch (e) {
      control.triggerEvent("error", e.toString());
      return null;
    }
    return null;
  }

  @override
  void dispose() {
    _logSub?.cancel();
    control.removeInvokeMethodListener(_onInvokeMethod);
    super.dispose();
  }
}
