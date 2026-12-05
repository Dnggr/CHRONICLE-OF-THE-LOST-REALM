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
      final color = sprite.colors[ch] ?? _palette[ch];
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

/// A fighter has two frames: standing, and striking. Everything faces
/// right; enemies are flipped when drawn.
class Fighter {
  final Sprite stand;
  final Sprite strike;
  const Fighter(this.stand, this.strike);

  Fighter recolor(Map<String, Color> swap) =>
      Fighter(stand.recolor(swap), strike.recolor(swap));
}

// H helm/hair  S skin  C coat  A trim  T trousers  X boots  W blade  D haft
const _personStand = Sprite([
  '................',
  '.....kkkk.......',
  '....kHHHHk......',
  '....kHSSSk....k.',
  '....kSSkSk...kWk',
  '.....kSSk....kWk',
  '....kkCCkk...kWk',
  '...kCCCCCCk..kWk',
  '...kCACCACkkkkDk',
  '...kCCCCCCSSkkDk',
  '...kCAAAACkk..k.',
  '....kCCCCk......',
  '....kTTTTk......',
  '....kTkkTk......',
  '....kTk.kTk.....',
  '...kXXk.kXXk....',
]);

const _personStrike = Sprite([
  '................',
  '......kkkk......',
  '.....kHHHHk.....',
  '.....kHSSSk.....',
  '.....kSSkSk.....',
  '......kSSk......',
  '.....kkCCkk.....',
  '....kCCCCCCkkkkk',
  '....kCACCASSDWWW',
  '....kCCCCCCkkkkk',
  '....kCAAAACk....',
  '.....kCCCCk.....',
  '....kTTTkTTk....',
  '...kTTk..kTTk...',
  '..kTk......kTk..',
  '.kXXk......kXXk.',
]);

// F fur  M dark fur  I eye  J jaw
const _beastStand = Sprite([
  '................',
  '...........k.k..',
  '..........kFkFk.',
  '.k.......kFFFFFk',
  'kFk.....kFFFIFFk',
  'kFFkkkkkFFFFFFk.',
  '.kFFFFFFFFFFkk..',
  '.kFMFFFFFMFFk...',
  '.kFFFFFFFFFFk...',
  '.kFk.kFkkFkkFk..',
  '.kFk.kFk.kFkkFk.',
  '.kk..kk..kk..kk.',
]);

const _beastStrike = Sprite([
  '...........k.k..',
  '..........kFkFk.',
  '.........kFFFFFk',
  '.k......kFFFIFFk',
  'kFk.....kFFFkkJk',
  'kFFkkkkkFFFkJJk.',
  '.kFFFFFFFFFFkk..',
  '.kFMFFFFFMFFk...',
  '.kFFFFFFFFFk....',
  '..kFk.kFkkFk.kFk',
  '.kFk..kFk..kFkk.',
  '.kk...kk....kk..',
]);

const _person = Fighter(_personStand, _personStrike);
const _beast = Fighter(_beastStand, _beastStrike);

Map<String, Color> _dress({
  required String helm,
  required String coat,
  required String trim,
  required String legs,
  String boots = 'O',
  String blade = 'E',
  String haft = 'o',
  String skin = 'p',
}) =>
    {
      'H': _palette[helm]!,
      'C': _palette[coat]!,
      'A': _palette[trim]!,
      'T': _palette[legs]!,
      'X': _palette[boots]!,
      'W': _palette[blade]!,
      'D': _palette[haft]!,
      'S': _palette[skin]!,
    };

Map<String, Color> _pelt(String fur, String dark, String eye) => {
      'F': _palette[fur]!,
      'M': _palette[dark]!,
      'I': _palette[eye]!,
      'J': _palette['R']!,
    };

class Fighters {
  static final hero = _person.recolor(
      _dress(helm: 'o', coat: 'g', trim: 'y', legs: 'B', blade: 'w'));

  static final byEnemy = <String, Fighter>{
    'cutpurse': _person.recolor(
        _dress(helm: 'O', coat: 's', trim: 'o', legs: 'o', blade: 'e')),
    'bandit': _person.recolor(
        _dress(helm: 'K', coat: 'o', trim: 'r', legs: 'O', blade: 'E')),
    'caravan_guard': _person.recolor(
        _dress(helm: 'e', coat: 'b', trim: 'y', legs: 'B', blade: 'w')),
    'deserter': _person.recolor(
        _dress(helm: 'e', coat: 'e', trim: 'K', legs: 'K', blade: 'E')),
    'sea_raider': _person.recolor(
        _dress(helm: 'r', coat: 'B', trim: 'R', legs: 'm', blade: 'E')),
    'legion_soldier': _person.recolor(_dress(
        helm: 'K', coat: 'K', trim: 'm', legs: 'K',
        boots: 'k', blade: 'm', haft: 'K', skin: 'e')),
    'wolf': _beast.recolor(_pelt('e', 'K', 'y')),
    'blight_hound': _beast.recolor(_pelt('E', 'e', 'w')),
  };
}

// --- Scenery, for the story pictures -----------------------------------

class Scenery {
  static const tree = Sprite([
    '...GGG...',
    '..GgggG..',
    '.GggGggG.',
    'GggggggG.',
    '.GgGgggG.',
    '..GGGGG..',
    '....O....',
    '....O....',
    '...OOO...',
  ]);

  static const pine = Sprite([
    '...G...',
    '..GgG..',
    '..GgG..',
    '.GgggG.',
    '.GgggG.',
    'GgggggG',
    '...O...',
    '...O...',
  ]);

  static const deadTree = Sprite([
    '.k...k..',
    '..k.k...',
    '..k.k.k.',
    '...kkk..',
    '...kk...',
    '...kk...',
    '..kkk...',
  ]);

  static const house = Sprite([
    '.....rr.....',
    '...rrrrrr.K.',
    '..rrrrrrrrK.',
    '.rrrrrrrrrr.',
    'rrrrrrrrrrrr',
    '.ssssssssss.',
    '.sYYsssoOss.',
    '.sYYsssoOss.',
    '.ssssssoOss.',
  ]);

  static const darkHouse = Sprite([
    '.....KK.....',
    '...KKKKKK.k.',
    '..KKKKKKKKk.',
    '.KKKKKKKKKK.',
    'KKKKKKKKKKKK',
    '.kkkkkkkkkk.',
    '.kYYkkkkkkk.',
    '.kYYkkkkkkk.',
    '.kkkkkkkkkk.',
  ]);

  static const tower = Sprite([
    'e.e.e.e',
    'eeeeeee',
    '.EEEEE.',
    '.EEkEE.',
    '.EEkEE.',
    '.EEEEE.',
    '.EEEEE.',
    '.EEkEE.',
    '.EEEEE.',
    '.EEEEE.',
    '.EEEEE.',
    'eEEEEEe',
  ]);

  static const pillar = Sprite([
    'eEe',
    '.E.',
    '.e.',
    '.e.',
    '.K.',
    '.K.',
    '.k.',
    'kkk',
  ]);

  static const brokenPillar = Sprite([
    '.e.',
    '.K.',
    '.k.',
    'kkk',
  ]);

  static const tent = Sprite([
    '....r....',
    '....v....',
    '...vsv...',
    '..vvsvv..',
    '.vvvsvvv.',
    'vvvvkvvvv',
    'vvvkkkvvv',
  ]);

  static const ship = Sprite([
    '......k.......',
    '....rrk.......',
    '...rrrk.......',
    '..rrrrk.......',
    '..rrrrk.......',
    '...rrrk.......',
    '......k.....k.',
    'OOOOOOOOOOOOO.',
    '.OoooooooooO..',
    '..OOOOOOOOO...',
  ]);

  static const dragon = Sprite([
    '...........kk.........',
    '..k.......kkkk........',
    '.kkk.....kkkkkk.......',
    'kkkkkk..kkkkkkkk......',
    '..kkkkkkkkkkkkkkkk....',
    '....kkkkkkkkkkkkkkkfk.',
    '......kkkkkkkk..kkkkk.',
    '.......kk..kk.........',
  ]);

  /// The thing in the square. Deliberately has nothing in the gap.
  static const door = Sprite([
    '.eeeeeeee.',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEykkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
    'eEEEEkkEEe',
  ]);

  static const wagon = Sprite([
    '.vvvvvvvv...',
    'vvvvvvvvvv..',
    'vsvvvsvvvv..',
    'oooooooooooo',
    '.OOOOOOOOOO.',
    '..kk....kk..',
    '.k..k..k..k.',
    '..kk....kk..',
  ]);

  static const signpost = Sprite([
    'ooooo..',
    'oOOOoo.',
    'ooooo..',
    '..O....',
    '.ooooo.',
    'ooOOOo.',
    '.ooooo.',
    '..O....',
    '..O....',
    '..O....',
  ]);

  static const well = Sprite([
    '.rrrrr.',
    'rrrrrrr',
    '.O...O.',
    '.O.k.O.',
    '.eeeee.',
    '.eEeEe.',
    '.eeeee.',
  ]);

  static const gate = Sprite([
    'O.........O',
    'OrrrrrrrrrO',
    'O.........O',
    'O.........O',
    'O.........O',
    'O.........O',
  ]);

  static const bookstand = Sprite([
    '.kkkkkkkk.',
    'kvvvvkvvvk',
    'kvssvkvssk',
    'kvvvvkvvvk',
    'kvssvkvssk',
    '.kkkkkkkk.',
    '....oo....',
    '....oo....',
    '...oooo...',
  ]);

  static const kneeler = Sprite([
    '.kk.',
    '.kk.',
    'kkkk',
    'kkkk',
  ]);

  static const walker = Sprite([
    '.o.',
    '.p.',
    'ggg',
    '.g.',
    'B.B',
  ]);
}
