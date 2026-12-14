import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'compiler_service.dart';

class Extension extends FletExtension {
  @override
  void ensureInitialized() {}

  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "apk_compiler":
        return CompilerService(control: control);
      default:
        return null;
    }
  }

  @override
  Widget? createWidget(Key? key, Control control) => null;
}
