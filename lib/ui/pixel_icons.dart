import 'package:flutter/material.dart';

/// One-colour pixel icons, in place of the stock Material ones, so a
/// button's glyph is drawn the same way as everything around it. '#' is
/// a pixel; the icon takes its colour from where it is used.
class PxGlyph {
  final List<String> rows;
  const PxGlyph(this.rows);

  int get width => rows.fold(0, (w, r) => r.length > w ? r.length : w);
  int get height => rows.length;

  static const back = PxGlyph([
    '...#.....',
    '..##.....',
    '.##......',
    '#########',
    '#########',
    '.##......',
    '..##.....',
    '...#.....',
  ]);

  static const check = PxGlyph([
    '........#',
    '.......##',
    '......##.',
    '#....##..',
    '##..##...',
    '.####....',
    '..##.....',
  ]);

  static const plus = PxGlyph([
    '...##...',
    '...##...',
    '...##...',
    '########',
    '########',
    '...##...',
    '...##...',
    '...##...',
  ]);

  static const minus = PxGlyph([
    '........',
    '........',
    '........',
    '########',
    '########',
    '........',
    '........',
    '........',
  ]);

  /// A fight.
  static const sword = PxGlyph([
    '........##',
    '.......###',
    '......###.',
    '.....###..',
    '#...###...',
    '##.###....',
    '.####.....',
    '..###.....',
    '.#.##.....',
    '#...##....',
  ]);

  /// Something the hero may not come back from.
  static const skull = PxGlyph([
    '..######..',
    '.########.',
    '##########',
    '#..####..#',
    '#..####..#',
    '####..####',
    '.########.',
    '..######..',
    '..#.##.#..',
    '..#.##.#..',
  ]);

  static const coin = PxGlyph([
    '..######..',
    '.#......#.',
    '#...##...#',
    '#..####..#',
    '#..##....#',
    '#..####..#',
    '#....##..#',
    '#..####..#',
    '.#..##..#.',
    '..######..',
  ]);

  /// Something said aloud.
  static const speech = PxGlyph([
    '.########.',
    '#........#',
    '#.######.#',
    '#........#',
    '#.####...#',
    '#........#',
    '.###.####.',
    '..#.#.....',
    '..##......',
    '..#.......',
  ]);

  /// Something done.
  static const forward = PxGlyph([
    '..#.....',
    '..##....',
    '..###...',
    '..####..',
    '..#####.',
    '..####..',
    '..###...',
    '..##....',
    '..#.....',
  ]);

  static const lock = PxGlyph([
    '..####..',
    '.#....#.',
    '.#....#.',
    '########',
    '########',
    '###..###',
    '###..###',
    '########',
    '########',
  ]);

  /// Seeing with somebody else's eyes.
  static const eye = PxGlyph([
    '...######...',
    '..#......#..',
    '.#..####..#.',
    '#..##..##..#',
    '#..##..##..#',
    '.#..####..#.',
    '..#......#..',
    '...######...',
  ]);

  /// A lesson: a small lit lamp.
  static const lamp = PxGlyph([
    '....##....',
    '...#..#...',
    '..######..',
    '..#....#..',
    '..#.##.#..',
    '..#.##.#..',
    '..#.##.#..',
    '..#....#..',
    '..######..',
    '.########.',
  ]);

  /// A die showing five, for "roll at random".
  static const die = PxGlyph([
    '.########.',
    '#........#',
    '#.##..##.#',
    '#.##..##.#',
    '#...##...#',
    '#...##...#',
    '#.##..##.#',
    '#.##..##.#',
    '#........#',
    '.########.',
  ]);

  static const book = PxGlyph([
    '.####..####.',
    '#....##....#',
    '#.##.##.##.#',
    '#....##....#',
    '#.##.##.##.#',
    '#....##....#',
    '#.##.##.##.#',
    '#....##....#',
    '.####..####.',
    '.....##.....',
  ]);

  static const grave = PxGlyph([
    '..#####..',
    '.#.....#.',
    '#.......#',
    '#...#...#',
    '#..###..#',
    '#...#...#',
    '#...#...#',
    '#.......#',
    '#.......#',
    '#########',
  ]);

  static const down = PxGlyph([
    '#.......#',
    '##.....##',
    '.##...##.',
    '..##.##..',
    '...###...',
    '....#....',
  ]);

  static const up = PxGlyph([
    '....#....',
    '...###...',
    '..##.##..',
    '.##...##.',
    '##.....##',
    '#.......#',
  ]);

  static const note = PxGlyph([
    '...##...',
    '...###..',
    '...#.##.',
    '...#..#.',
    '...#....',
    '...#....',
    '.###....',
    '####....',
    '####....',
    '.##.....',
  ]);

  static const speaker = PxGlyph([
    '....#......',
    '...##...#..',
    '#####.#..#.',
    '#####..#.#.',
    '#####..#.#.',
    '#####.#..#.',
    '...##...#..',
    '....#......',
  ]);
}

/// Draws a [PxGlyph] [size] tall (by its longer side), in [color].
class PxIcon extends StatelessWidget {
  final PxGlyph glyph;
  final double size;
  final Color? color;
  final String? semanticLabel;
  const PxIcon(this.glyph,
      {super.key, this.size = 20, this.color, this.semanticLabel});

  @override
  Widget build(BuildContext context) {
    final ink = color ?? IconTheme.of(context).color ?? Colors.black;
    final side = glyph.width > glyph.height ? glyph.width : glyph.height;
    final pixel = size / side;
    final icon = SizedBox(
      width: size,
      height: size,
      child: Center(
        child: CustomPaint(
          size: Size(glyph.width * pixel, glyph.height * pixel),
          painter: _GlyphPainter(glyph, pixel, ink),
        ),
      ),
    );
    return semanticLabel == null
        ? ExcludeSemantics(child: icon)
        : Semantics(label: semanticLabel, child: ExcludeSemantics(child: icon));
  }
}

class _GlyphPainter extends CustomPainter {
  final PxGlyph glyph;
  final double pixel;
  final Color color;
  _GlyphPainter(this.glyph, this.pixel, this.color);

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..isAntiAlias = false;
    for (var y = 0; y < glyph.rows.length; y++) {
      final row = glyph.rows[y];
      for (var x = 0; x < row.length; x++) {
        if (row[x] != '#') continue;
        canvas.drawRect(
            Rect.fromLTWH(x * pixel, y * pixel, pixel + 0.4, pixel + 0.4),
            paint);
      }
    }
  }

  @override
  bool shouldRepaint(_GlyphPainter old) =>
      old.glyph != glyph || old.pixel != pixel || old.color != color;
}
