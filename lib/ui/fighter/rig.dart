import 'dart:math';
import 'dart:typed_data';
import 'dart:ui';

/// The pixel figures in a fight are not pictures: they are a skeleton
/// posed by angles and drawn to a small pixel buffer every frame. So any
/// body can hold any weapon and play any motion, and there are as many
/// frames between two poses as the screen can show.

/// Four shades of one colour, dark to light. Shadows lean to dusk purple
/// and highlights to candle, like the painted backdrops.
class Ramp {
  final List<int> shades;
  Ramp(int base, {double depth = 1, double shine = 0.3})
      : shades = [
          _mix(base, 0xFF1F1730, 0.62 * depth),
          _mix(base, 0xFF2B1F3A, 0.32 * depth),
          base,
          _mix(base, 0xFFFFF1CF, shine),
        ];

  int operator [](int i) => shades[i.clamp(0, 3)];

  static int _mix(int a, int b, double t) {
    int ch(int s) =>
        (((a >> s) & 0xFF) * (1 - t) + ((b >> s) & 0xFF) * t).round();
    return 0xFF000000 | ch(16) << 16 | ch(8) << 8 | ch(0);
  }
}

int mixColor(int a, int b, double t) => Ramp._mix(a, b, t);

const outlineInk = 0xFF17121F;

/// One picture of a figure: [w] x [h] colours, 0 for nothing. Parts are
/// drawn one over another; where a part covers an earlier one, the pixels
/// around its edge darken, so an arm reads as in front of a chest.
class Canvas2 {
  final int w, h;

  /// Where the feet stand.
  final int ox, oy;

  Canvas2({this.w = 120, this.h = 88, this.ox = 52, this.oy = 82});

  /// The same figure again, as it is this moment.
  Canvas2 copy() => Canvas2(w: w, h: h, ox: ox, oy: oy)..px.setAll(0, px);

  late final px = Uint32List(w * h);
  late final _part = Uint32List(w * h);
  int _x0 = 0, _y0 = 0, _x1 = -1, _y1 = -1;

  void clear() => px.fillRange(0, px.length, 0);

  void set(num x, num y, int color) {
    final ix = (x + ox).round(), iy = (y + oy).round();
    if (ix < 1 || iy < 1 || ix >= w - 1 || iy >= h - 1) return;
    _part[iy * w + ix] = color;
    if (ix < _x0) _x0 = ix;
    if (ix > _x1) _x1 = ix;
    if (iy < _y0) _y0 = iy;
    if (iy > _y1) _y1 = iy;
  }

  /// Draws what [draw] sets as one part over what is already there.
  void part(void Function() draw, {bool edge = true}) {
    _x0 = w;
    _y0 = h;
    _x1 = _y1 = -1;
    draw();
    if (_x1 < 0) return;
    if (edge) {
      for (var y = max(1, _y0 - 1); y <= min(h - 2, _y1 + 1); y++) {
        for (var x = max(1, _x0 - 1); x <= min(w - 2, _x1 + 1); x++) {
          final i = y * w + x;
          if (_part[i] != 0 || px[i] == 0) continue;
          if (_part[i - 1] != 0 ||
              _part[i + 1] != 0 ||
              _part[i - w] != 0 ||
              _part[i + w] != 0) {
            px[i] = mixColor(px[i], outlineInk, 0.55);
          }
        }
      }
    }
    for (var y = _y0; y <= _y1; y++) {
      for (var x = _x0; x <= _x1; x++) {
        final i = y * w + x;
        if (_part[i] != 0) {
          px[i] = _part[i];
          _part[i] = 0;
        }
      }
    }
  }

  void outline() {
    for (var y = 1; y < h - 1; y++) {
      for (var x = 1; x < w - 1; x++) {
        final i = y * w + x;
        if (px[i] != 0) continue;
        bool solid(int j) => px[j] != 0 && px[j] != _edge;
        if (solid(i - 1) || solid(i + 1) || solid(i - w) || solid(i + w)) {
          px[i] = _edge;
        }
      }
    }
  }

  static const _edge = outlineInk;

  /// A limb: a rounded bar from a to b, lit from above and [light]'s side.
  /// [paint] may replace the shade by position along (0..1) and across
  /// (-1..1) the limb.
  void limb(
    Offset a,
    Offset b,
    double ra,
    double rb,
    Ramp ramp, {
    double light = -1,
    int? Function(double along, double across, int shade)? paint,
  }) {
    final r = max(ra, rb) + 1;
    final d = b - a;
    final len2 = max(1e-6, d.dx * d.dx + d.dy * d.dy);
    final len = sqrt(len2);
    for (var y = (min(a.dy, b.dy) - r).floor();
        y <= (max(a.dy, b.dy) + r).ceil();
        y++) {
      for (var x = (min(a.dx, b.dx) - r).floor();
          x <= (max(a.dx, b.dx) + r).ceil();
          x++) {
        final vx = x - a.dx, vy = y - a.dy;
        final t = ((vx * d.dx + vy * d.dy) / len2).clamp(0.0, 1.0);
        final nx = vx - d.dx * t, ny = vy - d.dy * t;
        final rad = ra + (rb - ra) * t;
        final dist = sqrt(nx * nx + ny * ny);
        if (dist > rad) continue;
        final lit = (nx * 0.55 * light - ny * 0.8) / max(0.8, rad);
        final shade = lit > 0.42
            ? 3
            : lit > -0.22
                ? 2
                : lit > -0.62
                    ? 1
                    : 0;
        final across = (nx * -d.dy + ny * d.dx) / len / max(0.5, rad);
        set(x, y, paint?.call(t, across, shade) ?? ramp[shade]);
      }
    }
  }

  /// A shape in its own frame: [u] runs along [angle], [v] across it.
  /// [color] says what is at each point, null for nothing.
  void shape(
    Offset at,
    double angle,
    double u0,
    double u1,
    double v,
    int? Function(double u, double v) color,
  ) {
    final dx = sin(angle), dy = cos(angle);
    final reach = max(u0.abs(), u1.abs()) + v + 1;
    for (var y = (at.dy - reach).floor(); y <= (at.dy + reach).ceil(); y++) {
      for (var x = (at.dx - reach).floor(); x <= (at.dx + reach).ceil(); x++) {
        final px = x - at.dx, py = y - at.dy;
        final u = px * dx + py * dy;
        final across = px * dy - py * dx;
        if (u < u0 || u > u1 || across.abs() > v) continue;
        final c = color(u, across);
        if (c != null) set(x, y, c);
      }
    }
  }

  /// A small drawing in letters, its anchor at ([cx], [cy]) in the rows,
  /// turned by [turn] radians when the figure is far from upright.
  void rows(
    List<String> art,
    Map<String, int> colors,
    Offset at,
    double cx,
    double cy, {
    double turn = 0,
  }) {
    if (turn.abs() < 0.3) {
      for (var y = 0; y < art.length; y++) {
        for (var x = 0; x < art[y].length; x++) {
          final c = colors[art[y][x]];
          if (c != null) {
            set(at.dx.round() + x - cx, at.dy.round() + y - cy, c);
          }
        }
      }
      return;
    }
    final c = cos(-turn), s = sin(-turn);
    final reach = art.length + 6;
    for (var y = -reach; y <= reach; y++) {
      for (var x = -reach; x <= reach; x++) {
        final sx = (x * c - y * s + cx).round();
        final sy = (x * s + y * c + cy).round();
        if (sy < 0 || sy >= art.length || sx < 0 || sx >= art[sy].length) {
          continue;
        }
        final color = colors[art[sy][sx]];
        if (color != null) set(at.dx + x, at.dy + y, color);
      }
    }
  }
}

/// How a person is standing. Limb angles are in degrees from straight
/// down, turning toward the way they face: 0 down, 90 forward, 180 up,
/// -90 back. n is the near side (weapon arm), f the far side.
class Pose {
  /// Shift of the whole figure forward, and lift off the ground.
  final double x, air;

  /// Torso forward from upright, head nod, and the whole body turned over
  /// (a fall on the back is -90).
  final double lean, nod, roll;
  final double nArm, nFore, fArm, fFore, weapon;
  final double nThigh, nShin, fThigh, fShin;

  /// 0..1: how far a bow is drawn or a wand is lit.
  final double charge;

  const Pose({
    this.x = 0,
    this.air = 0,
    this.lean = 5,
    this.nod = 0,
    this.roll = 0,
    this.nArm = -4,
    this.nFore = 62,
    this.fArm = 28,
    this.fFore = 92,
    this.weapon = 142,
    this.nThigh = -16,
    this.nShin = -30,
    this.fThigh = 30,
    this.fShin = 2,
    this.charge = 0,
  });

  Pose copy({
    double? x,
    double? air,
    double? lean,
    double? nod,
    double? roll,
    double? nArm,
    double? nFore,
    double? fArm,
    double? fFore,
    double? weapon,
    double? nThigh,
    double? nShin,
    double? fThigh,
    double? fShin,
    double? charge,
  }) =>
      Pose(
        x: x ?? this.x,
        air: air ?? this.air,
        lean: lean ?? this.lean,
        nod: nod ?? this.nod,
        roll: roll ?? this.roll,
        nArm: nArm ?? this.nArm,
        nFore: nFore ?? this.nFore,
        fArm: fArm ?? this.fArm,
        fFore: fFore ?? this.fFore,
        weapon: weapon ?? this.weapon,
        nThigh: nThigh ?? this.nThigh,
        nShin: nShin ?? this.nShin,
        fThigh: fThigh ?? this.fThigh,
        fShin: fShin ?? this.fShin,
        charge: charge ?? this.charge,
      );

  static Pose lerp(Pose a, Pose b, double t) {
    double m(double p, double q) => p + (q - p) * t;
    return Pose(
      x: m(a.x, b.x),
      air: m(a.air, b.air),
      lean: m(a.lean, b.lean),
      nod: m(a.nod, b.nod),
      roll: m(a.roll, b.roll),
      nArm: m(a.nArm, b.nArm),
      nFore: m(a.nFore, b.nFore),
      fArm: m(a.fArm, b.fArm),
      fFore: m(a.fFore, b.fFore),
      weapon: m(a.weapon, b.weapon),
      nThigh: m(a.nThigh, b.nThigh),
      nShin: m(a.nShin, b.nShin),
      fThigh: m(a.fThigh, b.fThigh),
      fShin: m(a.fShin, b.fShin),
      charge: m(a.charge, b.charge),
    );
  }
}

/// Where the joints of a posed body are, feet on y = 0.
class Joints {
  late final Offset pelvis, chest, neck, head;
  late final Offset nShoulder, nElbow, nHand, fShoulder, fElbow, fHand;
  late final Offset nHip, nKnee, nFoot, fHip, fKnee, fFoot;
  late final double turn, weapon;

  Joints(Pose p, {double height = 1, double width = 1}) {
    double rad(double deg) => (deg - p.roll) * pi / 180;
    Offset dir(double deg, double len) =>
        Offset(sin(rad(deg)), cos(rad(deg))) * len;
    final k = height;
    turn = p.roll * pi / 180;
    weapon = rad(p.weapon);

    // Built from the pelvis out, then set on the ground.
    const at = Offset.zero;
    final up = dir(180 - p.lean, 1);
    final side = Offset(-up.dy, up.dx) * width;
    final c = at + up * (11.5 * k);
    final s = at + up * (13 * k);
    final nh = at - side * 1.6, fh = at + side * 1.8;
    final nk = nh + dir(p.nThigh, 10 * k), fk = fh + dir(p.fThigh, 10 * k);
    final nf = nk + dir(p.nShin, 10.5 * k), ff = fk + dir(p.fShin, 10.5 * k);
    final ns = s - side * 2.4, fs = s + side * 3.2;
    final ne = ns + dir(p.nArm, 7.5 * k), fe = fs + dir(p.fArm, 7.5 * k);
    final nw = ne + dir(p.nFore, 7.5 * k), fw = fe + dir(p.fFore, 7.5 * k);
    final nk2 = s + up * (2.5 * k) + side * 0.6;
    final hd = nk2 + dir(180 - p.lean - p.nod, 5.0 * k) + side * 0.4;

    var low = -1e9;
    for (final (j, r) in [
      (nf, 2.0),
      (ff, 2.0),
      (nk, 2.2),
      (fk, 2.2),
      (at, 4.0),
      (c, 4.5),
      (hd, 4.5),
      (ne, 1.5),
      (fe, 1.5),
    ]) {
      if (j.dy + r > low) low = j.dy + r;
    }
    final set = Offset(p.x, -low - p.air);
    pelvis = at + set;
    chest = c + set;
    neck = nk2 + set;
    head = hd + set;
    nShoulder = ns + set;
    nElbow = ne + set;
    nHand = nw + set;
    fShoulder = fs + set;
    fElbow = fe + set;
    fHand = fw + set;
    nHip = nh + set;
    nKnee = nk + set;
    nFoot = nf + set;
    fHip = fh + set;
    fKnee = fk + set;
    fFoot = ff + set;
  }
}

/// Paints a finished figure, runs of one colour at a time.
void paintFigure(
  Canvas canvas,
  Canvas2 art,
  Offset feet,
  double pixel, {
  bool flip = false,
  Color? flash,
  double flashAmount = 1,
  double opacity = 1,
}) {
  final w = art.w;
  final paint = Paint()..isAntiAlias = false;
  final wash = flash?.toARGB32();
  for (var y = 0; y < art.h; y++) {
    var x = 0;
    while (x < w) {
      final color = art.px[y * w + x];
      if (color == 0) {
        x++;
        continue;
      }
      var end = x + 1;
      while (end < w && art.px[y * w + end] == color) {
        end++;
      }
      final shown = wash == null || color == outlineInk && flashAmount < 1
          ? color
          : mixColor(color, wash, flashAmount);
      paint.color = opacity >= 1
          ? Color(shown)
          : Color(shown).withValues(alpha: opacity.clamp(0.0, 1.0));
      final left = flip ? art.ox - end + 1 : x - art.ox;
      // The overlap hides hairline seams between pixels.
      canvas.drawRect(
        Rect.fromLTWH(
          feet.dx + left * pixel,
          feet.dy + (y - art.oy) * pixel,
          (end - x) * pixel + (opacity >= 1 ? 0.4 : 0),
          pixel + (opacity >= 1 ? 0.4 : 0),
        ),
        paint,
      );
      x = end;
    }
  }
}
