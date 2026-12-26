import 'dart:convert';
import 'package:hive_flutter/hive_flutter.dart';

import '../models/app_settings.dart';
import '../models/character_state.dart';
import '../models/world_history.dart';

/// Handles all local persistence. THREE separate boxes on purpose:
///
/// - `run_box`      -> the active CharacterState. Overwritten on save,
///                     CLEARED when a new run starts after death.
/// - `world_box`    -> the permanent WorldHistory. Only ever appended to
///                     during normal play - only clearable via an
///                     explicit Settings > Reset World action.
/// - `settings_box` -> AppSettings (text size, theme, etc). PROBLEM this
///                     separation solves: the Settings screen's "Reset
///                     World" button needs to wipe `world_box` without
///                     touching the player's text-size/theme choice -
///                     one box per box means one clear() call can never
///                     accidentally take out data it shouldn't.
class SaveManager {
  static const _runBoxName = 'run_box';
  static const _worldBoxName = 'world_box';
  static const _settingsBoxName = 'settings_box';
  static const _runKey = 'current_run';
  static const _worldKey = 'world_history';
  static const _settingsKey = 'app_settings';

  static Future<void> init() async {
    await Hive.initFlutter();
    await Hive.openBox<String>(_runBoxName);
    await Hive.openBox<String>(_worldBoxName);
    await Hive.openBox<String>(_settingsBoxName);
  }

  /// Every save keeps the one before it. A phone that dies in the middle of
  /// writing used to leave a file that failed to load at every launch, and
  /// with it a game that could not be opened again.
  static Future<void> _put(String boxName, String key, Object? json) async {
    final box = Hive.box<String>(boxName);
    final old = box.get(key);
    final now = jsonEncode(json);
    if (now == old) return;
    if (old != null && _read(old, (m) => m) != null) {
      await box.put('$key.before', old);
    }
    await box.put(key, now);
  }

  static T? _read<T>(String? raw, T Function(Map<String, dynamic>) build) {
    if (raw == null) return null;
    try {
      return build(jsonDecode(raw) as Map<String, dynamic>);
    } catch (_) {
      return null;
    }
  }

  /// The save, or the one before it if this one cannot be read.
  static T? _get<T>(
      String boxName, String key, T Function(Map<String, dynamic>) build) {
    final box = Hive.box<String>(boxName);
    return _read(box.get(key), build) ?? _read(box.get('$key.before'), build);
  }

  static Future<void> _clear(String boxName, String key) =>
      Hive.box<String>(boxName).deleteAll([key, '$key.before']);

  // ---- Current run ----

  static Future<void> saveRun(CharacterState state) async {
    await _put(_runBoxName, _runKey, state.toJson());
  }

  static CharacterState? loadRun() =>
      _get(_runBoxName, _runKey, CharacterState.fromJson);

  static Future<void> clearRun() async {
    await _clear(_runBoxName, _runKey);
  }

  // ---- World history (permanent legacy save) ----

  static Future<void> saveWorld(WorldHistory world) async {
    await _put(_worldBoxName, _worldKey, world.toJson());
  }

  static WorldHistory loadWorld() =>
      _get(_worldBoxName, _worldKey, WorldHistory.fromJson) ?? WorldHistory();

  /// Only ever called from the Settings screen's explicit "Reset World"
  /// action (with a confirmation dialog in front of it) - this is the
  /// one place the permanent legacy save is allowed to be wiped.
  static Future<void> clearWorld() async {
    await _clear(_worldBoxName, _worldKey);
  }

  // ---- Settings ----

  static Future<void> saveSettings(AppSettings settings) async {
    await _put(_settingsBoxName, _settingsKey, settings.toJson());
  }

  static AppSettings loadSettings() =>
      _get(_settingsBoxName, _settingsKey, AppSettings.fromJson) ??
      AppSettings();
}
