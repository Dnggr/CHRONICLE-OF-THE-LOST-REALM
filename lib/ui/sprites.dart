import 'package:flutter/material.dart';

part 'fighter_art.dart';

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

/// Lower-case letters in fighter art are the shadow side of the
/// upper-case one, so a recolour carries its own shading.
const _shadowOf = {
  'h': 'H',
  'n': 'S',
  'c': 'C',
  'a': 'A',
  't': 'T',
  'x': 'X',
  'u': 'W',
  'd': 'D',
  'l': 'F',
};
const _shadowInk = Color(0xFF2B1F3A);

Color? _colorOf(Sprite sprite, String ch) {
  final direct = sprite.colors[ch] ?? _palette[ch];
  if (direct != null) return direct;
  final base = _shadowOf[ch];
  if (base == null) return null;
  final c = sprite.colors[base] ?? _palette[base];
  return c == null ? null : Color.lerp(c, _shadowInk, 0.34);
}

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

/// A fighter's frames, drawn by tool/pixel_fighters.py. Everything faces
/// right; enemies are flipped when drawn.
class Fighter {
  final Sprite stand;
  final Sprite breathe;
  final Sprite windup;
  final Sprite strike;
  final Sprite hurt;
  const Fighter(this.stand, this.breathe, this.windup, this.strike, this.hurt);

  Fighter recolor(Map<String, Color> swap) => Fighter(
        stand.recolor(swap),
        breathe.recolor(swap),
        windup.recolor(swap),
        strike.recolor(swap),
        hurt.recolor(swap),
      );

  /// The frame for a moment of an exchange: [move] 0..1 is the attack's
  /// reach, [breath] 0..1 the idle rise and fall.
  Sprite frame({double move = 0, double breath = 0, bool hurtNow = false}) {
    if (hurtNow) return hurt;
    if (move > 0.55) return strike;
    if (move > 0.08) return windup;
    return breath > 0.5 ? breathe : stand;
  }
}

const _person = Fighter(
    _personStand, _personBreathe, _personWindup, _personStrike, _personHurt);
const _dagger = Fighter(
    _daggerStand, _daggerBreathe, _daggerWindup, _daggerStrike, _daggerHurt);
const _axe = Fighter(_axeStand, _axeBreathe, _axeWindup, _axeStrike, _axeHurt);
const _spear =
    Fighter(_spearStand, _spearBreathe, _spearWindup, _spearStrike, _spearHurt);
const _helmed = Fighter(
    _helmedStand, _helmedBreathe, _helmedWindup, _helmedStrike, _helmedHurt);
const _hooded = Fighter(
    _hoodedStand, _hoodedBreathe, _hoodedWindup, _hoodedStrike, _hoodedHurt);
const _beast =
    Fighter(_beastStand, _beastBreathe, _beastWindup, _beastStrike, _beastHurt);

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
  /// The default hero, for anything without a character to read.
  static final hero = _person
      .recolor(_dress(helm: 'o', coat: 'g', trim: 'y', legs: 'B', blade: 'w'));

  /// What a weapon is drawn as, from its name.
  static String weaponKind(String? weapon) {
    final w = (weapon ?? '').toLowerCase();
    if (w.isEmpty) return 'fist';
    if (w.contains('bow')) return 'bow';
    if (w.contains('wand') || w.contains('staff')) return 'staff';
    if (w.contains('dagger') || w.contains('knife')) return 'dagger';
    if (w.contains('spear') || w.contains('halberd') || w.contains('pike')) {
      return 'spear';
    }
    if (w.contains('axe') || w.contains('billhook')) return 'axe';
    if (w.contains('cudgel') || w.contains('club') || w.contains('mace')) {
      return 'club';
    }
    return 'sword';
  }

  /// Each origin's look: headgear and colours.
  static const _origins = <String, (String?, Map<String, String>)>{
    'wanderer': ('hood', {'helm': 'o', 'coat': 'g', 'trim': 'y', 'legs': 'B'}),
    'civilian': (null, {'helm': 'o', 'coat': 'o', 'trim': 's', 'legs': 'O'}),
    'royal_heir': (
      'crown',
      {'helm': 'Y', 'coat': 'B', 'trim': 'y', 'legs': 'K'}
    ),
    'elf': ('hood', {'helm': 'G', 'coat': 'G', 'trim': 'Y', 'legs': 'O'}),
    'dwarf': ('helm', {'helm': 'e', 'coat': 'r', 'trim': 'y', 'legs': 'O'}),
    'vampire': (
      null,
      {'helm': 'K', 'coat': 'K', 'trim': 'r', 'legs': 'B', 'skin': 'E'}
    ),
    'mercenary': ('helm', {'helm': 'E', 'coat': 'e', 'trim': 'r', 'legs': 'K'}),
    'orc': (
      null,
      {'helm': 'K', 'coat': 'o', 'trim': 'O', 'legs': 'O', 'skin': 'g'}
    ),
    'demon': (
      'horns',
      {'helm': 'K', 'coat': 'K', 'trim': 'f', 'legs': 'm', 'skin': 'R'}
    ),
  };

  /// The hero as they are: their origin's look, holding what they hold.
  static Fighter forHero(List<String> originTags, String? weapon) {
    final origin =
        _origins.keys.firstWhere(originTags.contains, orElse: () => 'wanderer');
    final (gear, d) = _origins[origin]!;
    final kind = weaponKind(weapon);
    final body = _heroBodies['$kind|${gear ?? 'bare'}']!;
    return body.recolor(_dress(
      helm: d['helm']!,
      coat: d['coat']!,
      trim: d['trim']!,
      legs: d['legs']!,
      skin: d['skin'] ?? 'p',
      blade: kind == 'bow' ? 'E' : 'w',
    ));
  }

  static final byEnemy = <String, Fighter>{
    'cutpurse': _dagger.recolor(
        _dress(helm: 'O', coat: 's', trim: 'o', legs: 'o', blade: 'e')),
    'bandit': _axe.recolor(
        _dress(helm: 'K', coat: 'o', trim: 'r', legs: 'O', blade: 'E')),
    // Big and plain: a brown coat, no helm, a club.
    'toll_bruiser': _axe.recolor(
        _dress(helm: 'o', coat: 'O', trim: 'K', legs: 'K', blade: 'O')),
    // A farmer in a levy coat gone to rags.
    'hungry_levyman': _axe.recolor(
        _dress(helm: 'O', coat: 'e', trim: 'o', legs: 'o', blade: 'E')),
    // Crown red over mail.
    'gate_patrol': _spear.recolor(
        _dress(helm: 'e', coat: 'r', trim: 'y', legs: 'K', blade: 'w')),
    'palace_halberdiers': _spear.recolor(
        _dress(helm: 'E', coat: 'B', trim: 'y', legs: 'B', blade: 'w')),
    'lamp_mob': _dagger.recolor(
        _dress(helm: 'O', coat: 'o', trim: 'y', legs: 'O', blade: 'e')),
    'caravan_guard': _spear.recolor(
        _dress(helm: 'e', coat: 'b', trim: 'y', legs: 'B', blade: 'w')),
    'deserter': _helmed.recolor(
        _dress(helm: 'e', coat: 'e', trim: 'K', legs: 'K', blade: 'E')),
    'sea_raider': _axe.recolor(
        _dress(helm: 'r', coat: 'B', trim: 'R', legs: 'm', blade: 'E')),
    'legion_soldier': _spear.recolor(_dress(
        helm: 'K',
        coat: 'K',
        trim: 'm',
        legs: 'K',
        boots: 'k',
        blade: 'm',
        haft: 'K',
        skin: 'e')),
    'reckoner': _hooded.recolor(
        _dress(helm: 'm', coat: 'B', trim: 'y', legs: 'K', blade: 'w')),
    'wolf': _beast.recolor(_pelt('e', 'K', 'y')),
    'blight_hound': _beast.recolor(_pelt('E', 'e', 'w')),
  };
}
