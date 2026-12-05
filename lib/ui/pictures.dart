import 'dart:math';

import 'package:flutter/material.dart';

import 'pixel.dart';
import 'sprites.dart';

enum Weather { none, rain, snow, embers, ash }

/// A sprite placed in a picture. [x] is its left edge and [foot] the row
/// its bottom sits on, both in picture pixels (the picture is 96 x 54).
class Stamp {
  final Sprite sprite;
  final int x;
  final int foot;
  final bool flip;
  const Stamp(this.sprite, this.x, this.foot, {this.flip = false});
}

/// One story picture, built from a sky, hills, ground and stamps rather
/// than painted whole, so twelve pictures share one small set of sprites.
class Picture {
  final Color skyTop;
  final Color skyLow;
  final Color hills;
  final Color ground;
  final Color? orb;
  final double orbX;
  final double orbY;
  final bool stars;
  final bool sea;
  final Weather weather;
  final List<Stamp> stamps;

  const Picture({
    required this.skyTop,
    required this.skyLow,
    required this.hills,
    required this.ground,
    this.orb,
    this.orbX = 72,
    this.orbY = 12,
    this.stars = false,
    this.sea = false,
    this.weather = Weather.none,
    this.stamps = const [],
  });
}

const _w = 96;
const _h = 54;
const _horizon = 40;

class PixelPicture extends StatefulWidget {
  final Picture picture;
  const PixelPicture(this.picture, {super.key});

  @override
  State<PixelPicture> createState() => _PixelPictureState();
}

class _PixelPictureState extends State<PixelPicture>
    with SingleTickerProviderStateMixin {
  late final _clock =
      AnimationController(vsync: this, duration: const Duration(seconds: 6));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // Weather and water move; with reduced motion the picture holds still.
    if (MediaQuery.of(context).disableAnimations) {
      _clock.stop();
    } else if (!_clock.isAnimating) {
      _clock.repeat();
    }
  }

  @override
  void dispose() {
    _clock.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        border: Border.all(color: Px.of(context).text, width: Px.unit),
      ),
      child: AspectRatio(
        aspectRatio: _w / _h,
        child: RepaintBoundary(
          child: AnimatedBuilder(
            animation: _clock,
            builder: (context, _) => CustomPaint(
              painter: _PicturePainter(widget.picture, _clock.value),
            ),
          ),
        ),
      ),
    );
  }
}

class _PicturePainter extends CustomPainter {
  final Picture p;
  final double t;
  _PicturePainter(this.p, this.t);

  @override
  void paint(Canvas canvas, Size size) {
    final px = size.width / _w;
    final paint = Paint()..isAntiAlias = false;
    void rect(num x, num y, num w, num h, Color c) {
      paint.color = c;
      canvas.drawRect(
          Rect.fromLTWH(x * px, y * px, w * px + 0.5, h * px + 0.5), paint);
    }

    canvas.clipRect(Offset.zero & size);

    // Sky in hard bands: a gradient would not be pixel art.
    const bands = 8;
    for (var i = 0; i < bands; i++) {
      rect(0, i * _horizon / bands, _w, _horizon / bands + 1,
          Color.lerp(p.skyTop, p.skyLow, i / (bands - 1))!);
    }

    if (p.stars) {
      final r = Random(7);
      for (var i = 0; i < 40; i++) {
        final x = r.nextInt(_w), y = r.nextInt(_horizon - 8);
        // Each star blinks on its own beat.
        if (((t * 6 + i * 0.37) % 1) > 0.12) rect(x, y, 1, 1, Px.vellum);
      }
    }

    final orb = p.orb;
    if (orb != null) {
      for (var dy = -5; dy <= 5; dy++) {
        final half = sqrt(25.0 - dy * dy).round();
        rect(p.orbX - half, p.orbY + dy, half * 2, 1, orb);
      }
    }

    // Far hills: a fixed stepped ridge line.
    for (var x = 0; x < _w; x += 2) {
      final ridge = (sin(x * 0.11) * 4 + sin(x * 0.045 + 2) * 5).round();
      rect(x, _horizon - 7 - ridge, 2, 8 + ridge, p.hills);
    }

    rect(0, _horizon, _w, _h - _horizon, p.ground);
    if (p.sea) {
      final light = Color.lerp(p.ground, Px.vellum, 0.35)!;
      for (var row = 0; row < 5; row++) {
        final y = _horizon + 2 + row * 3;
        final shift = ((t * 12 + row * 5) % 12).floor();
        for (var x = -12 + shift; x < _w; x += 12) {
          rect(x + row * 2, y, 5, 1, light);
        }
      }
    } else {
      // A few darker tufts so the ground is not a flat slab.
      final dark = Color.lerp(p.ground, Px.ink, 0.25)!;
      final r = Random(3);
      for (var i = 0; i < 26; i++) {
        rect(r.nextInt(_w), _horizon + 1 + r.nextInt(_h - _horizon - 1),
            2, 1, dark);
      }
    }

    for (final s in p.stamps) {
      paintSprite(
        canvas,
        s.sprite,
        Offset(s.x * px, (s.foot - s.sprite.height) * px),
        px,
        flip: s.flip,
      );
    }

    _weather(rect);
  }

  void _weather(void Function(num, num, num, num, Color) rect) {
    final r = Random(11);
    switch (p.weather) {
      case Weather.none:
        return;
      case Weather.rain:
        for (var i = 0; i < 46; i++) {
          final x = r.nextInt(_w + 20), y0 = r.nextInt(_h);
          final y = (y0 + t * _h * 4) % _h;
          rect(x - y * 0.25, y, 1, 3, const Color(0x99C2BEC6));
        }
      case Weather.snow:
        for (var i = 0; i < 34; i++) {
          final x0 = r.nextInt(_w), y0 = r.nextInt(_h);
          final y = (y0 + t * _h) % _h;
          rect(x0 + sin(t * 2 * pi + i) * 2, y, 1, 1, Px.vellum);
        }
      case Weather.embers:
        for (var i = 0; i < 26; i++) {
          final x0 = r.nextInt(_w), y0 = r.nextInt(_h);
          final y = (y0 - t * _h * 2) % _h;
          rect(x0 + sin(t * 4 * pi + i) * 3, y, 1, 1,
              i.isEven ? const Color(0xFFE07B2E) : Px.gold);
        }
      case Weather.ash:
        for (var i = 0; i < 30; i++) {
          final x0 = r.nextInt(_w), y0 = r.nextInt(_h);
          final y = (y0 + t * _h * 0.5) % _h;
          rect((x0 + t * 20 + sin(i + t * 2 * pi) * 2) % _w, y, 1, 1,
              const Color(0xAA8C8791));
        }
    }
  }

  @override
  bool shouldRepaint(_PicturePainter old) => old.t != t || old.p != p;
}

const _day = Color(0xFF9CC4D8);
const _dayLow = Color(0xFFE8DCB8);
const _dusk = Color(0xFF5C3A6E);
const _duskLow = Color(0xFFE07B2E);
const _night = Color(0xFF14121C);
const _nightLow = Color(0xFF2B3350);
const _grey = Color(0xFF6E7480);
const _greyLow = Color(0xFFB8B4AC);
const _grass = Color(0xFF4F7A45);
const _mud = Color(0xFF5A4632);
const _stone = Color(0xFF55505C);

/// Pictures by the scene they open. Shown under the arc title.
class Pictures {
  static const all = <String, Picture>{
    'prologue_start': Picture(
      skyTop: _night, skyLow: _nightLow, hills: Color(0xFF1F1A24),
      ground: Color(0xFF2E2733), orb: Px.vellum, orbX: 20, orbY: 11,
      stars: true,
      stamps: [Stamp(Scenery.bookstand, 43, 48)],
    ),
    'chapter1_harvest_intro': Picture(
      skyTop: _day, skyLow: _dayLow, hills: Color(0xFF7C9A5E),
      ground: Color(0xFFC9A227), orb: Color(0xFFF6F1E0),
      stamps: [
        Stamp(Scenery.house, 12, 44),
        Stamp(Scenery.tree, 30, 43),
        Stamp(Scenery.deadTree, 60, 45),
        Stamp(Scenery.well, 46, 47),
        Stamp(Scenery.walker, 78, 50),
      ],
    ),
    'event1_toll_trouble': Picture(
      skyTop: _grey, skyLow: _greyLow, hills: Color(0xFF6A7C5A),
      ground: _mud, weather: Weather.rain,
      stamps: [
        Stamp(Scenery.gate, 52, 46),
        Stamp(Scenery.wagon, 20, 48),
        Stamp(Scenery.tower, 70, 44),
        Stamp(Scenery.walker, 44, 49),
      ],
    ),
    'event2_envoy': Picture(
      skyTop: _dusk, skyLow: _duskLow, hills: Color(0xFF3A2E48),
      ground: Color(0xFF4A3F38), orb: Color(0xFFE07B2E), orbX: 80, orbY: 30,
      stamps: [
        Stamp(Scenery.tent, 8, 46),
        Stamp(Scenery.tent, 22, 48),
        Stamp(Scenery.tent, 40, 45),
        Stamp(Scenery.pine, 60, 44),
        Stamp(Scenery.pine, 68, 46),
        Stamp(Scenery.walker, 54, 50),
      ],
    ),
    'event3_empty_ground': Picture(
      skyTop: _grey, skyLow: _dayLow, hills: Color(0xFF7A7468),
      ground: Color(0xFF5E584E), weather: Weather.ash,
      stamps: [
        Stamp(Scenery.pillar, 20, 46),
        Stamp(Scenery.pillar, 32, 44),
        Stamp(Scenery.brokenPillar, 44, 45),
        Stamp(Scenery.pillar, 56, 44),
        Stamp(Scenery.brokenPillar, 68, 47),
        Stamp(Scenery.pillar, 78, 46),
        Stamp(Scenery.walker, 47, 51),
      ],
    ),
    'dragon_smoke': Picture(
      skyTop: Color(0xFF3A2A30), skyLow: _duskLow, hills: Color(0xFF2A2228),
      ground: Color(0xFF3F4A38), weather: Weather.embers,
      stamps: [
        Stamp(Scenery.dragon, 40, 18),
        Stamp(Scenery.pine, 6, 45),
        Stamp(Scenery.pine, 14, 47),
        Stamp(Scenery.house, 62, 47),
        Stamp(Scenery.walker, 34, 51),
      ],
    ),
    'event4_cough': Picture(
      skyTop: Color(0xFF4A4E58), skyLow: _grey, hills: Color(0xFF4C5448),
      ground: Color(0xFF3E4438), weather: Weather.rain,
      stamps: [
        Stamp(Scenery.house, 34, 46),
        Stamp(Scenery.wagon, 54, 48),
        Stamp(Scenery.deadTree, 14, 46),
        Stamp(Scenery.deadTree, 80, 47),
      ],
    ),
    'event5_kings_health': Picture(
      skyTop: _dusk, skyLow: Color(0xFFC4453A), hills: Color(0xFF3A2E48),
      ground: _stone, orb: Color(0xFFEAD27A), orbX: 16, orbY: 26,
      stamps: [
        Stamp(Scenery.tower, 28, 44),
        Stamp(Scenery.tower, 44, 41),
        Stamp(Scenery.tower, 60, 44),
        Stamp(Scenery.darkHouse, 74, 47),
        Stamp(Scenery.darkHouse, 6, 48),
      ],
    ),
    'event6_strange_sails': Picture(
      skyTop: _day, skyLow: _greyLow, hills: Color(0xFF5B6C8C),
      ground: Color(0xFF2B4A66), sea: true, orb: Color(0xFFF6F1E0),
      orbX: 18, orbY: 10,
      stamps: [
        Stamp(Scenery.ship, 12, 46),
        Stamp(Scenery.ship, 44, 43),
        Stamp(Scenery.ship, 72, 48),
      ],
    ),
    'event7_omens': Picture(
      skyTop: _night, skyLow: Color(0xFF2A1F2E), hills: Color(0xFF14121C),
      ground: Color(0xFF1F1A24), stars: true, weather: Weather.ash,
      stamps: [
        Stamp(Scenery.darkHouse, 40, 47),
        Stamp(Scenery.deadTree, 20, 46),
        Stamp(Scenery.deadTree, 70, 45),
      ],
    ),
    'event8_revealed': Picture(
      skyTop: Color(0xFF14121C), skyLow: Color(0xFF8C2F39),
      hills: Color(0xFF1F1A24), ground: Color(0xFF2E2733),
      weather: Weather.embers,
      stamps: [
        Stamp(Scenery.door, 43, 46),
        Stamp(Scenery.kneeler, 10, 50),
        Stamp(Scenery.kneeler, 18, 52),
        Stamp(Scenery.kneeler, 26, 50),
        Stamp(Scenery.kneeler, 34, 52),
        Stamp(Scenery.kneeler, 58, 52),
        Stamp(Scenery.kneeler, 66, 50),
        Stamp(Scenery.kneeler, 74, 52),
        Stamp(Scenery.kneeler, 82, 50),
      ],
    ),
    'event8_survived': Picture(
      skyTop: Color(0xFF7FA8C4), skyLow: Color(0xFFEAD27A),
      hills: Color(0xFF6A7C5A), ground: _grass, orb: Color(0xFFF6F1E0),
      orbX: 70, orbY: 30,
      stamps: [
        Stamp(Scenery.tower, 14, 44),
        Stamp(Scenery.tree, 34, 45),
        Stamp(Scenery.walker, 60, 50),
      ],
    ),
    'event7_survival_coda': Picture(
      skyTop: Color(0xFF7FA8C4), skyLow: Color(0xFFEAD27A),
      hills: Color(0xFF6A7C5A), ground: _grass, orb: Color(0xFFF6F1E0),
      orbX: 24, orbY: 30,
      stamps: [
        Stamp(Scenery.house, 44, 46),
        Stamp(Scenery.tree, 64, 45),
        Stamp(Scenery.well, 30, 48),
      ],
    ),
    'road_crossroads': Picture(
      skyTop: _day, skyLow: _dayLow, hills: Color(0xFF7C9A5E),
      ground: _grass, orb: Color(0xFFF6F1E0), orbX: 80, orbY: 10,
      stamps: [
        Stamp(Scenery.signpost, 46, 48),
        Stamp(Scenery.well, 26, 47),
        Stamp(Scenery.house, 62, 45),
        Stamp(Scenery.tree, 8, 45),
        Stamp(Scenery.walker, 38, 51),
      ],
    ),
  };
}
