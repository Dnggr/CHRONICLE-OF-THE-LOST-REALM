import 'dart:math';
import 'dart:ui';

import 'look.dart';
import 'rig.dart';

/// Heads, 11 wide, facing right, the jaw's middle at (5, 9). S skin,
/// s its shadow, d deeper; H hair, h its shadow, L its light; w white of
/// the eye, k the eye, b brow, m mouth.
const _face = [
  '...sSSSS...',
  '..sSSLLSS..',
  '.dsSSSSSSS.',
  '.dsSSSSSSS.',
  '.dsSSSSbbS.',
  '.dsdSSSwkS.',
  '..dsSSSSSSS',
  '..dssSSSSS.',
  '...dsSSmm..',
  '...ddsSSS..',
  '....ddd....',
];
const _shortHair = [
  '...HHHHH...',
  '..HHLLLHH..',
  '.hHHHLHHHH.',
  '.hHHHH.....',
  '.hHH.......',
  '.hh........',
  '..h........',
];
const _longHair = [
  '...HHHHH...',
  '..HHLLLHHH.',
  '.hHHHLHHHH.',
  '.hHHHHH.HH.',
  '.hHHHH.....',
  '.hHHH......',
  '.hHH.......',
  '.hHH.......',
  '..hH.......',
];
const _beard = [
  '...........',
  '...........',
  '...........',
  '...........',
  '...........',
  '...........',
  '...h.......',
  '...hHHHHH..',
  '...hHHmmH..',
  '...hHHHHH..',
  '....hHHH...',
  '.....hH....',
];
const _longBeard = [
  '...........',
  '...........',
  '...........',
  '...........',
  '...........',
  '...........',
  '...hH......',
  '...hHHHHHH.',
  '..hHHLmmHH.',
  '..hHHLHHHH.',
  '..hHHLHHH..',
  '...hHLHHH..',
  '...hHHHH...',
  '....hHH....',
  '.....h.....',
];
const _helm = [
  '...MMMMM...',
  '..MMLLMMM..',
  '.mMMLMMMMM.',
  '.mMMMMMMMM.',
  '.mmmmmmmmmm',
  '.mM.....M..',
  '.mM.....M..',
  '.mM........',
  '..m........',
];
const _kettle = [
  '....MMMM...',
  '...MLLMMM..',
  '..mMLMMMMM.',
  'mmMMMMMMMMMM',
  '.mmmmmmmmmm',
  '.m.........',
  '..m........',
];
const _plume = [
  '..rRR......',
  '.rRRRR.....',
  'rRRMMMMM...',
  'rR.MLLMMM..',
  'r.mMLMMMMM.',
  '..mMMMMMMM.',
  '..mmmmmmmmm',
  '..mM.....M.',
  '..mM.......',
  '..mMM......',
  '...mM......',
];
const _legion = [
  '..M.MMMM.M.',
  '..MMMLMMMM.',
  '.mMMLLMMMM.',
  '.mMMMLMMMMM',
  '.mMMMMMMMMM',
  '.mMMMkkGGG.',
  '.mMMMMMkkM.',
  '.mmMMMMMMM.',
  '..mMMMMMM..',
  '..mmMMMM...',
  '...mmMM....',
];
const _hood = [
  '...HHHHH...',
  '..HHLLHHHH.',
  '.hHHLHHHHHH',
  'hHHHHHhhhhH',
  'hHHHHh....h',
  'hHHHh......',
  'hHHHh......',
  'hHHHHh.....',
  '.hHHHHh....',
  '.hHHHHHHh..',
  'hHHHHHHHHh.',
];
const _cap = [
  '..HHHHHH...',
  '.HHLLHHHHH.',
  '.hHHHHHHHHH',
  '.hhhhhhhhhhh',
];
const _bandana = [
  '...TTTTT...',
  '..TTTTTTT..',
  '.tTTTTTTTT.',
  'ttttttttt..',
  'Tt.........',
  't.t........',
];
const _crown = [
  '..Y.Y.Y.Y..',
  '..YyYrYyY..',
  '..yyyyyyy..',
];
const _horns = [
  'E........E.',
  'Ee......eE.',
  '.Ee....eE..',
  '..EE..EE...',
];

/// Draws people. One buffer each, reused every frame.
class PersonPainter {
  final Look look;
  final art = Canvas2();
  late Joints joints;

  /// The cloak and hair trail behind movement: -1..1, set by the arena.
  double drift = 0;
  double time = 0;

  PersonPainter(this.look);

  double get reach => switch (look.hold) {
        Hold.fist => 3,
        Hold.dagger => 10,
        Hold.sword || Hold.falchion => 22,
        Hold.axe || Hold.club => 18,
        Hold.billhook => 22,
        Hold.spear => 28,
        Hold.halberd => 30,
        Hold.bow => 4,
        Hold.staff => 20,
        Hold.wand => 11,
        Hold.chain => 20,
      };

  /// The far end of what is in the hand, for trails and sparks.
  Offset get tip =>
      joints.nHand +
      Offset(sin(joints.weapon), cos(joints.weapon)) * (reach * look.height);

  void draw(Pose pose, {bool shut = false, bool shout = false}) {
    final l = look;
    final j = joints = Joints(pose, height: l.height, width: l.bulk);
    final b = l.bulk, k = l.height;
    final c = art..clear();
    final fallen = pose.roll.abs() > 40;

    // ---- behind the body
    final cloak = l.cloak;
    if (cloak != null) {
      final sway = drift * 9 + sin(time * 2.1) * 1.2;
      final top = j.neck + (j.chest - j.neck) * 0.25;
      final down = j.pelvis +
          (j.pelvis - j.chest) * (fallen ? 0.2 : 0.9) +
          Offset(-3.5 - sway, 0);
      c.part(() => c.limb(top, down, 4.6 * b, 6.4 * b, cloak,
          paint: (t, s, shade) => ((s * 5 + t * 2).floor().isOdd && t > 0.25)
              ? cloak[max(0, shade - 1)]
              : t > 0.93
                  ? cloak[0]
                  : null));
    }
    if (l.hairStyle == Hair.long || l.hairStyle == Hair.tail) {
      final from = j.head + Offset(-3.4, l.hairStyle == Hair.tail ? -2 : 0);
      final to = from +
          Offset(-2.5 - drift * 7 - sin(time * 2.4),
              (l.hairStyle == Hair.tail ? 9 : 11) * k);
      if (!fallen) {
        c.part(() => c.limb(from, to, 2.4, 1.3, l.hair));
      }
    }

    // ---- the far side, in shadow
    _arm(j.fShoulder, j.fElbow, j.fHand, far: true);
    if (l.twin) {
      _weapon(j.fHand, j.weapon + 0.35, Hold.dagger, far: true);
    }
    if (l.hold == Hold.bow) _bow(j, pose);
    if (l.book) _book(j.fHand);
    if (l.shield) _shield(j.fHand);
    _leg(j.fHip, j.fKnee, j.fFoot, pose.fShin, pose.roll, far: true);

    // ---- the body
    _leg(j.nHip, j.nKnee, j.nFoot, pose.nShin, pose.roll);
    _torso(j);
    _head(j, pose, shut, shout);

    // ---- the near side
    if (l.hold != Hold.bow && l.hold != Hold.fist) {
      _weapon(j.nHand, j.weapon, l.hold);
    }
    _arm(j.nShoulder, j.nElbow, j.nHand);
    if (l.shoulders) {
      c.part(() => c.limb(
          j.nShoulder + const Offset(-0.5, -0.5),
          j.nShoulder + (j.nElbow - j.nShoulder) * 0.35,
          3.5 * b,
          2.8 * b,
          l.metal));
    }
    c.outline();
    if (l.glow != null) _shine(j, pose);
  }

  void _leg(Offset hip, Offset knee, Offset foot, double shin, double roll,
      {bool far = false}) {
    final l = look, b = l.bulk;
    Ramp dim(Ramp r) => far ? Ramp(r[1], shine: 0.12) : r;
    final cloth = dim(l.legs), boot = dim(l.boots), metal = dim(l.metal);
    final plated = l.dress == Coat.plate;
    art.part(() {
      art.limb(hip, knee, 3.3 * b, 2.6 * b, cloth);
      art.limb(knee, foot, 2.4 * b, 1.9 * b, plated ? metal : cloth);
      final mid = Offset.lerp(knee, foot, 0.45)!;
      art.limb(mid, foot, 2.5 * b, 2.2 * b, boot);
      // The foot lies along the ground, or along the shin's line in a fall.
      final a = (shin - roll + 78) * pi / 180;
      final flat = roll.abs() < 30;
      final toe =
          foot + (flat ? const Offset(3.8, 0.4) : Offset(sin(a), cos(a)) * 3.8);
      art.limb(foot + const Offset(-0.6, 0.3), toe, 1.7, 1.35, boot);
    });
  }

  void _arm(Offset shoulder, Offset elbow, Offset hand, {bool far = false}) {
    final l = look, b = l.bulk;
    Ramp dim(Ramp r) => far ? Ramp(r[1], shine: 0.12) : r;
    final sleeve = dim(switch (l.dress) {
      Coat.mail => l.metal,
      _ => l.coat,
    });
    final cuff = dim(l.dress == Coat.plate
        ? l.metal
        : l.dress == Coat.leather || l.dress == Coat.pelt
            ? l.boots
            : l.coat);
    final bare = l.tusks && l.dress == Coat.cloth;
    final skin = dim(l.skin);
    art.part(() {
      art.limb(shoulder, elbow, 2.7 * b, 2.1 * b, bare ? skin : sleeve,
          paint: l.dress == Coat.mail && !bare ? _links(sleeve) : null);
      art.limb(elbow, Offset.lerp(elbow, hand, 0.86)!, 2.1 * b, 1.7 * b,
          bare ? skin : cuff,
          paint: (t, s, shade) => t > 0.82 ? dim(l.trim)[max(1, shade)] : null);
      art.limb(hand, hand + const Offset(0.5, 0.2), 1.9, 1.7, skin);
    });
  }

  int? Function(double, double, int) _links(Ramp r) => (t, s, shade) =>
      ((t * 9).floor() + (s * 3).floor()).isEven ? r[max(0, shade - 1)] : null;

  void _torso(Joints j) {
    final l = look, b = l.bulk;
    final ramp = l.coat;
    final waist = l.woman ? 3.5 : 4.2;
    final hem = switch (l.dress) {
      Coat.robe => 0.95,
      Coat.plate => 0.32,
      _ => 0.5,
    };
    final down = j.pelvis + (j.pelvis - j.chest) * hem;
    int? pattern(double t, double s, int shade) {
      switch (l.dress) {
        case Coat.mail:
          // A tabard over the rings.
          if (s.abs() > 0.5) {
            return _links(l.metal)(t, s, shade) ?? l.metal[shade];
          }
          return null;
        case Coat.plate:
          if (t < 0.62) {
            if (s.abs() < 0.12) return l.metal[min(3, shade + 1)];
            if ((t * 10).floor() % 4 == 3) return l.metal[max(0, shade - 1)];
            return l.metal[shade];
          }
          return null;
        case Coat.leather:
          if (((t - s * 0.35) * 9).floor() % 4 == 0) {
            return ramp[max(0, shade - 1)];
          }
          return null;
        case Coat.pelt:
          if (t < 0.4 &&
              ((t * 13 + s * 4).floor() + (s * 7).floor()) % 3 == 0) {
            return l.cloak?[max(0, shade - 1)];
          }
          return t < 0.36 ? (l.cloak?[shade]) : null;
        case Coat.robe || Coat.cloth:
          // The fall of the front edge, and a stitched border.
          if (s > 0.28 && s < 0.5) return l.trim[max(1, shade)];
          return null;
      }
    }

    art.part(() {
      // The skirt of the coat, then the chest over it.
      art.limb(j.pelvis, down, waist * b, (waist + 0.9) * b, ramp,
          paint: (t, s, shade) => t > 0.8
              ? l.trim[max(0, shade - 1)]
              : ((s * 4).floor().isOdd ? ramp[max(0, shade - 1)] : null));
      art.limb(j.chest, j.pelvis, 5.2 * b, waist * b, ramp, paint: pattern);
      if (l.woman) {
        final fwd = j.chest + (j.pelvis - j.chest) * 0.22 + const Offset(2, 0);
        art.limb(fwd, fwd + const Offset(0.8, 0.8), 3.1 * b, 3.0 * b, ramp,
            paint: l.dress == Coat.plate ? (t, s, sh) => l.metal[sh] : null);
      }
    });
    // The belt and its buckle.
    final axis = j.pelvis - j.chest;
    final at = j.chest + axis * 0.88;
    final side = Offset(-axis.dy, axis.dx) / axis.distance;
    art.part(
      () => art.limb(
          at - side * (waist * b), at + side * (waist * b), 1.1, 1.1, l.boots,
          paint: (t, s, shade) =>
              t > 0.18 && t < 0.36 ? l.trim[3] : l.boots[shade]),
      edge: false,
    );
  }

  void _head(Joints j, Pose pose, bool shut, bool shout) {
    final l = look;
    final hat = l.gear == Gear.hood && l.cloak != null ? l.cloak! : l.hair;
    final colors = {
      'S': l.skin[2],
      's': l.skin[1],
      'd': l.skin[0],
      'L': l.skin[3],
      'b': l.hair[0],
      'w': shut ? l.skin[1] : 0xFFF0EADB,
      'k': shut ? l.skin[0] : l.eye,
      'm': shout ? 0xFF4A1820 : l.skin[0],
      'H': l.hair[2],
      'h': l.hair[1],
    };
    final cover = {
      'H': hat[2],
      'h': hat[1],
      'L': hat[3],
      'M': l.metal[2],
      'm': l.metal[1],
      'T': l.trim[2],
      't': l.trim[1],
      'R': l.trim[2],
      'r': l.trim[1],
      'Y': 0xFFEAD27A,
      'y': 0xFFB78F22,
      'E': 0xFFD9CFB4,
      'e': 0xFF8E8370,
      'k': outlineInk,
      'G': l.eye,
    };
    final hair = {
      'H': l.hair[2],
      'h': l.hair[1],
      'L': l.hair[3],
      'm': 0xFF6B2A2A
    };
    final turn = j.turn.abs() < 0.3 ? 0.0 : j.turn;
    final at = j.head;
    void on(List<String> rows, Map<String, int> c,
            {double dx = 0, double dy = 0}) =>
        art.rows(rows, c, at, 5 - dx, 5 - dy, turn: turn);

    art.part(() {
      // The neck.
      art.limb(
          j.neck + const Offset(-0.3, 1.5), j.head, 2.3 * l.bulk, 2.2, l.skin,
          paint: (t, s, sh) => l.skin[max(0, sh - 1)]);
      if (l.gear == Gear.legion) {
        on(_legion, cover);
        return;
      }
      on(_face, colors);
      if (shout) {
        on([
          '...........',
          ...List.filled(7, '...........'),
          '.......mm..',
          '.......mm..'
        ], {
          'm': 0xFF4A1820
        });
      }
      if (l.ears) {
        on(['.', '.', '.', 'S', 'sS', '.sS'], {'S': l.skin[3], 's': l.skin[1]},
            dx: 0.0, dy: 0);
      }
      if (l.hairStyle != Hair.none) {
        on(l.woman || l.hairStyle == Hair.long ? _longHair : _shortHair, hair);
      }
      if (l.beard) on(l.height < 0.9 ? _longBeard : _beard, hair);
      if (l.tusks) {
        on([
          '.',
          '.',
          '.',
          '.',
          '.',
          '.',
          '......w',
          '......w.w'
        ], {
          'w': 0xFFF0EADB
        }, dy: 0.6);
      }
      switch (l.gear) {
        case Gear.hood:
          on(_hood, cover, dx: -0.5, dy: -0.6);
        case Gear.helm:
          on(_helm, cover, dy: -0.6);
        case Gear.kettle:
          on(_kettle, cover, dy: -0.8);
        case Gear.plume:
          on(_plume, cover, dx: -1, dy: -2.6);
        case Gear.cap:
          on(_cap, {...cover, 'H': l.trim[1], 'h': l.trim[0], 'L': l.trim[2]},
              dy: -0.8);
        case Gear.bandana:
          on(_bandana, cover, dy: -0.6);
        case Gear.crown:
          on(_crown, {...cover, 'r': 0xFFC4453A}, dy: -1.2);
        case Gear.horns:
          on(_horns, cover, dy: -3);
        case Gear.legion || Gear.none:
      }
    });
    if (l.hairStyle == Hair.braid && turn == 0) {
      // A braid over the shoulder.
      final from = j.head + const Offset(-3.5, 2.5);
      final to = from + Offset(-0.8 - drift * 4, 11 * l.height);
      art.part(() => art.limb(from, to, 1.7, 1.1, l.hair,
          paint: (t, s, sh) => (t * 7).floor().isOdd ? l.hair[0] : null));
    }
  }

  // ------------------------------------------------------------ what is held

  void _weapon(Offset hand, double angle, Hold hold, {bool far = false}) {
    final l = look, k = l.height;
    final at = hand + const Offset(0.3, 0);
    Ramp dim(Ramp r) => far ? Ramp(r[1]) : r;
    final steel = dim(l.blade),
        wood = dim(l.haft),
        trim = dim(l.trim),
        iron = dim(l.metal);

    int edge(double v, double half) => v > half * 0.25
        ? steel[3]
        : v < -half * 0.45
            ? steel[1]
            : steel[2];
    int? shaft(double u, double v) => v.abs() < 1.1
        ? (v > 0.3 ? wood[3] : wood[u.floor() % 6 == 0 ? 0 : 1])
        : null;

    art.part(() => art.shape(at, angle, -14, 34 * k, 8, (u0, v) {
          final u = u0 / k;
          switch (hold) {
            case Hold.sword:
              if (u < -4) return null;
              if (u < -2.6) return v.abs() < 1.5 ? trim[2] : null;
              if (u < 2) return v.abs() < 1.0 ? wood[1] : null;
              if (u < 3.4) return v.abs() < 4.0 ? trim[v > 0 ? 3 : 1] : null;
              if (u > 22) return null;
              final half = u > 19 ? (22 - u) * 0.55 : 1.65;
              if (v.abs() > half) return null;
              return v.abs() < 0.45 && u < 14 ? steel[1] : edge(v, half);
            case Hold.falchion:
              if (u < -3) return null;
              if (u < 2) return v.abs() < 1.0 ? wood[1] : null;
              if (u < 3.4) return v.abs() < 3.0 ? trim[2] : null;
              if (u > 20) return null;
              final top = 0.9 + (u / 20) * 2.6;
              final low = u > 16 ? -1.2 + (u - 16) * 0.75 : -1.2;
              return v < low || v > top
                  ? null
                  : (v > top - 1.1 ? steel[3] : steel[v < 0 ? 1 : 2]);
            case Hold.dagger:
              if (u < -2.6) return null;
              if (u < 1.6) return v.abs() < 1.0 ? wood[1] : null;
              if (u < 2.8) return v.abs() < 2.6 ? trim[2] : null;
              if (u > 10.5) return null;
              final half = u > 8 ? (10.5 - u) * 0.55 : 1.35;
              return v.abs() > half ? null : edge(v, half);
            case Hold.axe:
              if (u > 17 || u < -6) return null;
              // A bearded head on the leading side.
              if (u > 9.5 && v > 0.6) {
                final beard = u < 14 ? 2.6 + (14 - u) * 0.25 : 3.0;
                final wide = 6.2 - (u - 13).abs() * 0.35;
                if (v < wide && (v > 2.4 || (u - 13).abs() < beard)) {
                  return v > wide - 1.4 ? steel[3] : steel[v > 3 ? 2 : 1];
                }
              }
              if (u > 11 && u < 15 && v < -0.6 && v > -2.8) return steel[1];
              return shaft(u, v);
            case Hold.billhook:
              if (u > 23 || u < -8) return null;
              if (u > 13) {
                final hook = u > 19 ? (u - 19) * 1.3 : 0;
                final lo = -1.2 + hook * 0.2, hi = 2.6 + hook;
                if (v > lo && v < hi && !(u > 19 && v < hook - 0.4)) {
                  return v > hi - 1.3 ? steel[3] : steel[v < 0.4 ? 1 : 2];
                }
                if (u > 15 && u < 17 && v < 0 && v > -3.6) return steel[1];
                return null;
              }
              return shaft(u, v);
            case Hold.club:
              if (u > 18 || u < -4) return null;
              final half = 0.95 + max(0, u - 4) * 0.17;
              if (v.abs() > half) return null;
              if (u > 10 && u < 12 || u > 14.5 && u < 16.2) {
                return iron[v > 0 ? 3 : 1];
              }
              return wood[v > half * 0.3 ? 2 : (v < -half * 0.4 ? 0 : 1)];
            case Hold.spear:
              if (u > 28 || u < -13) return null;
              if (u > 20) {
                final half = u < 22 ? (u - 20) * 1.1 : (28 - u) * 0.4;
                return v.abs() > half ? null : edge(v, half);
              }
              if (u > 18.4) return v.abs() < 1.5 ? trim[2] : null;
              return shaft(u, v);
            case Hold.halberd:
              if (u > 31 || u < -13) return null;
              if (u > 24) {
                final half = (31 - u) * 0.26;
                return v.abs() > half ? null : edge(v, half);
              }
              if (u > 15.5 && v > 0.5) {
                final wide = 6.6 - (u - 19.5).abs() * 0.55;
                if (v < wide) return v > wide - 1.4 ? steel[3] : steel[2];
              }
              if (u > 17.5 && u < 21 && v < -0.5 && v > -4.6 + (u - 19).abs()) {
                return steel[1];
              }
              return shaft(u, v);
            case Hold.staff:
              if (u > 21 || u < -13) return null;
              if (u > 16) {
                final d = sqrt((u - 18.4) * (u - 18.4) + v * v);
                if (d < 1.7) return 0xFFFFF3C4;
                if (d < 3) return steel[2];
                return null;
              }
              if (u > 13 && v.abs() < 2.4 && v.abs() > 1) return wood[2];
              return shaft(u, v);
            case Hold.wand:
              if (u > 12 || u < -3) return null;
              if (u > 9.6) return v.abs() < 1.6 ? 0xFFFFF3C4 : null;
              return v.abs() < 0.9 ? wood[u > 3 ? 2 : 0] : null;
            case Hold.chain:
              if (u < 0 || u > 20) return null;
              final sag = sin(u * 0.5 + time * 6) * 1.2;
              if ((v - sag).abs() > 1.4) return null;
              return u.floor() % 3 == 0 ? iron[0] : iron[u.floor() % 3 + 1];
            case Hold.bow || Hold.fist:
              return null;
          }
        }));
  }

  /// Held out in the far hand; the near hand draws the string.
  void _bow(Joints j, Pose pose) {
    final l = look;
    final at = j.fHand;
    const n = 26;
    final pull = pose.charge;
    final fine = l.haft;
    Offset limbAt(double s) =>
        at +
        Offset(
            2.6 - (5.4 + pull * 2) * s * s, s * (13 - pull * 1.2) * l.height);
    art.part(() {
      for (var i = -n; i <= n; i++) {
        final s = i / n;
        final p = limbAt(s);
        art.set(p.dx, p.dy, fine[s < 0 ? 3 : 1]);
        art.set(p.dx - 1, p.dy, fine[s.abs() < 0.2 ? 0 : 2]);
      }
    });
    final nock = pull > 0.02 ? j.nHand + const Offset(1, 0) : null;
    art.part(() {
      final a = limbAt(-1), b = limbAt(1);
      final mid = nock ?? Offset.lerp(a, b, 0.5)!;
      for (final (p, q) in [(a, mid), (mid, b)]) {
        final d = q - p;
        final m = max(d.dx.abs(), d.dy.abs()).ceil();
        for (var i = 0; i <= m; i++) {
          final at = p + d * (i / max(1, m));
          art.set(at.dx, at.dy, 0xFFD3C59B);
        }
      }
      if (nock != null && pull > 0.15) {
        final aim = at + const Offset(4, 0);
        final d = aim - nock;
        final m = d.distance.ceil();
        for (var i = 0; i <= m; i++) {
          final p = nock + d * (i / m);
          art.set(p.dx, p.dy, i > m - 3 ? l.metal[3] : 0xFFC9A46A);
        }
      }
    }, edge: false);
  }

  void _shield(Offset hand) {
    final l = look;
    final at = hand + const Offset(1.5, 0);
    art.part(() {
      for (var y = -10; y <= 10; y++) {
        for (var x = -7; x <= 7; x++) {
          final d = sqrt(x * x / 42 + y * y / 92);
          if (d > 1) continue;
          final lit = (-x * 0.5 - y) / 10;
          final c = d > 0.86
              ? l.metal[lit > 0 ? 3 : 1]
              : d < 0.3
                  ? l.metal[lit > 0 ? 3 : 2]
                  : l.haft[(x + 20) % 4 == 0 ? 0 : (lit > 0.35 ? 3 : 2)];
          art.set(at.dx + x, at.dy + y, c);
        }
      }
    });
  }

  void _book(Offset hand) => art.part(() {
        for (var y = -4; y <= 3; y++) {
          for (var x = -1; x <= 6; x++) {
            art.set(hand.dx + x, hand.dy + y,
                x == -1 || y == 3 || y == -4 ? 0xFF6A2A3A : 0xFFE8DCB8);
          }
        }
      });

  /// Light around a blade that is not only steel.
  void _shine(Joints j, Pose pose) {
    if (look.hold == Hold.bow || look.hold == Hold.fist) return;
    final d = Offset(sin(j.weapon), cos(j.weapon));
    final side = Offset(d.dy, -d.dx);
    final long = reach * look.height;
    final magic = look.hold == Hold.staff || look.hold == Hold.wand;
    final n = magic ? 8 : 9;
    for (var i = 0; i < n; i++) {
      final u = magic ? long - 2 : long * (0.25 + 0.75 * i / n);
      final a = time * 3 + i * 1.7;
      final p = magic
          ? j.nHand +
              d * u +
              Offset(cos(a * 0.8), sin(a)) *
                  (3.2 + pose.charge * 5 + sin(a * 2.3))
          : j.nHand + d * u + side * (sin(a) * 3.4);
      final ix = (p.dx + Canvas2.ox).round(), iy = (p.dy + Canvas2.oy).round();
      if (ix < 1 || iy < 1 || ix >= Canvas2.w - 1 || iy >= Canvas2.h - 1) {
        continue;
      }
      if (sin(a * 1.9) > -0.2) art.px[iy * Canvas2.w + ix] = look.glow!;
    }
  }
}
