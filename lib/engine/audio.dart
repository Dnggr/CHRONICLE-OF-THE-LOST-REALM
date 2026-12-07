import 'dart:async';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';

/// Music tracks in assets/audio/music, made by tool/make_audio.py.
enum Track { menu, road, hearth, dread, battle }

/// Sound effects in assets/audio/sfx, made by tool/make_audio.py.
enum Sfx {
  tap,
  choice,
  page,
  success,
  fail,
  coin,
  coinLoss,
  repUp,
  repDown,
  item,
  heart,
  swing,
  hit,
  crit,
  clang,
  miss,
  hurt,
  heavy,
  guard,
  flee,
  victory,
  defeat,
  toll,
  arc,
}

/// The game's sound: one looping music player and a small pool for
/// effects, so a hit and a clang can overlap. Silent until [init] runs,
/// which only main() does, so tests never touch an audio plugin.
class Audio {
  static bool _enabled = false;
  static final _music = AudioPlayer(playerId: 'music');
  static final _pool = <AudioPlayer>[];
  static int _next = 0;
  static Track? _track;
  static bool _musicStarted = false;
  static double _musicVolume = 0.55;
  static double _sfxVolume = 0.8;

  static Future<void> init({
    required double musicVolume,
    required double sfxVolume,
  }) async {
    _musicVolume = musicVolume;
    _sfxVolume = sfxVolume;
    try {
      await _music.setReleaseMode(ReleaseMode.loop);
      for (var i = 0; i < 5; i++) {
        final p = AudioPlayer();
        await p.setReleaseMode(ReleaseMode.stop);
        _pool.add(p);
      }
      _enabled = true;
    } catch (e) {
      debugPrint('Audio unavailable: $e');
    }
  }

  static String _file(Sfx s) => switch (s) {
        Sfx.coinLoss => 'coin_loss',
        Sfx.repUp => 'rep_up',
        Sfx.repDown => 'rep_down',
        _ => s.name,
      };

  /// Plays [track] on a loop; asking for the one already playing does
  /// nothing, so callers can ask on every rebuild.
  static void music(Track? track) {
    if (!_enabled || (track == _track && _musicStarted)) return;
    _track = track;
    _startMusic();
  }

  static Future<void> _startMusic() async {
    try {
      await _music.stop();
      final track = _track;
      if (track == null || _musicVolume == 0) return;
      await _music.play(AssetSource('audio/music/${track.name}.ogg'),
          volume: _musicVolume);
      _musicStarted = true;
    } catch (_) {
      // A browser will not start sound before the first touch; the next
      // effect (always from a touch) tries again.
      _musicStarted = false;
    }
  }

  static void play(Sfx sfx, {double volume = 1}) {
    if (!_enabled) return;
    if (!_musicStarted && _track != null) unawaited(_startMusic());
    if (_sfxVolume == 0) return;
    final p = _pool[_next++ % _pool.length];
    unawaited(p
        .play(AssetSource('audio/sfx/${_file(sfx)}.wav'),
            volume: (_sfxVolume * volume).clamp(0.0, 1.0))
        .catchError((_) {}));
  }

  /// Plays [sfx] after [delay]; used to land a sound on an animation beat.
  static void later(Duration delay, Sfx sfx, {double volume = 1}) {
    if (!_enabled) return;
    Timer(delay, () => play(sfx, volume: volume));
  }

  static void setMusicVolume(double v) {
    _musicVolume = v;
    if (!_enabled) return;
    if (v == 0) {
      unawaited(_music.stop().catchError((_) {}));
      _musicStarted = false;
    } else if (!_musicStarted) {
      unawaited(_startMusic());
    } else {
      unawaited(_music.setVolume(v).catchError((_) {}));
    }
  }

  static void setSfxVolume(double v) => _sfxVolume = v;
}
