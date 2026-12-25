import 'package:flutter/material.dart';

/// Pixel art drawn in code: each sprite is rows of characters, each
/// character a colour. No image files, no asset pipeline, and it stays
/// sharp at any size. '.' is transparent; rows may be ragged.
class Sprite {
  final List<String> rows;

  /// Per-sprite colour overrides, so one drawing can be several people
  /// (a bandit and a guard share a body and differ in coat and helm).
  final Map<String, Color> colors;

  const Sprite(this.rows, [this.colors = const {}]);

  int get width => rows.fold(0, (w, r) => r.length > w ? r.length : w);
  int get height => rows.length;

  Sprite recolor(Map<String, Color> swap) => Sprite(rows, {...colors, ...swap});
}

const _palette = <String, Color>{
  'k': Color(0xFF1F1A24), // ink outline
  'K': Color(0xFF2E2733),
  'v': Color(0xFFE8DCB8), // vellum
  's': Color(0xFFD3C59B),
  'r': Color(0xFF8C2F39), // oxblood
  'R': Color(0xFFC4453A),
  'g': Color(0xFF3F7D6E), // verdigris
  'G': Color(0xFF2A5548),
  'y': Color(0xFFC9A227), // gold
  'Y': Color(0xFFEAD27A),
  'o': Color(0xFF7A5230), // wood
  'O': Color(0xFF4A3220),
  'b': Color(0xFF5B6C8C), // slate blue
  'B': Color(0xFF2B3350),
  'e': Color(0xFF8C8791), // stone
  'E': Color(0xFFC2BEC6),
  'p': Color(0xFFD9A679), // skin
  'm': Color(0xFF5C3A6E), // dusk purple
  'f': Color(0xFFE07B2E), // flame
  'w': Color(0xFFF6F1E0),
};

Color? _colorOf(Sprite sprite, String ch) => sprite.colors[ch] ?? _palette[ch];

void paintSprite(
  Canvas canvas,
  Sprite sprite,
  Offset origin,
  double pixel, {
  bool flip = false,
  Color? flash,
}) {
  final paint = Paint()..isAntiAlias = false;
  final w = sprite.width;
  for (var y = 0; y < sprite.rows.length; y++) {
    final row = sprite.rows[y];
    for (var x = 0; x < row.length; x++) {
      final ch = row[x];
      final color = _colorOf(sprite, ch);
      if (color == null) continue;
      paint.color = flash ?? color;
      final px = flip ? w - 1 - x : x;
      // +0.5 overlap hides hairline seams between pixels on odd scales.
      canvas.drawRect(
        Rect.fromLTWH(origin.dx + px * pixel, origin.dy + y * pixel,
            pixel + 0.5, pixel + 0.5),
        paint,
      );
    }
  }
}

class SpriteView extends StatelessWidget {
  final Sprite sprite;
  final double pixel;
  final bool flip;
  final Color? flash;

  const SpriteView(
    this.sprite, {
    super.key,
    this.pixel = 5,
    this.flip = false,
    this.flash,
  });

  @override
  Widget build(BuildContext context) => CustomPaint(
        size: Size(sprite.width * pixel, sprite.height * pixel),
        painter: _SpritePainter(sprite, pixel, flip, flash),
      );
}

class _SpritePainter extends CustomPainter {
  final Sprite sprite;
  final double pixel;
  final bool flip;
  final Color? flash;
  _SpritePainter(this.sprite, this.pixel, this.flip, this.flash);

  @override
  void paint(Canvas canvas, Size size) =>
      paintSprite(canvas, sprite, Offset.zero, pixel, flip: flip, flash: flash);

  @override
  bool shouldRepaint(_SpritePainter old) =>
      old.sprite != sprite ||
      old.pixel != pixel ||
      old.flip != flip ||
      old.flash != flash;
}
