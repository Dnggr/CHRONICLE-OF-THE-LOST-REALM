import 'dart:async';
import 'dart:math';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/widgets.dart';

/// Music tracks in assets/audio/music, made by tool/make_audio.py.
enum Track {
  menu,
  road,
  hearth,
  dread,
  battle,
  boss,
  elegy,
  court,
  love,
  unrest,
  war,
  faith,
  plague,
  hills,
  sea,
  wander,
  door,
  hunt;

  /// Fights do not stop for breath.
  bool get fight => this == battle || this == boss || this == hunt;
}

/// The air of a place: quiet loops in assets/audio/ambience, under the
/// music.
enum Air {
  wind,
  birds,
  forest,
  rain,
  fire,
  tavern,
  night,
  camp,
  coast,
  river,
  marsh,
  town,
  hall,
  stone,
  cave,
  barn,
  war,
  // The far side of the door.
  void_;

  String get stem => this == void_ ? 'void' : name;
}

/// Sound effects in assets/audio/sfx, made by tool/make_audio.py. Those
/// heard often have several [takes] so no two in a row are the same.
enum Sfx {
  tap(3),
  choice(2),
  page(3),
  success,
  fail,
  dice(2),
  coin(2),
  coinLoss,
  repUp,
  repDown,
  item,
  heart,
  arc,
  toll,
  heal,
  heartbeat,
  // Things moving through air.
  swingBlade(3),
  swingLight(3),
  swingHeavy(3),
  bowDraw,
  bowLoose(2),
  wand(2),
  // What they land on.
  hitBlade(4),
  hitBlunt(4),
  hitPierce(3),
  hitMagic(2),
  hitClaw(3),
  crit(2),
  heavy(2),
  clang(4),
  parry(3),
  block(3),
  bleed,
  burn,
  // Bodies.
  step(4),
  fall(2),
  drawSteel,
  guard(2),
  focus,
  stagger,
  flee,
  // Throats: a man, a woman, an enemy, a beast, the Legion.
  mAttack(3),
  mHurt(3),
  mDie,
  fAttack(3),
  fHurt(3),
  fDie,
  foeAttack(3),
  foeHurt(3),
  foeDie,
  beastGrowl(2),
  beastBite(2),
  beastHurt(2),
  beastDie,
  wraithAttack(2),
  wraithHurt(2),
  wraithDie,
  dragonRoar,
  dragonHurt(2),
  dragonDie,
  dragonBreath,
  // The origins' arts.
  artReady,
  artStrike,
  artDrain,
  artFire,
  artRoar,
  artCommand,
  artStone,
  artFlurry,
  artDirt,
  victory,
  defeat,
  // What the page says is heard (assets/audio/cues.json).
  cueBell,
  cueFelt,
  cueKnock,
  cueLatch,
  cueDoor,
  cueThunder,
  cueHooves,
  cueCrow,
  cueWhistle,
  cueDrum,
  cueEgg,
  cueBreath;

  final int takes;
  const Sfx([this.takes = 1]);

  String get stem =>
      name.replaceAllMapped(RegExp('[A-Z]'), (m) => '_${m[0]!.toLowerCase()}');

  /// Path under assets/, for take 1..[takes].
  String file(int take) => 'audio/sfx/${stem}_$take.ogg';
}

/// The game's sound: two music players that cross-fade, one ambience
/// loop, and every effect preloaded so a blow is heard on its frame.
/// Silent until [init] runs, which only main() does, so tests never
/// touch an audio plugin.
class Audio with WidgetsBindingObserver {
  Audio._();
  static final _self = Audio._();

  static bool _enabled = false;
  static bool _paused = false;
  static double _musicVolume = 0.55;
  static double _sfxVolume = 0.8;
  static final _random = Random();

  static final _music = _Loop('music');
  static final _air = _Loop('air');

  /// One player per take, kept ready.
  static final _ready = <String, Future<AudioPlayer>>{};
  static final _lastTake = <Sfx, int>{};

  static Future<void> init({
    required double musicVolume,
    required double sfxVolume,
  }) async {
    _musicVolume = musicVolume;
    _sfxVolume = sfxVolume;
    try {
      // Without this every player asks the phone for the audio focus, and
      // each effect took it from the music, which stopped.
      await AudioPlayer.global.setAudioContext(AudioContextConfig(
        focus: AudioContextConfigFocus.mixWithOthers,
      ).build());
      _music.level = _musicVolume;
      _air.level = _airLevel;
      _enabled = true;
      WidgetsBinding.instance.addObserver(_self);
      // Buttons first; a fight's sounds load when the first page is up.
      unawaited(warmUp(const [Sfx.tap, Sfx.choice, Sfx.page]));
      Timer(const Duration(seconds: 2), () => warmUp(Sfx.values));
    } catch (e) {
      debugPrint('Audio unavailable: $e');
    }
  }

  static double get _airLevel => _sfxVolume * 0.75;

  static Future<void> warmUp(Iterable<Sfx> sounds) async {
    if (!_enabled) return;
    for (final s in sounds) {
      for (var take = 1; take <= s.takes; take++) {
        try {
          await _player(s.file(take));
        } catch (_) {}
      }
    }
  }

  static Future<AudioPlayer> _player(String file) => _ready[file] ??= () async {
        final p = AudioPlayer(playerId: file);
        // SoundPool on Android: decoded once, started in milliseconds.
        await p.setPlayerMode(PlayerMode.lowLatency);
        await p.setReleaseMode(ReleaseMode.stop);
        await p.setSource(AssetSource(file));
        return p;
      }();

  /// The game must not play on in a pocket or over a phone call.
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    final away = state != AppLifecycleState.resumed;
    if (away == _paused) return;
    _paused = away;
    _music.hold(away);
    _air.hold(away);
  }

  /// Plays [track] on a loop, fading from whatever was on; asking for the
  /// one already playing does nothing, so callers can ask on every
  /// rebuild.
  static void music(Track? track, {Duration? fade}) {
    if (!_enabled) return;
    _music.play(
        track == null ? null : 'audio/music/${track.name}.ogg',
        fade ??
            // A fight breaks in; everything else drifts.
            ((track?.fight ?? false)
                ? const Duration(milliseconds: 350)
                : const Duration(milliseconds: 1400)),
        rests: !(track?.fight ?? true));
  }

  static void ambience(Air? air) {
    if (!_enabled) return;
    _air.play(air == null ? null : 'audio/ambience/${air.stem}.ogg',
        const Duration(milliseconds: 1800));
  }

  /// Drops the music under a big sound and lets it back.
  static void duck([Duration time = const Duration(milliseconds: 1600)]) {
    if (_enabled) _music.duck(time);
  }

  /// Everything stops: the music, the wind, the room. For the places in
  /// the story where something has been taken and the world holds its
  /// breath.
  static void hush([Duration time = const Duration(milliseconds: 3200)]) {
    if (!_enabled) return;
    _music.duck(time, to: 0, back: 0.012);
    _air.duck(time, to: 0, back: 0.02);
  }

  /// [pan] is -1 (left) to 1 (right). [pitch] scales the speed; a little
  /// random drift is always added to the sounds with several takes.
  static void play(Sfx sfx,
      {double volume = 1, double pan = 0, double? pitch}) {
    if (!_enabled || _paused) return;
    // A browser will not start sound before the first touch; an effect
    // (always from a touch) tries the loops again.
    _music.nudge();
    _air.nudge();
    if (_sfxVolume == 0) return;
    var take = 1;
    if (sfx.takes > 1) {
      final last = _lastTake[sfx] ?? 0;
      take = 1 + _random.nextInt(sfx.takes - (last == 0 ? 0 : 1));
      if (last != 0 && take >= last) take++;
      _lastTake[sfx] = take;
    }
    final drift = sfx.takes > 1 ? 0.95 + _random.nextDouble() * 0.1 : 1.0;
    unawaited(_fire(sfx.file(take), (_sfxVolume * volume).clamp(0.0, 1.0),
        pan.clamp(-1.0, 1.0), (pitch ?? 1) * drift));
  }

  static Future<void> _fire(
      String file, double volume, double pan, double rate) async {
    try {
      final p = await _player(file);
      await p.stop();
      await p.setVolume(volume);
      await p.setPlaybackRate(rate);
      // SoundPool only takes a balance once the stream exists.
      final started = p.resume();
      if (pan != 0) await p.setBalance(pan);
      await started;
    } catch (_) {
      _ready.remove(file);
    }
  }

  /// Plays [sfx] after [delay]; used to land a sound on an animation beat.
  static void later(Duration delay, Sfx sfx,
      {double volume = 1, double pan = 0, double? pitch}) {
    if (!_enabled) return;
    Timer(delay, () => play(sfx, volume: volume, pan: pan, pitch: pitch));
  }

  static void setMusicVolume(double v) {
    _musicVolume = v;
    _music.setLevel(v);
  }

  static void setSfxVolume(double v) {
    _sfxVolume = v;
    _air.setLevel(_airLevel);
  }
}

/// A looping channel on two players: the new loop fades in on one while
/// the old one fades out on the other.
class _Loop {
  final String name;
  _Loop(this.name);

  late final _players = [
    AudioPlayer(playerId: '$name-a'),
    AudioPlayer(playerId: '$name-b'),
  ];

  /// How loud each player is right now, 0..1 of [level].
  final _gain = [0.0, 0.0];
  int _live = 0;
  double level = 0.5;
  double _duck = 1;
  String? _file;
  bool _started = false;
  bool _starting = false;
  bool _held = false;
  int _turn = 0;

  /// A tune that never stops is a tune nobody hears. After a few minutes
  /// it goes, the place is left to itself for a while, and it comes back.
  static const _playFor = Duration(seconds: 200);
  static const _restFor = Duration(seconds: 40);
  double _rest = 1;
  Timer? _rester;
  Timer? _fader;
  Timer? _ducker;

  void play(String? file, Duration fade, {bool rests = false}) {
    if (file == _file) return;
    _file = file;
    _rester?.cancel();
    _rest = 1;
    if (rests && file != null) _rester = Timer(_playFor, () => _breathe(0));
    _turn++;
    if (level == 0 && file != null) {
      _started = false;
      return;
    }
    unawaited(_change(fade));
  }

  Future<void> _change(Duration fade) async {
    final file = _file;
    final turn = _turn;
    _starting = true;
    try {
      final next = 1 - _live;
      if (file != null) {
        final p = _players[next];
        await p.stop();
        await p.setReleaseMode(ReleaseMode.loop);
        _gain[next] = 0;
        await p.setVolume(0);
        await p.setSource(AssetSource(file));
        if (turn != _turn) return;
        if (!_held) await p.resume();
        _started = true;
      } else {
        _started = false;
      }
      if (turn != _turn) return;
      _live = next;
      _fade(fade);
    } catch (_) {
      _started = false;
    } finally {
      if (turn == _turn) _starting = false;
    }
  }

  void _fade(Duration time) {
    _fader?.cancel();
    const tick = Duration(milliseconds: 40);
    final step = tick.inMilliseconds / max(1, time.inMilliseconds);
    _fader = Timer.periodic(tick, (t) {
      if (_held) return;
      final target = _file == null ? 0.0 : 1.0;
      _gain[_live] = _toward(_gain[_live], target, step);
      final old = 1 - _live;
      if (_gain[old] > 0) {
        _gain[old] = _toward(_gain[old], 0, step);
        if (_gain[old] == 0) unawaited(_players[old].stop().catchError((_) {}));
      }
      _apply();
      if (_gain[_live] == target && _gain[old] == 0) {
        if (target == 0) {
          unawaited(_players[_live].stop().catchError((_) {}));
        }
        t.cancel();
      }
    });
  }

  void _breathe(double to) {
    _rester = Timer.periodic(const Duration(milliseconds: 80), (t) {
      if (_held) return;
      _rest = _toward(_rest, to, 0.016);
      _apply();
      if (_rest != to) return;
      t.cancel();
      _rester = Timer(to == 0 ? _restFor : _playFor, () => _breathe(1 - to));
    });
  }

  static double _toward(double v, double to, double step) =>
      v < to ? min(to, v + step) : max(to, v - step);

  void _apply() {
    for (var i = 0; i < 2; i++) {
      // Equal-power, so the middle of a fade does not sag.
      final v = sin(_gain[i] * pi / 2) * level * _duck * _rest;
      unawaited(_players[i].setVolume(v.clamp(0.0, 1.0)).catchError((_) {}));
    }
  }

  void duck(Duration time, {double to = 0.35, double back = 0.05}) {
    _ducker?.cancel();
    _duck = to;
    _apply();
    _ducker = Timer(time, () {
      _ducker = Timer.periodic(const Duration(milliseconds: 50), (t) {
        _duck = _toward(_duck, 1, back);
        _apply();
        if (_duck == 1) t.cancel();
      });
    });
  }

  void setLevel(double v) {
    final was = level;
    level = v;
    if (v == 0) {
      _fader?.cancel();
      _gain[0] = _gain[1] = 0;
      _started = false;
      for (final p in _players) {
        unawaited(p.stop().catchError((_) {}));
      }
    } else if (was == 0 && _file != null) {
      unawaited(_change(const Duration(milliseconds: 300)));
    } else {
      _apply();
    }
  }

  void hold(bool held) {
    _held = held;
    for (var i = 0; i < 2; i++) {
      if (_gain[i] == 0 && i != _live) continue;
      final p = _players[i];
      if (held) {
        unawaited(p.pause().catchError((_) {}));
      } else if (_file != null && level > 0) {
        unawaited(p.resume().catchError((_) {}));
      }
    }
  }

  void nudge() {
    if (_file != null && !_started && !_starting && level > 0) {
      unawaited(_change(const Duration(milliseconds: 500)));
    }
  }
}
