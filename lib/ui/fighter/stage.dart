import 'dart:math';

import 'package:flutter/material.dart' hide Ink, Intent;
import 'package:flutter/services.dart';

import '../../data/arts.dart';
import '../../data/items.dart';
import '../../engine/audio.dart';
import '../../engine/battle.dart';
import '../pixel.dart';
import 'anime.dart';
import 'beast.dart';
import 'body.dart';
import 'dragon.dart';
import 'look.dart';
import 'rig.dart';

/// The fight as it is seen. The rules have already decided a turn; the
/// stage plays its beats one after another: steps in, swings, lands the
/// blow, and lets it hurt. Distances are art pixels, the floor is y = 0
/// and up is negative. It has its own clock, which stops for an instant
/// when a blow lands and slows for the last one.
class Stage extends ChangeNotifier {
  final Battle battle;

  /// Called as each beat of a turn is seen, so bars and words keep step.
  final void Function(Beat beat) onBeat;
  final void Function() onDone;
  final bool still;

  late final Fighter hero, foe;
  final crowd = <Fighter>[];
  final motes = <Mote>[];
  final floats = <FloatText>[];
  final _ghosts = <_Ghost>[];
  final _rings = <_Ring>[];
  final _fx = <Fx>[];
  _CutIn? _cutIn;
  final _cues = <(double, int, VoidCallback)>[];
  int _order = 0;
  Shot? _shot;
  final _r = Random();

  double now = 0;
  double width = 120;
  bool _entered = false;

  // The camera, the light, and time.
  double _shake = 0, _zoom = 0, _dim = 0, _dimTo = 0;
  double _stop = 0, _slow = 0, _flash = 0;

  /// While this runs the picture is two flat colours: light, then dark.
  double _impact = 0;
  static const _impactLong = 0.15;
  double _tilt = 0;
  Offset _eye = Offset.zero;
  bool _arting = false, _charging = false;
  Color flashColor = Px.vellum;
  bool _hurry = false;
  bool playing = false;
  double _pulse = 0;
  double _glint = 0;
  int _swings = 0;

  /// What lasts, as of the last turn seen: the rules are a turn ahead.
  int foeBleeding = 0, heroBleeding = 0, rage = 0, stone = 0;
  bool frenzied = false, second = false, known = false;
  bool _artReady = false, _foeBurns = false;

  /// What is running out of the enemy, for the bar above the fight.
  bool get foeBurns => _foeBurns;

  /// Right answers in a row, as of the last blow seen.
  int flow = 0;

  Offset get shake =>
      Offset(sin(now * 91) * _shake, cos(now * 73) * _shake * 0.6);
  double get zoom => 1 + _zoom;
  double get flash => _flash;
  double get tilt => _tilt;

  /// What the camera closes in on.
  Offset get eye => _eye;

  Stage({
    required this.battle,
    required this.onBeat,
    required this.onDone,
    this.still = false,
  }) {
    final enemy = battle.enemy;
    hero = Fighter(PersonBody(Look.hero(battle.hero)), 1,
        voice: battle.hero.gender.toLowerCase().startsWith('f')
            ? Voice.woman
            : Voice.man);
    foe = _foeFor(enemy.id);
    if (const {'gate_patrol', 'palace_halberdiers', 'lamp_mob'}
        .contains(enemy.id)) {
      crowd.addAll([_foeFor(enemy.id), _foeFor(enemy.id)]);
    }
    _place();
    if (still) {
      _entered = true;
    } else {
      hero.x = -24;
      foe.x = width + 24;
    }
    for (final f in all) {
      f.body.update(0);
      f.body.render();
    }
  }

  Iterable<Fighter> get all => [...crowd, foe, hero];

  /// She does not fit in the picture, and nothing about her is human.
  late final bool _dragon = foe.body is DragonBody;

  Fighter _foeFor(String id) {
    if (id == 'dragon') {
      return Fighter(DragonBody(), -1, voice: Voice.dragon);
    }
    if (id == 'own_shadow') {
      return Fighter(PersonBody(Look.hero(battle.hero).shadow()), -1,
          voice: Voice.wraith);
    }
    final pelt = Pelt.all[id];
    if (pelt != null) {
      return Fighter(BeastBody(pelt), -1, voice: Voice.beast);
    }
    return Fighter(PersonBody(Look.enemies[id] ?? Look()), -1,
        voice: switch (id) {
          'legion_soldier' || 'echo_fenn' => Voice.wraith,
          'reckoner' => Voice.woman,
          _ => Voice.foe,
        });
  }

  void _place() {
    hero.home = width * 0.27;
    // Room between them for a neck.
    foe.home = _dragon ? max(width * 0.94, hero.home + 98) : width * 0.73;
    for (final (i, f) in crowd.indexed) {
      f.home = foe.home + 13 + i * 11;
      f.back = 3.0 + i * 2;
    }
  }

  void resize(double w) {
    if ((w - width).abs() < 0.5) return;
    final settled = !playing && _entered;
    width = w;
    _place();
    if (settled) {
      for (final f in all) {
        f.x = f.home;
      }
    }
  }

  // ---------------------------------------------------------------- time

  void _at(double t, VoidCallback f) => _cues.add((t, _order++, f));

  /// Anyone who taps through wants it over with, not skipped.
  void hurry() => _hurry = true;

  void tick(double real) {
    real = min(real, 0.05);
    _shake = max(0, _shake - real * (14 + _shake * 4));
    _zoom += (0 - _zoom) * min(1, real * 5);
    _flash = max(0, _flash - real * 5);
    _impact = max(0, _impact - real);
    _tilt += (0 - _tilt) * min(1, real * 7);
    for (final f in all) {
      final (level, _) = _auraOf(f);
      f.aura += (level - f.aura) * min(1, real * 8);
    }
    _dim += (_dimTo - _dim) * min(1, real * 9);
    var dt = real;
    if (_stop > 0) {
      _stop -= real;
      dt = 0;
    } else if (_slow > 0) {
      _slow -= real;
      dt = real * 0.28;
    }
    if (_hurry) dt = max(dt, real) * 3;
    _step(dt);
    notifyListeners();
  }

  void _step(double dt) {
    now += dt;
    if (!_entered) {
      _entered = true;
      _enter();
    }
    while (true) {
      _cues.sort(
          (a, b) => a.$1 != b.$1 ? a.$1.compareTo(b.$1) : a.$2.compareTo(b.$2));
      if (_cues.isEmpty || _cues.first.$1 > now) break;
      _cues.removeAt(0).$3();
    }
    for (final f in all) {
      f.update(dt);
      f.echo -= dt;
      if (f.haunt && dt > 0 && f.echo <= 0) {
        f.echo = 0.032;
        final copy = f.body.art.copy();
        _ghosts.add(_Ghost(
            copy,
            f.x,
            f.flipped,
            _arting && f == hero
                ? _artColor
                : f == hero
                    ? const Color(0xFF8FC4F0)
                    : const Color(0xFFE0685A)));
      }
    }
    for (final m in motes) {
      m.update(dt);
    }
    motes.removeWhere((m) => m.age >= m.life);
    if (motes.length > 260) motes.removeRange(0, motes.length - 260);
    for (final f in floats) {
      f.age += dt;
    }
    floats.removeWhere((f) => f.age >= f.life);
    for (final g in _ghosts) {
      g.age += dt;
    }
    _ghosts.removeWhere((g) => g.age >= 0.3);
    for (final g in _rings) {
      g.age += dt;
    }
    _rings.removeWhere((g) => g.age >= g.life);
    for (final f in _fx) {
      f.age += dt;
    }
    _fx.removeWhere((f) => f.age >= f.life);
    final cut = _cutIn;
    if (cut != null && (cut.age += dt) >= _CutIn.life) _cutIn = null;
    final shot = _shot;
    if (shot != null) {
      shot.age += dt;
      if (shot.age >= shot.life) {
        _shot = null;
      } else if (shot.magic) {
        _burst(shot.at, 1, shot.color, speed: 8, life: 0.25, fall: 0);
      }
    }
    _living(dt);
  }

  /// Small things that go on by themselves.
  void _living(double dt) {
    if (still || dt == 0) return;
    if (foeBleeding > 0 && !foe.down && _r.nextDouble() < dt * 5) {
      _bleed(foe, 1);
    }
    if (heroBleeding > 0 && !hero.down && _r.nextDouble() < dt * 5) {
      _bleed(hero, 1);
    }
    if (rage > 0 && _r.nextDouble() < dt * 26) {
      _rise(hero, const Color(0xFFE0502E));
    }
    if (stone > 0 && _r.nextDouble() < dt * 12) {
      _rise(hero, const Color(0xFFA9A5A0));
    }
    if (_artReady && !hero.down && _r.nextDouble() < dt * 12) {
      _rise(hero, Px.gold);
    }
    if (foe.voice == Voice.wraith && !foe.down && _r.nextDouble() < dt * 10) {
      _rise(foe, const Color(0xFF7A4A9A));
    }
    // A blade held high catches the light.
    if (foe.body.stance == Stance.windup && !playing) {
      _glint += dt;
      if (_glint > 1.1) {
        _glint = 0;
        _rings.add(
            _Ring(foe.world(foe.body.tip), 5, 0.3, Px.vellum, cross: true));
      }
    }
    if (!battle.over && battle.hero.healthCurrent <= 25) {
      _pulse += dt;
      if (_pulse > 1.15) {
        _pulse = 0;
        Audio.play(Sfx.heartbeat, volume: 0.8);
      }
    }
  }

  // ------------------------------------------------------------- entrance

  void _enter() {
    playing = true;
    hero.x = -22;
    foe.x = width + (_dragon ? 90 : 22);
    for (final (i, f) in crowd.indexed) {
      f.x = width + 36 + i * 14;
      _walk(f, f.home, 0.75 + i * 0.1);
    }
    _walk(hero, hero.home, 0.6);
    _walk(foe, foe.home, 0.6);
    for (var i = 0; i < 3; i++) {
      _at(now + 0.1 + i * 0.19, () {
        Audio.play(Sfx.step, volume: 0.6, pan: i.isEven ? -0.4 : 0.4);
        _dust(hero, 2);
        _dust(foe, 2);
      });
    }
    if (_dragon) {
      _at(now + 0.6, () {
        // Every stone in the yard hears her land.
        Audio.play(Sfx.heavy, pitch: 0.6, pan: 0.3);
        _shake = 7;
        _dust(foe, 22);
        _debris(foe.x, 12);
        _fx.add(GroundWave(foe.x, 70, const Color(0xCCB8A98A)));
      });
    }
    _at(now + 0.5, () => Audio.play(Sfx.drawSteel, volume: 0.8, pan: -0.3));
    final boss = battle.enemy.secondLine != null;
    _at(now + 0.72, () {
      if (boss || foe.voice == Voice.beast) {
        foe.body.begin(Motion.roar, boss ? 1.0 : 0.8);
        _voice(foe, attack: true);
        if (boss) {
          _shake = 4;
          _rings.add(_Ring(foe.world(foe.body.mouth), 46, 0.5, Px.vellum));
        }
      }
    });
    _at(now + (boss ? 1.5 : 1.05), _finish);
  }

  void _walk(Fighter f, double to, double secs) {
    f.body.stance = Stance.run;
    f.move(to, secs, () {
      if (f.body.stance == Stance.run) f.body.stance = Stance.ready;
    });
  }

  void _finish() {
    playing = false;
    _hurry = false;
    _dimTo = 0;
    _arting = _charging = false;
    settle();
    onDone();
  }

  /// Between turns everyone stands the way they mean to go on.
  void settle() {
    foeBleeding = battle.foeBleeding;
    heroBleeding = battle.heroBleeding;
    rage = battle.rage;
    stone = battle.stone;
    frenzied = battle.frenzied;
    second = battle.second;
    known = battle.outguessed >= 2;
    _foeBurns = battle.foeBurns;
    flow = battle.flow;
    _artReady = battle.artReady;
    foe.body.tired = 1 - battle.enemyHp / battle.enemyMax;
    hero.body.tired = 1 - battle.hero.healthCurrent / battle.hero.healthMax;
    if (!battle.over) {
      hero.body.stance = Stance.ready;
      foe.body.stance = battle.offBalance
          ? Stance.dazed
          : !battle.intentRead
              ? Stance.ready
              : switch (battle.intent) {
                  Intent.strike => Stance.press,
                  Intent.heavy => Stance.windup,
                  Intent.brace => Stance.brace,
                  Intent.feint => Stance.feint,
                };
    }
    for (final f in crowd) {
      f.body.stance = Stance.ready;
    }
  }

  // ------------------------------------------------------------- the turn

  void play(List<Beat> beats) {
    playing = true;
    _hurry = false;
    _artReady = false;
    if (still) {
      for (final b in beats) {
        onBeat(b);
        _plainSound(b);
      }
      if (battle.won) foe.down = true;
      if (battle.lost) hero.down = true;
      for (final f in [hero, foe]) {
        if (f.down) {
          f.body.begin(Motion.die, 0.01);
          f.body.update(1);
        }
      }
      _finish();
      for (final f in all) {
        f.body.update(1);
        f.body.render();
      }
      notifyListeners();
      return;
    }
    foe.body.stance = battle.beats.any((b) => b.intent == Intent.brace)
        ? Stance.brace
        : Stance.ready;
    var c = now + 0.02;
    for (final (i, b) in beats.indexed) {
      final last = i + 1 < beats.length ? beats[i + 1] : null;
      c = switch (b.kind) {
        BeatKind.heroBlow => _blow(b, hero, foe, c,
            ends: last?.kind == BeatKind.foeFalls,
            chained: last?.kind == BeatKind.heroBlow),
        BeatKind.foeBlow => _blow(b, foe, hero, c,
            ends: last?.kind == BeatKind.heroFalls,
            chained: last?.kind == BeatKind.foeBlow),
        _ => _other(b, c),
      };
    }
    _at(c, _finish);
  }

  double _other(Beat b, double c) {
    void show(double t, [VoidCallback? also]) => _at(t, () {
          onBeat(b);
          also?.call();
        });
    switch (b.kind) {
      case BeatKind.heroGuard:
        show(c, () {
          hero.body.stance = Stance.guard;
          Audio.play(Sfx.guard, pan: -0.3);
          _dust(hero, 2);
        });
        return c + 0.24;
      case BeatKind.foeBrace:
        show(c, () {
          foe.body.stance = Stance.brace;
          Audio.play(Sfx.guard, volume: 0.6, pan: 0.3);
        });
        return c + 0.34;
      case BeatKind.stagger:
        show(c, () {
          foe.body.stance = Stance.dazed;
          Audio.play(Sfx.stagger, pan: 0.3);
          _say(foe, 'off balance', Px.gold);
        });
        return c + 0.4;
      case BeatKind.salve:
        show(c, () {
          if (b.ofArt && battle.art == Art.vampire) {
            Audio.play(Sfx.artDrain);
            _drain();
          } else {
            Audio.play(Sfx.heal, pan: -0.2);
          }
          for (var i = 0; i < 14; i++) {
            _rise(hero, i.isEven ? const Color(0xFF7FC8A4) : Px.vellum);
          }
          if (b.amount > 0) {
            _say(hero, '+${b.amount}', const Color(0xFF9ADFBE));
          }
        });
        return c + 0.45;
      case BeatKind.supply:
        return _supply(b, c);
      case BeatKind.quirk || BeatKind.charm:
        final whose = b.kind == BeatKind.charm ? hero : foe;
        final light = b.kind == BeatKind.charm
            ? const Color(0xFF9ADFBE)
            : const Color(0xFFE8A05A);
        show(c, () {
          Audio.play(Sfx.focus,
              volume: 0.6,
              pitch: whose == hero ? 1.25 : 0.8,
              pan: whose.side * -0.3);
          whose.flare(light, 0.3);
          _rings.add(_Ring(whose.middle, 24, 0.34, light));
          _say(whose, b.note!.toLowerCase(), light, small: true);
          if (b.note == 'not yet') {
            // The blow that should have been the last one.
            _strikeFrame(0.2);
            _fx
              ..add(GroundWave(hero.x, 60, light.withValues(alpha: 0.8)))
              ..add(Rays(hero.middle, 60, light, n: 20, life: 0.5));
            for (var i = 0; i < 20; i++) {
              _rise(hero, i.isEven ? light : Px.gold);
            }
          }
        });
        return c + (b.note == 'not yet' ? 0.9 : 0.42);
      case BeatKind.heroBleeds || BeatKind.foeBleeds:
        final who = b.kind == BeatKind.heroBleeds ? hero : foe;
        final fire = who == foe ? _foeBurns : b.ofArt;
        show(c, () {
          Audio.play(fire ? Sfx.burn : Sfx.bleed,
              volume: 0.8, pan: who.side * -0.3);
          if (fire) {
            _burst(who.middle, 12, const Color(0xFFE07B2E), fall: -40);
          } else {
            _bleed(who, 7);
          }
          who.flare(const Color(0xFFC4453A), 0.16);
          _say(who, '-${b.amount}', const Color(0xFFD9756B), small: true);
        });
        return c + 0.3;
      case BeatKind.frenzy || BeatKind.second:
        if (b.kind == BeatKind.second) {
          _at(c, () => _cutIn = _CutIn(foe, const Color(0xFFC4453A)));
          c += _CutIn.life * 0.8;
        }
        show(c, () {
          frenzied = b.kind == BeatKind.frenzy;
          second = b.kind == BeatKind.second;
          foe.body.begin(Motion.roar, 1.0);
          foe.body.stance = Stance.ready;
          foe.flare(const Color(0xFFC4453A), 0.5);
          Audio.duck();
          _voice(foe, attack: true);
          Audio.play(Sfx.artRoar, volume: 0.7, pan: 0.2);
          _say(foe, b.kind == BeatKind.frenzy ? 'frenzied' : 'it changes',
              const Color(0xFFE58A5A));
        });
        _at(c + 0.42, () {
          _shake = 6;
          _rings.add(_Ring(
              foe.world(foe.body.mouth), 60, 0.55, const Color(0xFFE58A5A)));
        });
        _at(c + 0.42, () {
          _fx
            ..add(FocusLines(() => foe.middle, 0.55, const Color(0xCCE58A5A)))
            ..add(GroundWave(foe.x, 60, const Color(0xCCB8A98A)))
            ..add(Crack(foe.x, 22));
          _debris(foe.x, 14);
        });
        return c + 1.05;
      case BeatKind.learned:
        show(c, () {
          _say(foe, 'reads you', const Color(0xFFC9A6E0));
          Audio.play(Sfx.focus, volume: 0.5, pitch: 0.7, pan: 0.3);
        });
        return c + 0.45;
      case BeatKind.rout:
        show(c, () {
          Audio.play(Sfx.flee, pan: 0.4);
          for (final f in [foe, ...crowd]) {
            f.turned = true;
            f.body.stance = Stance.run;
            f.move(
                width + 40, 0.8 + _r.nextDouble() * 0.2, () => f.gone = true);
          }
        });
        _at(c + 0.7, _celebrate);
        return c + 1.5;
      case BeatKind.escape:
        show(c, () {
          Audio.play(Sfx.flee, pan: -0.4);
          hero.turned = true;
          hero.body.stance = Stance.run;
          hero.move(-34, 0.7, () => hero.gone = true);
          _dust(hero, 6);
        });
        return c + 0.8;
      case BeatKind.caught:
        show(c, () {
          Audio.play(Sfx.flee, volume: 0.6, pan: -0.4);
          hero.turned = true;
          hero.body.stance = Stance.run;
          hero.move(hero.home - 14, 0.28, () {
            hero.turned = false;
            hero.body.stance = Stance.ready;
            hero.move(hero.home, 0.3);
          });
        });
        return c + 0.32;
      case BeatKind.art:
        return _artBegins(b, c);
      case BeatKind.foeFalls:
        // The body was set falling by the blow itself, if there was one.
        show(c, () {
          if (!foe.down) _fell(foe, hard: false);
          for (final f in crowd) {
            f.turned = true;
            f.body.stance = Stance.run;
            f.move(width + 44, 1.0, () => f.gone = true);
          }
        });
        _at(c + 0.75, _celebrate);
        return c + 1.6;
      case BeatKind.heroFalls:
        show(c, () {
          if (!hero.down) _fell(hero, hard: false);
          _dimTo = 0.55;
        });
        _at(c + 0.6, () {
          foe.body.stance = Stance.ready;
          Audio.play(Sfx.defeat);
        });
        return c + 1.6;
      case BeatKind.heroBlow || BeatKind.foeBlow:
        return c;
    }
  }

  /// Something thrown, or drunk, out of the satchel.
  double _supply(Beat b, double c) {
    final item = b.note;
    if (item == Items.root) {
      _at(c, () {
        onBeat(b);
        hero.body.begin(Motion.command, 0.7);
        Audio.play(Sfx.heal, volume: 0.6, pitch: 0.8, pan: -0.3);
        Audio.play(Sfx.artReady, volume: 0.6);
        _gather(hero, Px.gold, 0.4);
        hero.flare(Px.gold, 0.4);
        for (var i = 0; i < 12; i++) {
          _rise(hero, i.isEven ? Px.gold : const Color(0xFFC2D08A));
        }
        _say(hero, 'clear-headed', Px.gold);
      });
      return c + 0.6;
    }
    // Thrown: up out of the hand, over, and down.
    final down = item == Items.smoke;
    const flight = 0.26;
    _at(c, () {
      hero.body.begin(Motion.command, 0.6);
      Audio.play(Sfx.swingLight, pan: -0.3);
    });
    final leaves = c + 0.24;
    _at(leaves, () {
      _shot = Shot(hero.middle + const Offset(8, -8),
          down ? Offset(hero.x + 6, -2) : foe.middle, down ? 0.14 : flight,
          lob: down ? 4 : 22,
          color: switch (item) {
            Items.oil => const Color(0xFFF0A040),
            Items.lime => const Color(0xFFE8E4DA),
            _ => const Color(0xFF6B5636),
          });
    });
    final lands = leaves + (down ? 0.14 : flight);
    _at(lands, () {
      onBeat(b);
      _shake = max(_shake, 5);
      switch (item) {
        case Items.oil:
          _foeBurns = true;
          Audio.play(Sfx.artFire, pan: 0.3);
          Audio.play(Sfx.burn, pan: 0.3);
          _flash = 0.45;
          flashColor = const Color(0xFFF0A040);
          _fx
            ..add(
                ImpactStar(foe.middle, 34, const Color(0xFFF0A040), life: 0.24))
            ..add(
                Rays(foe.middle, 50, const Color(0xFFFFE9A0), n: 16, life: 0.4))
            ..add(GroundWave(foe.x, 50, const Color(0xCCE07B2E)));
          for (final (n, color) in const [
            (24, Color(0xFFFFE9A0)),
            (30, Color(0xFFF0A040)),
            (24, Color(0xFFB03A2A)),
          ]) {
            _burst(foe.middle, n, color, speed: 90, life: 0.8, fall: -60);
          }
          foe.flare(const Color(0xFFF0A040), 0.5);
          foe.body.begin(Motion.hurtHard, 0.7);
          foe.shove(6);
          _voice(foe);
          _stop = 0.1;
          _say(foe, '${b.amount}', const Color(0xFFF0A040), big: true);
        case Items.lime:
          Audio.play(Sfx.artDirt, pan: 0.3);
          _puff(foe.middle + const Offset(0, -10), 46, const [
            Color(0xFFF4F1E8),
            Color(0xFFD8D2C4),
          ]);
          foe.flare(Px.vellum, 0.4);
          foe.body.begin(Motion.hurt, 0.5);
          foe.body.stance = Stance.dazed;
          _voice(foe);
          _say(foe, 'blinded', Px.vellum);
        case _:
          Audio.play(Sfx.artDirt, pan: -0.3);
          Audio.play(Sfx.burn, volume: 0.5, pan: -0.3);
          _puff(Offset(hero.x, -16), 90, const [
            Color(0xFF8C8791),
            Color(0xFF6A6470),
            Color(0xFF4B4750),
          ]);
          hero.haunt = true;
      }
      HapticFeedback.mediumImpact();
    });
    return lands + (item == Items.oil ? 0.6 : 0.45);
  }

  /// A cloud that hangs where it was made.
  void _puff(Offset at, int n, List<Color> colors) {
    for (var i = 0; i < n; i++) {
      final a = _r.nextDouble() * 2 * pi, v = 8 + _r.nextDouble() * 46;
      motes.add(Mote(at, Offset(cos(a) * v, sin(a) * v * 0.7 - 6),
          0.6 + _r.nextDouble() * 0.8, colors[i % colors.length],
          size: 2.0 + _r.nextInt(3), fall: -14));
    }
  }

  void _celebrate() {
    hero.body.begin(Motion.cheer, 0.8);
    Audio.duck(const Duration(seconds: 3));
    Audio.play(Sfx.victory);
  }

  void _fell(Fighter who, {required bool hard}) {
    who.down = true;
    who.body.shut = true;
    who.body.begin(hard ? Motion.dieBack : Motion.die, hard ? 1.0 : 1.15);
    // Thrown back, but never out of the picture.
    if (hard && who.body is! DragonBody) {
      who.move((who.x - who.side * 9).clamp(29.0, max(30.0, width - 29)), 0.5);
    }
    _voice(who, dies: true);
    _at(now + (hard ? 0.42 : 0.95), () {
      Audio.play(Sfx.fall, pan: who.side * -0.35);
      _dust(who, 10);
      _shake = max(_shake, 2.5);
    });
  }

  // -------------------------------------------------------------- the blow

  double _blow(Beat b, Fighter by, Fighter to, double c,
      {required bool ends, required bool chained}) {
    final mine = by == hero;
    final body = by.body;
    final hold = body is PersonBody ? body.look.hold : null;
    final big = mine
        ? b.crush ||
            b.finish ||
            b.crit ||
            b.riposte ||
            ends ||
            (b.ofArt && battle.art != Art.elf)
        : b.intent == Intent.heavy;
    if (b.ofArt && (battle.art == Art.demon || battle.art == Art.royalHeir) ||
        b.knack && battle.knack == Knack.demon) {
      return _farArt(b, c, ends: ends);
    }
    if (!mine && big && _dragon) return _breath(b, c, ends: ends);
    if (hold != null && hold.ranged) {
      return _loose(b, by, to, c, hold, big: big, ends: ends, chained: chained);
    }
    final quick = b.ofArt && battle.art == Art.elf;
    final gap = switch (hold) {
      null => _dragon ? 58.0 : 31.0,
      Hold.fist => 24.0,
      Hold.dagger => 30.0,
      Hold.sword || Hold.falchion || Hold.billhook => 38.0,
      Hold.axe || Hold.club || Hold.chain => 33.0,
      Hold.spear || Hold.halberd => 47.0,
      Hold.bow || Hold.staff || Hold.wand => 0.0,
    };
    final near = to.home - by.side * gap;
    final far = (near - by.home) * by.side > 0;
    final dash = quick ? 0.07 : 0.17;
    final secs = quick
        ? 0.36
        : big
            ? (mine ? 0.86 : 1.02)
            : (b.outcome == Outcome.hit || !mine ? 0.62 : 0.66);
    final motion = big ? Motion.heavy : Motion.light;
    final variant = _swings++;
    final lands = Body.hitAt(body, motion, secs, variant: variant);

    // In.
    _at(c, () {
      if (far && (by.x - near).abs() > 2) {
        body.stance = Stance.run;
        by.haunt = true;
        by.move(near, dash, () => by.haunt = false);
        Audio.play(Sfx.step, volume: 0.5, pan: by.side * -0.3);
        _dust(by, big ? 8 : 5);
        _fx.add(SpeedLines(by.side, big ? 0.3 : 0.2,
            const Color(0xFFFFFFFF).withValues(alpha: big ? 0.6 : 0.4)));
      }
    });
    var start = c + dash;
    // A feint shows one thing first.
    if (!mine && b.intent == Intent.feint) {
      _at(start, () => body.begin(Motion.light, secs, variant: variant + 1));
      start += secs * 0.3;
    }
    _at(start, () {
      body.stance = Stance.ready;
      body.begin(motion, secs, variant: variant);
      if (mine && (big || quick)) {
        by.haunt = quick || battle.art == Art.wanderer;
      }
      // Everything leans toward the big one before it falls.
      if (big) {
        _charging = by == foe;
        _fx.add(FocusLines(
            () => by.middle,
            lands,
            (mine ? Px.vellum : const Color(0xFFE0685A))
                .withValues(alpha: 0.55),
            strength: 0.8));
        _gather(by, mine ? Px.gold : const Color(0xFFE0502E), lands * 0.7);
      }
    });
    final hit = start + lands;
    _at(max(c, hit - (big ? 0.2 : 0.12)), () {
      if (big || _r.nextBool()) _voice(by, attack: true);
    });
    _at(max(c, hit - 0.075), () {
      Audio.play(
          hold == null
              ? Sfx.swingLight
              : switch (hold) {
                  Hold.fist || Hold.dagger => Sfx.swingLight,
                  Hold.axe ||
                  Hold.club ||
                  Hold.halberd ||
                  Hold.chain ||
                  Hold.billhook =>
                    Sfx.swingHeavy,
                  _ => big ? Sfx.swingHeavy : Sfx.swingBlade,
                },
          volume: 0.75,
          pan: by.side * -0.2);
    });
    // The one being struck knows it a moment before.
    if (b.outcome == Outcome.miss) {
      _at(max(c, hit - 0.1), () => to.body.begin(Motion.dodge, 0.62));
    }
    _at(hit, () {
      by.haunt = _charging = false;
      _land(b, by, to, hold, big: big, ends: ends);
    });
    // And out.
    final away = hit + secs * 0.36;
    if (!chained) {
      _at(away, () => by.move(by.home, 0.24));
    }
    return chained ? hit + (quick ? 0.16 : 0.34) : hit + (ends ? 0.5 : 0.46);
  }

  /// The breath goes in, and the yard is full of it.
  double _breath(Beat b, double c, {required bool ends}) {
    const secs = 1.5;
    final lands = Body.hitAt(foe.body, Motion.heavy, secs);
    _at(c, () {
      foe.body.stance = Stance.ready;
      foe.body.begin(Motion.heavy, secs);
      _charging = true;
      Audio.play(Sfx.dragonBreath, pan: 0.3);
      _gather(foe, const Color(0xFFFF9A2E), lands * 0.8);
      _fx.add(FocusLines(
          () => foe.world(foe.body.mouth), lands, const Color(0x99FF9A2E),
          strength: 0.8));
      _dimTo = 0.35;
    });
    const long = 0.5;
    for (var i = 0; i < 20; i++) {
      _at(c + lands + i * long / 20, () {
        final from = foe.world(foe.body.mouth);
        final to = hero.middle + Offset(-14, 6 - i * 0.3);
        for (var j = 0; j < 7; j++) {
          final wild =
              Offset(_r.nextDouble() * 60 - 30, _r.nextDouble() * 56 - 34);
          motes.add(Mote(
              from,
              (to - from) * (2.4 + _r.nextDouble() * 1.4) + wild,
              0.32 + _r.nextDouble() * 0.3,
              const [
                Color(0xFFFFF3C4),
                Color(0xFFFFC23E),
                Color(0xFFFF7A1E),
                Color(0xFFD23A2E),
              ][(j + i ~/ 7) % 4],
              size: 2.0 + _r.nextInt(4),
              fall: -60));
        }
        _shake = max(_shake, 5);
      });
    }
    _at(c + lands, () {
      _charging = false;
      Audio.play(Sfx.artFire, pitch: 0.8);
      Audio.play(Sfx.dragonRoar, volume: 0.7, pan: 0.3);
      _flash = 0.5;
      flashColor = const Color(0xFFFFB347);
      if (b.outcome == Outcome.miss) hero.body.begin(Motion.dodge, 0.7);
    });
    final hit = c + lands + 0.24;
    _at(hit, () => _land(b, foe, hero, null, big: true, ends: ends));
    _at(hit + 0.2, () {
      _dimTo = 0;
      for (var i = 0; i < 12; i++) {
        _rise(hero, const Color(0xFFFF9A2E));
      }
    });
    return hit + 0.75;
  }

  double _loose(Beat b, Fighter by, Fighter to, double c, Hold hold,
      {required bool big, required bool ends, required bool chained}) {
    final bow = hold == Hold.bow;
    final secs = b.ofArt && battle.art == Art.elf
        ? 0.42
        : big
            ? 1.15
            : 0.92;
    final motion = big ? Motion.heavy : Motion.light;
    final variant = _swings++;
    final lands = Body.hitAt(by.body, motion, secs, variant: variant);
    _at(c, () {
      by.body.begin(motion, secs, variant: variant);
      if (bow) Audio.play(Sfx.bowDraw, volume: 0.7, pan: -0.3);
    });
    const flight = 0.13;
    _at(c + lands, () {
      Audio.play(bow ? Sfx.bowLoose : Sfx.wand, pan: -0.3);
      final from = by.world(by.body.tip);
      var at = to.middle;
      if (b.outcome == Outcome.miss) at += Offset(by.side * 26, -14);
      _shot = Shot(from, at, flight,
          magic: !bow,
          color: b.ofArt || b.crit ? Px.gold : const Color(0xFFFFE9A0));
      if (!bow) _burst(from, 8, const Color(0xFFFFE9A0), fall: 0);
    });
    if (b.outcome == Outcome.miss) {
      _at(c + lands, () => to.body.begin(Motion.dodge, 0.6));
    }
    final hit = c + lands + flight;
    _at(hit, () => _land(b, by, to, hold, big: big, ends: ends));
    return hit + (chained ? 0.03 : 0.46);
  }

  void _land(Beat b, Fighter by, Fighter to, Hold? hold,
      {required bool big, required bool ends}) {
    onBeat(b);
    if (b.flow > flow && b.flow > 1) {
      // Each right answer rings a little higher than the one before it.
      Audio.play(Sfx.focus, volume: 0.7, pitch: 0.9 + b.flow * 0.12);
      _say(hero, b.flow >= Battle.flowMax ? 'untouchable' : 'read x${b.flow}',
          const Color(0xFF9ADFBE));
    }
    flow = b.flow;
    final mine = by == hero;
    final pan = to.side * -0.3;
    final where = to.middle + Offset(-to.side * -3.0, 0);
    switch (b.outcome) {
      case Outcome.miss:
        _say(to, 'miss', const Color(0xFFB8AF9A), small: true);
        return;
      case Outcome.braced:
        to.body.begin(Motion.parry, 0.6);
        Audio.play(Sfx.clang, pan: pan);
        _spark(to, 10);
        _say(to, 'blocked', const Color(0xFF9FB6D8), small: true);
        by.shove(-by.side * 5);
        _fx.add(Rays(
            to.middle + Offset(to.side * 10, -6), 20, const Color(0xFFFFE9A0),
            n: 9));
        _stop = 0.07;
        _shake = max(_shake, 3);
        HapticFeedback.lightImpact();
        return;
      case Outcome.guarded || Outcome.parried:
        final clean = b.outcome == Outcome.parried;
        to.body.begin(Motion.parry, clean ? 0.7 : 0.5);
        Audio.play(clean ? Sfx.parry : Sfx.block, pan: pan);
        _spark(to, clean ? 26 : 10);
        if (clean) {
          final steel = to.middle + Offset(to.side * 10, -6);
          _rings.add(_Ring(where, 34, 0.32, Px.vellum));
          _fx
            ..add(ImpactStar(steel, 26, Px.gold, life: 0.2))
            ..add(Rays(steel, 44, const Color(0xFFFFE9A0), n: 16, life: 0.34))
            ..add(FocusLines(() => steel, 0.3, const Color(0xAAFFFFFF)));
          _look(steel, 0.12);
          _flash = 0.35;
          flashColor = Px.vellum;
          _stop = 0.16;
          by.shove(-by.side * 12);
          by.body.stance = Stance.dazed;
          _say(to, 'parried', Px.gold);
        } else {
          _stop = 0.05;
          to.shove(-to.side * 3);
        }
        if (b.amount > 0) {
          _say(to, '-${b.amount}', const Color(0xFFD9756B), small: clean);
        } else if (!clean) {
          _say(to, 'blocked', const Color(0xFF9FB6D8), small: true);
        }
        _shake = max(_shake, clean ? 4 : 2);
        HapticFeedback.mediumImpact();
        return;
      case Outcome.hit:
    }

    // It lands.
    final hard = big || b.crit;
    Audio.play(
        switch (hold) {
          null when _dragon && big => Sfx.burn,
          null => Sfx.beastBite,
          Hold.sword ||
          Hold.falchion ||
          Hold.dagger ||
          Hold.axe ||
          Hold.billhook =>
            Sfx.hitBlade,
          Hold.spear || Hold.halberd || Hold.bow => Sfx.hitPierce,
          Hold.staff || Hold.wand => Sfx.hitMagic,
          Hold.fist || Hold.club || Hold.chain => Sfx.hitBlunt,
        },
        pan: pan);
    if (b.crit) {
      Audio.play(Sfx.crit, pan: pan);
    } else if (hard) {
      Audio.play(Sfx.heavy, volume: 0.8, pan: pan);
    }
    if (b.crush && b.intent == Intent.brace) {
      // The guard goes to pieces before the person does.
      final shield = to.middle + Offset(to.side * 10, -6);
      Audio.play(Sfx.clang, volume: 0.9, pitch: 0.7, pan: pan);
      _spark(to, 24);
      for (var i = 0; i < 26; i++) {
        motes.add(Mote(
            shield + Offset(0, _r.nextDouble() * 20 - 10),
            Offset(by.side * (30 + _r.nextDouble() * 120),
                -90 + _r.nextDouble() * 90),
            0.7 + _r.nextDouble() * 0.5,
            const [
              Color(0xFF9FB6D8),
              Color(0xFFE4ECF6),
              Color(0xFF5B6C8C)
            ][i % 3],
            size: 1.0 + _r.nextInt(3),
            fall: 300));
      }
      _fx.add(Rays(shield, 58, const Color(0xFF9FB6D8), n: 18, life: 0.4));
      _say(to, 'guard broken', const Color(0xFFBBD0EE));
    } else if (b.finish) {
      _say(to, 'wide open', Px.gold, small: true);
    }
    _wound(to, hard ? 20 : 11, away: by.side.toDouble());
    _rings.add(_Ring(where, hard ? 17 : 11, 0.14, Px.vellum,
        cross: true, slant: _r.nextDouble()));
    if (hold == null && !(_dragon && big)) {
      for (var i = -1; i <= 1; i++) {
        _rings.add(
            _Ring(where + Offset(i * 4.0, 0), 11, 0.22, Px.vellum, claw: true));
      }
    }
    final light = b.ofArt
        ? _artColor
        : mine
            ? (b.crit ? Px.gold : const Color(0xFF8FC4F0))
            : const Color(0xFFE0502E);
    _fx
      ..add(ImpactStar(where, hard ? 30 : 17, light, life: hard ? 0.2 : 0.14))
      ..add(Rays(where, hard ? 52 : 28, light,
          n: hard ? 18 : 10, life: hard ? 0.36 : 0.24));
    _slash(by, where, hold, light, hard: hard);
    if (hard) {
      _fx
        ..add(GroundWave(to.x, 44, const Color(0xCCB8A98A)))
        ..add(Crack(to.x, b.crit || ends ? 24 : 16));
      _debris(to.x, ends ? 18 : 11);
      _look(where, 0.1);
      _tilt = by.side * 0.022;
    }
    to.flare(Px.vellum, 0.11);
    if (ends) {
      _fell(to, hard: true);
      _strikeFrame(0.2);
      _fx
        ..add(Cut(where, by.side * -0.42, light, life: 0.6))
        ..add(FocusLines(() => where, 0.5, const Color(0xAAFFFFFF)));
      _slow = 0.8;
      _look(where, 0.24);
      _shake = 9;
      Audio.duck();
      HapticFeedback.heavyImpact();
    } else {
      to.body.begin(hard ? Motion.hurtHard : Motion.hurt, hard ? 0.62 : 0.46);
      to.shove(-to.side * (hard ? 8.0 : 4.0));
      Audio.later(const Duration(milliseconds: 60), _throat(to, false),
          volume: 0.85, pan: pan);
      _stop = b.crit
          ? 0.15
          : hard
              ? 0.12
              : 0.065;
      _shake = max(_shake, mine ? (hard ? 7 : 3) : (hard ? 10 : 5));
      if (b.crit || (hard && b.ofArt)) {
        _strikeFrame(0.16);
        _fx.add(Cut(where, by.side * 0.5, light, long: 90, life: 0.34));
        _look(where, 0.15);
        _flash = 0.4;
        flashColor = Px.vellum;
      } else if (!mine) {
        _flash = hard ? 0.5 : 0.3;
        flashColor = Px.oxblood;
      }
      hard ? HapticFeedback.heavyImpact() : HapticFeedback.mediumImpact();
    }
    _say(
        to,
        b.crit ? '${b.amount}!' : '${b.amount}',
        mine
            ? (b.crit || b.ofArt ? Px.gold : Px.vellum)
            : const Color(0xFFE98A7E),
        big: hard);
    if (b.ofArt) _artLands(where);
  }

  // -------------------------------------------------------------- the arts

  /// No cut-in and no banner: a breath, a glow, and the word for it.
  double _knackBegins(Beat b, double c) {
    _at(c, () {
      onBeat(b);
      _dimTo = 0.3;
      _gather(hero, _artColor, 0.3);
      hero.flare(_artColor, 0.4);
      hero.body.begin(knackMotions[battle.knack.index], 0.62);
      Audio.play(Sfx.artReady, volume: 0.7, pitch: 1.2);
      _say(hero, battle.knack.label, _artColor);
    });
    _at(c + 0.3, () {
      _dimTo = 0;
      _rings.add(_Ring(hero.middle, 30, 0.35, _artColor));
      _fx.add(GroundWave(hero.x, 34, _artColor.withValues(alpha: 0.7)));
      switch (battle.knack) {
        case Knack.dwarf:
          Audio.play(Sfx.artStone, volume: 0.8);
          _shake = 3;
          _debris(hero.x, 12);
        case Knack.demon:
          Audio.play(Sfx.artFire, volume: 0.7);
        case Knack.wanderer || Knack.vampire:
          Audio.play(Sfx.swingHeavy, volume: 0.6, pitch: 1.4);
          _dust(hero, 8);
        default:
          break;
      }
      for (var i = 0; i < 10; i++) {
        _rise(hero, _artColor);
      }
    });
    return c + 0.5;
  }

  double _artBegins(Beat b, double c) {
    if (b.knack) return _knackBegins(b, c);
    final art = battle.art;
    _at(c, () {
      onBeat(b);
      _dimTo = 0.6;
      _arting = true;
      _cutIn = _CutIn(hero, _artColor);
      Audio.duck();
      Audio.play(Sfx.artReady);
      Audio.play(Sfx.swingHeavy, volume: 0.7, pitch: 0.7);
      _gather(hero, _artColor, 0.6);
    });
    c += _CutIn.life * 0.85;
    _at(c + 0.08, () {
      floats.add(FloatText(
          art.label.toUpperCase(), Offset(width / 2, -70), Px.gold, 24, 1.35,
          banner: true));
    });
    _at(c, () {
      _shake = 4;
      _rings.add(_Ring(hero.middle, 40, 0.4, _artColor));
      _fx
        ..add(GroundWave(hero.x, 50, _artColor.withValues(alpha: 0.8)))
        ..add(FocusLines(
            () => hero.middle, 0.5, _artColor.withValues(alpha: 0.6)));
      for (var i = 0; i < 18; i++) {
        _rise(hero, _artColor);
      }
    });
    switch (art) {
      case Art.orc:
        _at(c + 0.1, () {
          hero.body.begin(Motion.roar, 1.0);
          hero.body.shout = true;
        });
        _at(c + 0.5, () {
          Audio.play(Sfx.artRoar);
          _shake = 7;
          for (var i = 0; i < 3; i++) {
            _rings.add(_Ring(hero.world(hero.body.mouth), 40.0 + i * 22,
                0.4 + i * 0.12, const Color(0xFFE58A5A)));
          }
          foe.shove(6);
        });
        _at(c + 1.05, () => hero.body.shout = false);
        return c + 1.1;
      case Art.royalHeir:
        _at(c + 0.1, () {
          hero.body.begin(Motion.command, 1.1);
          Audio.play(Sfx.artCommand);
        });
        return c + 0.5;
      case Art.mercenary:
        _at(c + 0.25, () {
          hero.body.begin(Motion.command, 0.7);
          Audio.play(Sfx.artDirt);
        });
        _at(c + 0.52, () {
          for (var i = 0; i < 34; i++) {
            motes.add(Mote(
                hero.middle + const Offset(12, -2),
                Offset(150 + _r.nextDouble() * 90, -60 + _r.nextDouble() * 60),
                0.5,
                i.isEven ? const Color(0xFF9A8054) : const Color(0xFF6B5636),
                fall: 160));
          }
        });
        _at(c + 0.72, () {
          foe.body.begin(Motion.hurt, 0.4);
          foe.body.stance = Stance.dazed;
        });
        return c + 0.9;
      case Art.demon:
        _at(c + 0.1, () {
          hero.body.begin(Motion.command, 1.2);
          Audio.play(Sfx.artFire);
        });
        return c + 0.45;
      case Art.dwarf:
        _at(c + 0.2, () {
          Audio.play(Sfx.artStone);
          _shake = 3;
          for (var i = 0; i < 16; i++) {
            motes.add(Mote(
                Offset(hero.x + _r.nextDouble() * 24 - 12, 0),
                Offset(_r.nextDouble() * 20 - 10, -60 - _r.nextDouble() * 60),
                0.8,
                i.isEven ? const Color(0xFF8C8791) : const Color(0xFF6A6470),
                size: 2,
                fall: 180));
          }
        });
        return c + 0.55;
      case Art.elf:
        _at(c + 0.35, () => Audio.play(Sfx.artFlurry));
        return c + 0.45;
      case Art.vampire || Art.wanderer || Art.civilian:
        _at(c + 0.35, () => Audio.play(Sfx.artStrike));
        return c + 0.45;
    }
  }

  Color get _artColor => switch (battle.art) {
        Art.demon || Art.orc => const Color(0xFFE07B2E),
        Art.vampire => const Color(0xFFC4453A),
        Art.elf => const Color(0xFFC2D08A),
        Art.dwarf || Art.mercenary => const Color(0xFFA9A5A0),
        _ => Px.gold,
      };

  /// The two that never touch.
  double _farArt(Beat b, double c, {required bool ends}) {
    if (battle.art == Art.demon) {
      for (var i = 0; i < (b.knack ? 10 : 26); i++) {
        _at(c + i * 0.016, () {
          for (var k = 0; k < 4; k++) {
            motes.add(Mote(
                Offset(foe.x + _r.nextDouble() * 20 - 10, -_r.nextDouble() * 4),
                Offset(_r.nextDouble() * 16 - 8, -90 - _r.nextDouble() * 90),
                0.35 + _r.nextDouble() * 0.35,
                const [
                  Color(0xFFFFE9A0),
                  Color(0xFFF0A040),
                  Color(0xFFE07B2E),
                  Color(0xFFB03A2A)
                ][k],
                size: k < 2 ? 2 : 3,
                fall: -30));
          }
        });
      }
    }
    final hit = c + 0.18;
    _at(hit, () {
      if (battle.art == Art.royalHeir) {
        _rings
          ..add(_Ring(foe.middle, 40, 0.5, Px.gold))
          ..add(_Ring(foe.middle, 26, 0.4, Px.vellum));
      }
      onBeat(b);
      foe.flare(_artColor, 0.3);
      _strikeFrame(0.16);
      _look(foe.middle, 0.16);
      _fx
        ..add(ImpactStar(foe.middle, 36, _artColor, life: 0.24))
        ..add(Rays(foe.middle, 64, _artColor, n: 20, life: 0.42))
        ..add(FocusLines(() => foe.middle, 0.5, const Color(0x99FFFFFF)))
        ..add(GroundWave(foe.x, 56, _artColor.withValues(alpha: 0.8)))
        ..add(Crack(foe.x, 26));
      _debris(foe.x, 18);
      _say(foe, '${b.amount}', Px.gold, big: true);
      _shake = b.knack ? 4 : 9;
      if (ends) {
        _fell(foe, hard: true);
        _slow = 0.8;
      } else {
        foe.body.begin(Motion.hurtHard, 0.7);
        if (battle.art == Art.royalHeir) foe.body.stance = Stance.dazed;
        _voice(foe);
      }
      HapticFeedback.heavyImpact();
    });
    return hit + 0.55;
  }

  void _artLands(Offset where) {
    _burst(where, 26, _artColor, speed: 90, life: 0.6);
    _rings.add(_Ring(where, 34, 0.35, _artColor));
  }

  void _drain() {
    for (var i = 0; i < 40; i++) {
      motes.add(Mote(
          foe.middle +
              Offset(_r.nextDouble() * 12 - 6, _r.nextDouble() * 14 - 7),
          Offset(_r.nextDouble() * 60 - 30, -50 + _r.nextDouble() * 60),
          0.45 + _r.nextDouble() * 0.35,
          i % 3 == 0 ? const Color(0xFFE05A50) : const Color(0xFF9A2430),
          size: i % 4 == 0 ? 2 : 1,
          fall: 0,
          to: () => hero.middle));
    }
  }

  // ------------------------------------------------------------ the loud part

  void _look(Offset at, double close) {
    _eye = at;
    _zoom = max(_zoom, close);
  }

  /// The world stops, white then black, with everyone cut out of it. One
  /// change of light a blow: enough to feel, not enough to strobe.
  void _strikeFrame(double secs) {
    _impact = _impactLong;
    _stop = max(_stop, secs);
    Audio.play(Sfx.heavy, volume: 0.9, pitch: 0.75);
  }

  /// The mark a weapon leaves in the air where it lands.
  void _slash(Fighter by, Offset where, Hold? hold, Color c,
      {required bool hard}) {
    final side = by.side;
    switch (hold) {
      case null || Hold.bow || Hold.staff || Hold.wand || Hold.fist:
        return;
      case Hold.spear || Hold.dagger:
        // A thrust goes through and out the other side.
        final d = Offset(side * (hard ? 46.0 : 30.0), 0);
        _fx.add(Thrust(where - d, where + d * 1.2, hard ? 9 : 5, c));
      default:
        _fx.add(Crescent(where - Offset(side * 16.0, 0), hard ? 34 : 24,
            side > 0 ? 0.0 : pi, c,
            turn: _swings.isEven || hard ? side : -side,
            sweep: hard ? 3.0 : 2.4,
            life: hard ? 0.36 : 0.26));
    }
  }

  void _debris(double x, int n) {
    for (var i = 0; i < n; i++) {
      motes.add(Mote(
          Offset(x + _r.nextDouble() * 34 - 17, 0),
          Offset(_r.nextDouble() * 70 - 35, -70 - _r.nextDouble() * 120),
          0.6 + _r.nextDouble() * 0.5,
          i.isEven ? const Color(0xFF6B5E4E) : const Color(0xFF453B38),
          size: 1.0 + _r.nextInt(3),
          fall: 330));
    }
  }

  /// Light drawn in from all round before something is let go.
  void _gather(Fighter who, Color c, double secs) {
    for (var i = 0; i < 22; i++) {
      final a = _r.nextDouble() * 2 * pi, far = 26 + _r.nextDouble() * 26;
      motes.add(Mote(
          who.middle + Offset(cos(a), sin(a)) * far,
          Offset(-sin(a), cos(a)) * 26,
          secs * (0.6 + _r.nextDouble() * 0.5),
          i % 3 == 0 ? Px.vellum : c,
          size: i % 4 == 0 ? 2 : 1,
          fall: 0,
          to: () => who.middle));
    }
  }

  /// How brightly someone burns, and in what colour.
  (double, Color) _auraOf(Fighter f) {
    if (f.down || f.gone || f.back > 0 || still) return (0, f.auraColor);
    final (level, color) = f == hero
        ? _arting
            ? (1.0, _artColor)
            : rage > 0
                ? (0.75, const Color(0xFFE0502E))
                : _artReady
                    ? (0.5, Px.gold)
                    : (0.0, f.auraColor)
        : _charging
            ? (1.0, const Color(0xFFD23A2E))
            : frenzied || second
                ? (0.7, const Color(0xFFC4453A))
                : f.body.stance == Stance.windup && !playing
                    ? (0.45, const Color(0xFFD23A2E))
                    : f.voice == Voice.wraith
                        ? (0.35, const Color(0xFF7A4A9A))
                        : (0.0, f.auraColor);
    f.auraColor = color;
    return (level, color);
  }

  // ------------------------------------------------------- blood and sparks

  void _burst(Offset at, int n, Color c,
      {double speed = 60, double life = 0.45, double fall = 140}) {
    for (var i = 0; i < n; i++) {
      final a = _r.nextDouble() * 2 * pi, v = speed * (0.3 + _r.nextDouble());
      motes.add(Mote(
          at, Offset(cos(a), sin(a)) * v, life * (0.5 + _r.nextDouble()), c,
          fall: fall));
    }
  }

  void _wound(Fighter who, int n, {required double away}) {
    final dry = who.voice == Voice.wraith;
    for (var i = 0; i < n; i++) {
      motes.add(Mote(
          who.middle,
          Offset(
              away * (10 + _r.nextDouble() * 90), -70 + _r.nextDouble() * 80),
          dry ? 0.7 : 2.2,
          dry
              ? (i.isEven ? const Color(0xFF7A4A9A) : const Color(0xFF3B3148))
              : (i % 3 == 0
                  ? const Color(0xFFC4453A)
                  : const Color(0xFF7E1F2A)),
          size: i % 5 == 0 ? 2 : 1,
          fall: dry ? -20 : 260,
          stains: !dry));
    }
  }

  void _bleed(Fighter who, int n) {
    for (var i = 0; i < n; i++) {
      motes.add(Mote(who.middle + Offset(_r.nextDouble() * 6 - 3, 0),
          Offset(_r.nextDouble() * 16 - 8, -10), 1.6, const Color(0xFF9A2430),
          fall: 220, stains: true));
    }
  }

  void _spark(Fighter who, int n) {
    final at = who.middle + Offset(who.side * 10, -6);
    for (var i = 0; i < n; i++) {
      final a = _r.nextDouble() * 2 * pi;
      motes.add(Mote(
          at,
          Offset(cos(a), sin(a) - 0.4) * (50 + _r.nextDouble() * 110),
          0.18 + _r.nextDouble() * 0.3,
          i.isEven ? const Color(0xFFFFE9A0) : const Color(0xFFF0A040),
          fall: 160));
    }
    _rings.add(_Ring(at, 9, 0.12, Px.vellum, cross: true));
  }

  void _dust(Fighter who, int n) {
    for (var i = 0; i < n; i++) {
      motes.add(Mote(
          Offset(who.x + _r.nextDouble() * 14 - 7, -1),
          Offset(_r.nextDouble() * 30 - 15, -6 - _r.nextDouble() * 14),
          0.35 + _r.nextDouble() * 0.3,
          const Color(0x99B8A98A),
          size: 2,
          fall: -4));
    }
  }

  void _rise(Fighter who, Color c) => motes.add(Mote(
      Offset(who.x + _r.nextDouble() * 18 - 9, -_r.nextDouble() * 30),
      Offset(_r.nextDouble() * 6 - 3, -18 - _r.nextDouble() * 22),
      0.5 + _r.nextDouble() * 0.5,
      c,
      fall: 0));

  void _say(Fighter who, String text, Color c,
      {bool big = false, bool small = false}) {
    // Over her head, not over the middle of her: that is off the page.
    final over =
        who.body is DragonBody ? Offset(who.x - 38, -66) : Offset(who.x, -54);
    // Two things said over the same head do not sit on each other.
    final crowded = floats
        .where(
            (f) => !f.banner && f.age < 0.8 && (f.at.dx - over.dx).abs() < 16)
        .length;
    floats.add(FloatText(
        text,
        over - Offset(0, crowded * 9),
        c,
        big
            ? 34
            : small
                ? 16
                : 25,
        big ? 1.15 : 0.95));
  }

  // ------------------------------------------------------------- the throat

  Sfx _throat(Fighter f, bool attack, {bool dies = false}) => switch (f.voice) {
        Voice.man => dies
            ? Sfx.mDie
            : attack
                ? Sfx.mAttack
                : Sfx.mHurt,
        Voice.woman => dies
            ? Sfx.fDie
            : attack
                ? Sfx.fAttack
                : Sfx.fHurt,
        Voice.foe => dies
            ? Sfx.foeDie
            : attack
                ? Sfx.foeAttack
                : Sfx.foeHurt,
        Voice.beast => dies
            ? Sfx.beastDie
            : attack
                ? Sfx.beastGrowl
                : Sfx.beastHurt,
        Voice.dragon => dies
            ? Sfx.dragonDie
            : attack
                ? Sfx.dragonRoar
                : Sfx.dragonHurt,
        Voice.wraith => dies
            ? Sfx.wraithDie
            : attack
                ? Sfx.wraithAttack
                : Sfx.wraithHurt,
      };

  void _voice(Fighter f, {bool attack = false, bool dies = false}) =>
      Audio.play(_throat(f, attack, dies: dies),
          volume: 0.8, pan: f.side * -0.35);

  /// With motion turned off a turn is still heard.
  void _plainSound(Beat b) {
    switch (b.kind) {
      case BeatKind.heroBlow:
        Audio.play(b.outcome == Outcome.hit ? Sfx.hitBlade : Sfx.clang);
      case BeatKind.foeBlow:
        Audio.later(const Duration(milliseconds: 350),
            b.outcome == Outcome.hit ? _throat(hero, false) : Sfx.block);
      case BeatKind.salve:
        Audio.play(Sfx.heal);
      case BeatKind.foeFalls || BeatKind.rout:
        Audio.later(const Duration(milliseconds: 400), Sfx.victory);
      case BeatKind.heroFalls:
        Audio.later(const Duration(milliseconds: 400), Sfx.defeat);
      default:
    }
  }

  // --------------------------------------------------------------- painting

  void paint(Canvas canvas, Size size, double px, double floor) {
    Offset p(Offset o) => Offset(o.dx * px, floor + o.dy * px);
    final paint = Paint()..isAntiAlias = false;
    void cell(double x, double y, double s, Color c) {
      paint.color = c;
      canvas.drawRect(
          Rect.fromLTWH(x.floorToDouble() * px, floor + y.floorToDouble() * px,
              s * px, s * px),
          paint);
    }

    final ink = Ink(canvas, size, px, floor);
    if (_impact > 0) {
      _paintImpact(ink, px, floor);
      return;
    }
    if (_dim > 0.01) {
      canvas.drawRect(
          Rect.fromLTWH(-50, -50, size.width + 100, size.height + 100),
          Paint()..color = Px.ink.withValues(alpha: _dim));
    }
    for (final f in _fx.where((f) => f.under)) {
      f.paint(ink);
    }
    for (final f in [foe, hero]) {
      aura(ink, Offset(f.x, 0), f.body.middle.dy * -1.8, f.aura, f.auraColor,
          now);
    }
    for (final f in all) {
      if (f.gone) continue;
      // The shadow narrows as they leave the ground.
      final w = f.body is DragonBody
          ? 36.0
          : f.down
              ? 24.0
              : 12.0;
      for (var y = 0; y < 3; y++) {
        final half = (w * (y == 1 ? 1 : 0.8)).floorToDouble();
        paint.color = Px.ink.withValues(alpha: 0.32);
        canvas.drawRect(
            Rect.fromLTWH((f.x - half) * px, floor + (y - 1 - f.back) * px,
                half * 2 * px, px),
            paint);
      }
    }
    // Stains lie under everyone.
    for (final m in motes.where((m) => m.landed)) {
      final a = (1 - m.age / m.life).clamp(0.0, 1.0);
      cell(m.at.dx, m.at.dy, m.size, m.color.withValues(alpha: m.color.a * a));
      cell(m.at.dx + 1, m.at.dy, 1,
          m.color.withValues(alpha: m.color.a * a * 0.6));
    }
    for (final g in _ghosts) {
      paintFigure(canvas, g.art, Offset(g.x * px, floor), px,
          flip: g.flip,
          flash: g.color,
          flashAmount: 0.75,
          opacity: 0.45 * (1 - g.age / 0.3));
    }
    for (final f in all) {
      if (f.gone) continue;
      final behind = f.back > 0;
      paintFigure(
        canvas,
        f.body.art,
        Offset(f.x * px, floor - f.back * px),
        px,
        flip: f.flipped,
        flash: behind
            ? Px.ink
            : f.flash > 0
                ? f.flashColor
                : frenzied && f == foe && !f.down
                    ? const Color(0xFFC4453A)
                    : f == hero && stone > 0
                        ? const Color(0xFFA9A5A0)
                        : null,
        flashAmount: behind
            ? 0.45
            : f.flash > 0
                ? 0.85
                : f == foe
                    ? 0.12 + 0.1 * sin(now * 9)
                    : 0.45,
      );
      if (!behind) _paintTrail(canvas, f, px, floor);
    }
    final shot = _shot;
    if (shot != null) _paintShot(canvas, shot, px, floor);
    for (final m in motes.where((m) => !m.landed)) {
      final a = (1 - m.age / m.life).clamp(0.0, 1.0);
      cell(m.at.dx, m.at.dy, m.size,
          m.color.withValues(alpha: m.color.a * (a > 0.4 ? 1 : a / 0.4)));
    }
    for (final g in _rings) {
      g.paint(cell);
    }
    for (final f in _fx.where((f) => !f.under)) {
      f.paint(ink);
    }
    _cutIn?.paint(ink);
    for (final f in floats) {
      f.paint(canvas, p(f.at), px, size);
    }
  }

  void _paintImpact(Ink ink, double px, double floor) {
    final light = _impact > _impactLong * 0.45;
    const white = Color(0xFFFBF6E8);
    final ground = light ? white : Px.ink, figure = light ? Px.ink : white;
    ink.flood(ground);
    focusLines(ink, _eye, figure, seed: light ? 3 : 8, strength: 1.2);
    for (final f in all) {
      if (f.gone) continue;
      paintFigure(
          ink.canvas, f.body.art, Offset(f.x * px, floor - f.back * px), px,
          flip: f.flipped, flash: figure);
    }
    for (final f in _fx.where((f) => !f.under)) {
      f.paint(ink);
    }
  }

  void _paintTrail(Canvas canvas, Fighter f, double px, double floor) {
    final arc = f.body.trail();
    if (arc.isEmpty) return;
    final body = f.body;
    final glow = body is PersonBody ? body.look.glow : null;
    final color = glow == null ? const Color(0xFFF3EEDD) : Color(glow);
    final paint = Paint()..isAntiAlias = false;
    final seen = <int>{};
    for (var i = arc.length - 1; i > 0; i--) {
      final (a0, a1) = arc[i];
      final (b0, b1) = arc[i - 1];
      final steps = max(1, ((a1 - b1).distance * 1.6).ceil());
      for (var s = 0; s < steps; s++) {
        final t = s / steps;
        final near = Offset.lerp(a0, b0, t)!, far = Offset.lerp(a1, b1, t)!;
        final age = 1 - (i - t) / arc.length;
        final n = ((far - near).distance * 1.5).ceil();
        for (var k = 0; k <= n; k++) {
          final u = k / max(1, n);
          // Thin at the old end: only the edge leaves light behind.
          if (u < age * 0.9) continue;
          final q = f.world(Offset.lerp(near, far, u)!);
          final x = q.dx.floor(), y = q.dy.floor();
          if (!seen.add(x * 4096 + y)) continue;
          paint.color = color.withValues(
              alpha: (1.1 * (1 - age) * (0.3 + 0.7 * u)).clamp(0.0, 1.0));
          canvas.drawRect(Rect.fromLTWH(x * px, floor + y * px, px, px), paint);
        }
      }
    }
  }

  void _paintShot(Canvas canvas, Shot s, double px, double floor) {
    final paint = Paint()..isAntiAlias = false;
    void cell(Offset o, double size, Color c) {
      paint.color = c;
      canvas.drawRect(
          Rect.fromLTWH(
              (o.dx - size / 2).floorToDouble() * px,
              floor + (o.dy - size / 2).floorToDouble() * px,
              size * px,
              size * px),
          paint);
    }

    final d = (s.to - s.from) / max(1, (s.to - s.from).distance);
    if (s.lob > 0) {
      cell(s.at, 5, s.color);
      cell(s.at - const Offset(1, 1), 2, Px.vellum);
      cell(s.at - const Offset(0, 4), 2, Px.ink);
    } else if (s.magic) {
      for (var i = 6; i >= 0; i--) {
        cell(s.at - d * (i * 3.0), i == 0 ? 5 : 4 - i * 0.45,
            (i == 0 ? Px.vellum : s.color).withValues(alpha: 1 - i * 0.13));
      }
    } else {
      for (var i = 0; i < 15; i++) {
        cell(
            s.at - d * i.toDouble(),
            1,
            i < 3
                ? const Color(0xFFDDE3EA)
                : i > 11
                    ? Px.oxblood
                    : const Color(0xFFC9A46A));
      }
    }
  }
}

enum Voice { man, woman, foe, beast, wraith, dragon }

/// One body with a place to be.
class Fighter {
  final Body body;

  /// 1 faces right, -1 faces left.
  final int side;
  final Voice voice;
  double x = 0, home = 0, back = 0;
  bool turned = false, gone = false, down = false;

  /// Leaves after-images while it moves.
  bool haunt = false;
  double echo = 0;

  /// How brightly they burn just now, 0 to 1.
  double aura = 0;
  Color auraColor = Px.gold;
  double flash = 0;
  Color flashColor = Px.vellum;

  double _x0 = 0, _x1 = 0, _t = 1, _secs = 1, _push = 0;
  VoidCallback? _then;

  Fighter(this.body, this.side, {required this.voice});

  bool get flipped => (side < 0) != turned;
  Offset get middle => world(body.middle);
  Offset world(Offset o) => Offset(x + (flipped ? -o.dx : o.dx), o.dy - back);

  void move(double to, double secs, [VoidCallback? then]) {
    _x0 = x;
    _x1 = to;
    _t = 0;
    _secs = secs;
    _then = then;
  }

  /// Knocked back a little, and brought home by the next move or by
  /// itself.
  void shove(double by) => _push += by;

  void flare(Color c, double secs) {
    flashColor = c;
    flash = secs;
  }

  void update(double dt) {
    final before = x;
    if (_t < 1) {
      _t = min(1, _t + dt / _secs);
      final e = _t * _t * (3 - 2 * _t);
      x = _x0 + (_x1 - _x0) * e;
      if (_t >= 1) {
        final then = _then;
        _then = null;
        then?.call();
      }
    } else if (_push.abs() > 0.2) {
      final part = _push * min(1, dt * 14);
      x += part;
      _push -= part;
    } else if (!down && !gone && !turned && (x - home).abs() > 0.5) {
      x += (home - x) * min(1, dt * 5);
    }
    if (dt > 0) {
      final speed = (x - before) / dt / 90;
      body.drift +=
          ((speed * (flipped ? -1 : 1)).clamp(-1.0, 1.0) - body.drift) *
              min(1, dt * 12);
    }
    flash = max(0, flash - dt);
    body.update(dt);
    body.render();
  }
}

/// A speck: blood, spark, dust, ember.
class Mote {
  Offset at, v;
  final double life, size, fall;
  final Color color;
  final bool stains;

  /// Drawn toward somewhere, more and more as it ages.
  final Offset Function()? to;
  double age = 0;
  bool landed = false;
  final double _floor = Random().nextDouble() * 5 - 1;
  Mote(this.at, this.v, this.life, this.color,
      {this.size = 1, this.fall = 140, this.stains = false, this.to});

  void update(double dt) {
    age += dt;
    if (landed) return;
    final to = this.to;
    if (to != null) {
      final k = age / life;
      at = Offset.lerp(at + v * dt, to(), min(1, k * k * dt * 22))!;
      return;
    }
    v = Offset(v.dx * (1 - dt * 1.5), v.dy + fall * dt);
    at += v * dt;
    if (fall > 0 && at.dy >= _floor) {
      at = Offset(at.dx, _floor);
      if (stains) {
        landed = true;
      } else {
        v = Offset(v.dx * 0.5, -v.dy * 0.35);
      }
    }
  }
}

class _Ghost {
  final Canvas2 art;
  final double x;
  final bool flip;
  final Color color;
  double age = 0;
  _Ghost(this.art, this.x, this.flip, this.color);
}

/// A close-up slashed across the arena: the face of whoever is about to
/// do something about it.
class _CutIn {
  static const life = 0.85;
  final Fighter who;
  final Color color;
  double age = 0;
  _CutIn(this.who, this.color);

  void paint(Ink ink) {
    final open = min(1.0, min(age / 0.1, (life - age) / 0.12));
    final side = who.side;
    // Right across the middle of what can be seen, and leaning.
    final mid = ink.top * 0.52, half = 19.0 * open, lean = side * -7.0;
    List<Offset> band(double h) => [
          Offset(ink.left, mid - h - lean),
          Offset(ink.right, mid - h + lean),
          Offset(ink.right, mid + h + lean),
          Offset(ink.left, mid + h - lean),
        ];
    ink.poly(band(half + 3), const Color(0xFFFBF6E8));
    ink.poly(band(half + 1), color);
    ink.poly(band(half), Color.lerp(Px.ink, color, 0.22)!);
    if (open < 0.3) return;
    final canvas = ink.canvas;
    canvas.save();
    canvas.clipPath(
        Path()
          ..addPolygon([
            for (final p in band(half))
              Offset(p.dx * ink.px, ink.floor + p.dy * ink.px)
          ], true),
        doAntiAlias: false);
    speedLines(ink, side, age, Color.lerp(color, Px.vellum, 0.3)!,
        seed: 5, top: mid - half - 8, bottom: mid + half + 8, n: 34);
    // The face slides in fast and then hardly moves.
    const big = 3.0;
    final inn = 1 - pow(1 - min(1.0, age / 0.2), 3).toDouble();
    final centre = (ink.left + ink.right) / 2;
    final x = centre - side * ((1 - inn) * 110 + 4 - age * 9);
    final face = who.body.mouth;
    final flip = side < 0;
    paintFigure(
        canvas,
        who.body.art,
        Offset((x - (flip ? -face.dx : face.dx) * big) * ink.px,
            ink.floor + (mid + 3 - face.dy * big) * ink.px),
        ink.px * big,
        flip: flip);
    canvas.restore();
    // The glint that means it.
    if (age > 0.28 && age < 0.5) {
      final t = (age - 0.28) / 0.22, r = 16 * sin(t * pi);
      final eye = Offset(x - side * 1.5, mid + 1);
      ink
        ..sliver(eye - Offset(r * 1.6, 0), eye + Offset(r * 1.6, 0), 3,
            const Color(0xFFFFFFFF))
        ..sliver(
            eye - Offset(0, r), eye + Offset(0, r), 3, const Color(0xFFFFFFFF));
    }
  }
}

/// A ring that opens, a star where steel met something, or a claw mark.
class _Ring {
  final Offset at;
  final double size, life, slant;
  final Color color;
  final bool cross, claw;
  double age = 0;
  _Ring(this.at, this.size, this.life, this.color,
      {this.cross = false, this.claw = false, this.slant = 0});

  void paint(void Function(double x, double y, double s, Color c) cell) {
    final t = (age / life).clamp(0.0, 1.0);
    if (claw) {
      final n = (size * 2 * min(1, t * 2.5)).round();
      for (var i = 0; i < n; i++) {
        final u = i - size;
        cell(at.dx - u * 0.45, at.dy + u, i > 2 && i < size * 2 - 3 ? 2 : 1,
            color.withValues(alpha: 1 - t));
      }
      return;
    }
    if (cross) {
      final r = size * (0.5 + 0.5 * t);
      for (var arm = 0; arm < 4; arm++) {
        final a = arm * pi / 2 + slant * pi / 2;
        final long = arm.isEven ? r : r * 0.55;
        for (var i = 0.0; i < long; i++) {
          cell(at.dx + cos(a) * i, at.dy + sin(a) * i, i < long * 0.35 ? 2 : 1,
              color.withValues(alpha: 1 - t * 0.7));
        }
      }
      return;
    }
    final r = size * (1 - (1 - t) * (1 - t));
    final n = max(8, (r * 5).round());
    for (var i = 0; i < n; i++) {
      final a = i / n * 2 * pi;
      cell(at.dx + cos(a) * r, at.dy + sin(a) * r, t < 0.4 ? 2 : 1,
          color.withValues(alpha: (1 - t) * 0.8));
    }
  }
}

/// An arrow, or a wand's bolt of light.
class Shot {
  final Offset from, to;
  final double life;
  final bool magic;
  final Color color;

  /// How high it is thrown; nothing but a pot or a flask is.
  final double lob;
  double age = 0;
  Shot(this.from, this.to, this.life,
      {this.magic = false, required this.color, this.lob = 0});
  Offset get at {
    final t = (age / life).clamp(0.0, 1.0);
    return Offset.lerp(from, to, t)! - Offset(0, sin(t * pi) * lob);
  }
}

/// A number or a word that rises off a fighter; a [banner] stands across
/// the arena instead.
class FloatText {
  final String text;
  final Offset at;
  final Color color;
  final double size, life;
  final bool banner;
  double age = 0;
  FloatText(this.text, this.at, this.color, this.size, this.life,
      {this.banner = false});

  late final _ink = TextPainter(
    text: TextSpan(
        text: text,
        style: Px.title(size, color)
            .copyWith(fontWeight: FontWeight.w700, shadows: const [
          Shadow(color: Px.ink, offset: Offset(2, 2)),
          Shadow(color: Px.ink, offset: Offset(-1.5, -1.5)),
          Shadow(color: Px.ink, offset: Offset(1.5, -1.5)),
          Shadow(color: Px.ink, offset: Offset(-1.5, 1.5)),
        ])),
    textDirection: TextDirection.ltr,
  )..layout();

  void paint(Canvas canvas, Offset at, double px, Size arena) {
    final t = age / life;
    final fade = t < 0.7 ? 1.0 : (1 - t) / 0.3;
    if (fade <= 0) return;
    // It lands big and settles: a stamp, not a label.
    final scale = age < 0.12 ? 1.8 - age / 0.12 * 0.8 : 1.0;
    final rise = banner ? 0.0 : 14 * (1 - pow(1 - t, 2)) * px / 3;
    var x = at.dx, y = at.dy - rise;
    final half = _ink.width / 2;
    // Kept inside the arena, unless there is no room to keep it in.
    if (half * 2 + 8 < arena.width) {
      x = x.clamp(half + 4, arena.width - half - 4);
    }
    y = max(min(y, arena.height), _ink.height);
    canvas.save();
    canvas.translate(x, y);
    canvas.scale(scale);
    if (fade < 1) {
      canvas.saveLayer(
          Rect.fromCenter(
              center: Offset.zero,
              width: half * 2 + 12,
              height: _ink.height * 2 + 12),
          Paint()..color = Colors.white.withValues(alpha: fade));
    }
    _ink.paint(canvas, Offset(-half, -_ink.height / 2));
    if (fade < 1) canvas.restore();
    canvas.restore();
  }
}
