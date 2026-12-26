import 'dart:math';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import '../../models/character_state.dart';
import '../fighter/body.dart';
import '../fighter/look.dart';
import '../fighter/rig.dart';
import '../pictures.dart';

/// The hero on the road between one chapter and the next: their own
/// figure, dressed as they are, walking while the country goes by at three
/// depths. Stands still under reduced motion and once it is old news.
class RoadWalk extends StatefulWidget {
  final CharacterState hero;

  /// Which country: the first part of a chapter's scene ids.
  final String chapter;
  const RoadWalk({super.key, required this.hero, required this.chapter});

  static const height = 92.0;

  @override
  State<RoadWalk> createState() => _RoadWalkState();
}

class _RoadWalkState extends State<RoadWalk>
    with SingleTickerProviderStateMixin {
  late final _body = PersonBody(Look.hero(widget.hero));
  late final _ticker = createTicker(_tick);
  final _step = ValueNotifier<double>(0);
  Duration _last = Duration.zero;

  /// Drawn once and slid along; only new country is ever painted.
  final _scenery = <(int, int), ui.Picture>{};
  ui.Picture? _figure;
  double _due = 0;
  int _beats = 0;
  bool _seen = true;

  void _tick(Duration now) {
    final dt = min(0.05, (now - _last).inMicroseconds / 1e6);
    _last = now;
    // Nobody is looking once the page has gone past it.
    if (_beats++ % 20 == 0) {
      final box = context.findRenderObject();
      if (box is RenderBox && box.hasSize) {
        final y = box.localToGlobal(Offset.zero).dy;
        _seen = y < MediaQuery.sizeOf(context).height && y > -RoadWalk.height;
      }
    }
    if (!_seen) return;
    // The country slides on every frame; the figure, being pixels, steps
    // twenty-four times a second.
    _due += dt;
    if (_due > 1 / 24) {
      _body.update(_due);
      _due = 0;
      _draw();
    }
    _step.value += dt;
  }

  void _draw() {
    _body.render();
    final recorder = ui.PictureRecorder();
    paintFigure(Canvas(recorder), _body.art, Offset.zero, _RoadPainter.px);
    _figure?.dispose();
    _figure = recorder.endRecording();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final on = Awake.of(context);
    _body
      ..stance = on ? Stance.walk : Stance.ready
      ..drift = on ? 0.35 : 0
      ..update(0.2);
    _draw();
    if (on && !_ticker.isActive) {
      _last = Duration.zero;
      _ticker.start();
    } else if (!on) {
      _ticker.stop();
    }
  }

  @override
  void dispose() {
    _ticker.dispose();
    _step.dispose();
    _figure?.dispose();
    for (final p in _scenery.values) {
      p.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => RepaintBoundary(
        child: SizedBox(
          height: RoadWalk.height,
          width: double.infinity,
          child: CustomPaint(
            painter: _RoadPainter(this, _Country.of(widget.chapter)),
          ),
        ),
      );
}

/// The colours of a stretch of road, and what stands along it.
class _Country {
  final Color sky, low, far, near, ground, road, light;
  final bool night, bare;
  final Weather weather;
  const _Country(this.sky, this.low, this.far, this.near, this.ground,
      this.road, this.light,
      {this.night = false, this.bare = false, this.weather = Weather.none});

  static const _gold = _Country(
      Color(0xFF5B7FA8),
      Color(0xFFF2C078),
      Color(0xFF8A7A86),
      Color(0xFF4F6B3C),
      Color(0xFF3B5A2C),
      Color(0xFFB08A58),
      Color(0xFFFFF0C0));
  static const _rain = _Country(
      Color(0xFF3A4250),
      Color(0xFF7C8590),
      Color(0xFF59636E),
      Color(0xFF39463C),
      Color(0xFF2C3A30),
      Color(0xFF6A5E4E),
      Color(0xFFB9C2CC),
      weather: Weather.rain);
  static const _red = _Country(
      Color(0xFF2A1428),
      Color(0xFFC4532E),
      Color(0xFF5E2A34),
      Color(0xFF2E1A22),
      Color(0xFF22151C),
      Color(0xFF6B4A38),
      Color(0xFFFFB070),
      bare: true,
      weather: Weather.embers);
  static const _pale = _Country(
      Color(0xFF8C969C),
      Color(0xFFC9CCC4),
      Color(0xFF8E9A98),
      Color(0xFF66705A),
      Color(0xFF55604A),
      Color(0xFF98886C),
      Color(0xFFF0F0E4),
      bare: true);
  static const _night = _Country(
      Color(0xFF0D1230),
      Color(0xFF33406E),
      Color(0xFF222B52),
      Color(0xFF141C36),
      Color(0xFF10182A),
      Color(0xFF3C4260),
      Color(0xFFE8ECFF),
      night: true);
  static const _frost = _Country(
      Color(0xFF141A38),
      Color(0xFF55608C),
      Color(0xFF3C4670),
      Color(0xFF252E50),
      Color(0xFF8C98B4),
      Color(0xFFB4BCD0),
      Color(0xFFE8ECFF),
      night: true,
      bare: true,
      weather: Weather.snow);
  static const _dawn = _Country(
      Color(0xFF59608C),
      Color(0xFFF2A890),
      Color(0xFF7C6C8C),
      Color(0xFF44524E),
      Color(0xFF34463C),
      Color(0xFFA08468),
      Color(0xFFFFE0C0));

  static _Country of(String chapter) => switch (chapter) {
        'event2' => _rain,
        'event3' || 'dragon' => _red,
        'event4' => _pale,
        'event5' => _night,
        'event6' => _dawn,
        'event7' => _frost,
        'event8' => _red,
        _ => _gold,
      };
}

class _RoadPainter extends CustomPainter {
  final _RoadWalkState road;
  final _Country c;
  _RoadPainter(this.road, this.c) : super(repaint: road._step);

  static const px = 1.6;

  /// Some number from 0 to 1 that is always the same for [i].
  static double _of(int i, [int salt = 0]) {
    final v = sin(i * 127.1 + salt * 311.7) * 43758.5453;
    return v - v.floorToDouble();
  }

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final t = road._step.value;
    final cols = size.width / px, rows = size.height / px;
    final paint = Paint()..isAntiAlias = false;
    var on = canvas;
    void rect(double x, double y, double w, double h, Color color) {
      paint.color = color;
      on.drawRect(
          Rect.fromLTWH(x * px, y * px, w * px + 0.4, h * px + 0.4), paint);
    }

    final floor = rows - 9;
    for (var i = 0; i < 8; i++) {
      rect(0, i * floor / 8, cols, floor / 8, Color.lerp(c.sky, c.low, i / 7)!);
    }
    if (c.night) {
      for (var i = 0; i < 26; i++) {
        rect(_of(i) * cols, _of(i, 1) * floor * 0.55, 1, 1,
            c.light.withValues(alpha: 0.45 + 0.4 * sin(t * 2 + i * 1.7)));
      }
    }
    // Sun or moon, too far off to pass.
    final sun = Offset(cols * 0.78, floor * 0.3);
    for (var y = -6; y <= 6; y++) {
      final w = sqrt(42 - y * y).floorToDouble();
      rect(sun.dx - w, sun.dy + y, w * 2, 1, c.light);
    }

    // One depth of country, sliding by at [speed] pixels a second. [draw]
    // paints the stretch that begins at a place, once.
    const long = 160;
    void slide(int depth, double speed, void Function(int from) draw) {
      final gone = t * speed;
      final first = (gone / long).floor() - 1;
      for (var k = first; k <= (gone + cols) / long; k++) {
        final picture = road._scenery[(depth, k)] ??= () {
          final recorder = ui.PictureRecorder();
          on = Canvas(recorder);
          draw(k * long);
          on = canvas;
          return recorder.endRecording();
        }();
        canvas
          ..save()
          ..translate((k * long - gone) * px, 0)
          ..drawPicture(picture)
          ..restore();
      }
      road._scenery.remove((depth, first - 1))?.dispose();
    }

    // Its top is always the same at the same place, so it slides instead
    // of boiling.
    void ridge(int depth, double speed, double base, double high, double wide,
            Color color) =>
        slide(depth, speed, (from) {
          final path = Path()..moveTo(0, floor * px);
          for (var i = 0; i <= long; i++) {
            final at = (from + i) / wide;
            final h = high *
                (0.55 +
                    0.3 * sin(at) +
                    0.15 * sin(at * 2.7 + 1) +
                    0.08 * sin(at * 6.1));
            final y = (base - h).roundToDouble() * px;
            path
              ..lineTo(i * px, y)
              ..lineTo((i + 1) * px, y);
          }
          path.lineTo((long + 1) * px, floor * px);
          on.drawPath(path, paint..color = color);
        });

    ridge(0, 2, floor - 9, 22, 31, Color.lerp(c.far, c.low, 0.3)!);
    ridge(1, 6, floor - 3, 15, 19, c.far);

    void tree(double x, int i, double scale, Color color, int salt) {
      final kind = _of(i, salt + 1);
      final h = (15 + 12 * _of(i, salt + 2)) * scale;
      if (kind < 0.3) return;
      rect(x, floor - h, 1.6 * scale, h, color);
      if (c.bare) {
        for (var k = 1; k <= 3; k++) {
          final up = h * (0.45 + k * 0.17), out = (6 - k) * scale;
          for (var n = 0; n < out; n++) {
            rect(x + (k.isEven ? n + 1 : -n), floor - up - n * 0.8, 1, 1.4,
                color);
          }
        }
      } else if (kind < 0.62) {
        for (var k = 0; k < 5; k++) {
          final w = (3 + k * 1.8) * scale;
          rect(x - w / 2 + scale * 0.8, floor - h + (k - 1) * 3 * scale, w,
              3.4 * scale, color);
        }
      } else {
        final w = 13 * scale;
        rect(x - w / 2, floor - h - 2 * scale, w, 8 * scale, color);
        rect(x - w / 2 + 2 * scale, floor - h - 5 * scale, w - 4 * scale,
            13 * scale, color);
      }
    }

    // Trees beside the road, [gap] apart or so.
    void beside(int depth, double speed, int gap, double scale, Color color) =>
        slide(depth, speed, (from) {
          for (var x = 0; x < long; x += gap) {
            final i = (from + x) ~/ gap;
            tree(x + _of(i, depth) * gap * 0.6, i, scale, color, depth);
          }
        });

    beside(3, 13, 32, 0.8, Color.lerp(c.near, c.far, 0.45)!);
    beside(9, 24, 53, 1.25, c.near);
    rect(0, floor - 2, cols, 11, c.ground);
    rect(0, floor + 1, cols, 5, c.road);

    // The road underfoot keeps pace with the feet.
    slide(20, 34, (from) {
      for (var x = 0.0; x < long; x += 7) {
        final i = from + x.toInt();
        rect(x + _of(i, 4) * 6, floor + 1 + _of(i, 5) * 4, 1 + _of(i, 6) * 2, 1,
            Color.lerp(c.road, c.ground, 0.5)!);
        rect(x + 3, floor - 3 - _of(i, 7) * 2, 1, 3, c.ground);
        rect(x, floor + 6.5 - _of(i, 8) * 2, 1, 3,
            Color.lerp(c.ground, c.near, 0.4)!);
      }
    });
    if (road._figure case final figure?) {
      canvas
        ..save()
        ..translate(size.width * 0.36, (floor + 4) * px)
        ..drawPicture(figure)
        ..restore();
    }

    switch (c.weather) {
      case Weather.rain:
        for (var i = 0; i < 40; i++) {
          final y = (_of(i) * rows + t * 95) % rows;
          rect((_of(i, 1) * cols * 1.3 - y * 0.3 - t * 6) % cols, y, 1, 3,
              const Color(0x88D0D6E0));
        }
      case Weather.snow:
        for (var i = 0; i < 34; i++) {
          final y = (_of(i) * rows + t * (7 + 5 * _of(i, 2))) % rows;
          rect((_of(i, 1) * cols + sin(t + i) * 4 - t * 12) % cols, y, 1, 1,
              const Color(0xDDF4F6FF));
        }
      case Weather.embers || Weather.ash:
        for (var i = 0; i < 20; i++) {
          final y = (_of(i) * rows - t * (8 + 7 * _of(i, 2))) % rows;
          rect((_of(i, 1) * cols + sin(t * 1.4 + i) * 4 - t * 9) % cols, y, 1,
              1, i.isEven ? const Color(0xCCFFB45A) : const Color(0xCCE06A2C));
        }
      case Weather.none:
        break;
    }
  }

  @override
  bool shouldRepaint(_RoadPainter old) => old.c != c;
}
