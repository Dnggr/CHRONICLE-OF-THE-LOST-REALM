import '../../data/items.dart';
import '../../data/weapons.dart';
import '../../models/character_state.dart';
import 'rig.dart';

export '../../data/weapons.dart' show Hold;

enum Coat { cloth, leather, mail, plate, robe, pelt }

enum Gear {
  none,
  hood,
  helm,
  kettle,
  crown,
  horns,
  legion,
  cap,
  bandana,
  plume
}

enum Hair { none, short, long, braid, tail }

/// Everything that makes one fighter look like themself.
class Look {
  final double height, bulk;
  final bool woman;
  final Ramp skin, hair, coat, trim, legs, boots, metal, blade, haft;
  final Hair hairStyle;
  final bool beard, tusks, ears;
  final Gear gear;
  final Coat dress;
  final bool shoulders;
  final Ramp? cloak;
  final Hold hold;
  final bool shield, book, twin;

  /// A blade that is more than steel shines this colour.
  final int? glow;
  final int eye;

  Look({
    this.height = 1,
    this.bulk = 1,
    this.woman = false,
    int skin = 0xFFD9A679,
    int hair = 0xFF5B3A22,
    int coat = 0xFF3F7D6E,
    int trim = 0xFFC9A227,
    int legs = 0xFF3A4266,
    int boots = 0xFF4A3220,
    int metal = 0xFF9AA0AC,
    int blade = 0xFFC9CDD6,
    int haft = 0xFF7A5230,
    this.hairStyle = Hair.short,
    this.beard = false,
    this.tusks = false,
    this.ears = false,
    this.gear = Gear.none,
    this.dress = Coat.cloth,
    this.shoulders = false,
    int? cloak,
    this.hold = Hold.sword,
    this.shield = false,
    this.book = false,
    this.twin = false,
    this.glow,
    this.eye = 0xFF1F1A24,
  })  : skin = Ramp(skin),
        hair = Ramp(hair, shine: 0.22),
        coat = Ramp(coat),
        trim = Ramp(trim, shine: 0.45),
        legs = Ramp(legs),
        boots = Ramp(boots),
        metal = Ramp(metal, shine: 0.6),
        blade = Ramp(blade, shine: 0.75),
        haft = Ramp(haft),
        cloak = cloak == null ? null : Ramp(cloak);

  /// The hero as they are: born one of nine ways, man or woman, wearing
  /// and holding what is equipped.
  factory Look.hero(CharacterState hero) {
    final tags = hero.originTags;
    final woman = hero.gender.toLowerCase().startsWith('f');
    final weapon = hero.equipped['weapon'];
    final armor = hero.equipped['armor'] ?? '';
    final off = hero.equipped['artifact'] ?? '';
    final origin = const [
      'civilian',
      'royal_heir',
      'elf',
      'dwarf',
      'vampire',
      'mercenary',
      'orc',
      'demon',
    ].firstWhere(tags.contains, orElse: () => 'wanderer');

    final dress = armor.contains('Mail')
        ? Coat.mail
        : armor.contains('Brigandine')
            ? Coat.plate
            : armor.contains('Leather') || armor.contains('Jack')
                ? Coat.leather
                : armor.contains('Pelt')
                    ? Coat.pelt
                    : Coat.cloth;
    final fine = Items.byName(armor).rarity.index >= Rarity.rare.index;
    final cloak = armor.contains('Cloak')
        ? 0xFF6B4A2E
        : armor.contains('Pelt')
            ? 0xFF77727C
            : armor.contains("Carriers' Coat")
                ? 0xFF8C2F39
                : null;
    final (blade, glow) = switch (weapon) {
      'Legion Black Blade' => (0xFF3B3148, 0xFF9A5BC8),
      'Scale-Edge of Skell Ridge' => (0xFFD98A4A, 0xFFFFB04A),
      "Reckoner's Ledger-Knife" => (0xFFDDE3EA, null),
      'Wooden Wand' || "Traveler's Staff" => (0xFFEAD27A, 0xFFFFE9A0),
      _ => (0xFFC9CDD6, null),
    };

    Look make({
      double height = 1,
      double bulk = 1,
      int skin = 0xFFD9A679,
      int hair = 0xFF5B3A22,
      int coat = 0xFF3F7D6E,
      int trim = 0xFFC9A227,
      int legs = 0xFF3A4266,
      Hair? style,
      Gear gear = Gear.none,
      bool beard = false,
      bool tusks = false,
      bool ears = false,
      int? mantle,
      int eye = 0xFF1F1A24,
    }) =>
        Look(
          height: height * (woman ? 0.965 : 1),
          bulk: bulk * (woman ? 0.86 : 1),
          woman: woman,
          skin: skin,
          hair: hair,
          coat: dress == Coat.leather ? mixColor(coat, 0xFF7A5230, 0.55) : coat,
          trim: trim,
          legs: legs,
          hairStyle: style ?? (woman ? Hair.long : Hair.short),
          gear: gear,
          beard: beard && !woman,
          tusks: tusks,
          ears: ears,
          dress: dress,
          shoulders: dress == Coat.plate || dress == Coat.mail || fine,
          cloak: cloak ?? mantle,
          hold: Hold.of(weapon),
          twin: weapon == 'Twin Daggers',
          shield: off == 'Wooden Shield',
          book: off.contains('Spellbook'),
          blade: blade,
          glow: glow,
          haft: weapon == 'Heirloom Longbow' ? 0xFFB08A50 : 0xFF7A5230,
          eye: eye,
        );

    return switch (origin) {
      'civilian' => make(
          coat: 0xFF9A6B3C,
          trim: 0xFFD3C59B,
          legs: 0xFF54452F,
          hair: 0xFF8A5A2B,
          style: woman ? Hair.braid : Hair.short),
      'royal_heir' => make(
          coat: 0xFF34437C,
          trim: 0xFFEAD27A,
          legs: 0xFF2E2733,
          hair: 0xFFB98A3E,
          gear: Gear.crown,
          mantle: 0xFF8C2F39),
      'elf' => make(
          height: 1.05,
          bulk: 0.88,
          skin: 0xFFE6C29C,
          coat: 0xFF3E6B45,
          trim: 0xFFC2D08A,
          legs: 0xFF5A4630,
          hair: 0xFFD9C48A,
          style: Hair.long,
          ears: true),
      'dwarf' => make(
          height: 0.8,
          bulk: 1.28,
          coat: 0xFF9A3B32,
          trim: 0xFFC9A227,
          legs: 0xFF4A3220,
          hair: 0xFFB5602A,
          style: woman ? Hair.braid : Hair.short,
          gear: Gear.helm,
          beard: true),
      'vampire' => make(
          height: 1.03,
          bulk: 0.92,
          skin: 0xFFCFC6CF,
          coat: 0xFF3B2E44,
          trim: 0xFFB03A44,
          legs: 0xFF2B2734,
          hair: 0xFF2A2230,
          style: woman ? Hair.long : Hair.tail,
          mantle: 0xFF6A1F2B,
          eye: 0xFFC4453A),
      'mercenary' => make(
          bulk: 1.1,
          coat: 0xFF6E7482,
          trim: 0xFF8C2F39,
          legs: 0xFF3B3642,
          hair: 0xFF3A2C24,
          style: woman ? Hair.tail : Hair.short,
          gear: woman ? Gear.none : Gear.bandana,
          beard: true),
      'orc' => make(
          height: 1.07,
          bulk: 1.3,
          skin: 0xFF6F9455,
          coat: 0xFF7A5230,
          trim: 0xFFD3C59B,
          legs: 0xFF4A3B2A,
          hair: 0xFF2A2230,
          style: Hair.tail,
          tusks: true,
          ears: true),
      'demon' => make(
          height: 1.03,
          skin: 0xFFB5493F,
          coat: 0xFF2E2733,
          trim: 0xFFE07B2E,
          legs: 0xFF4C3158,
          hair: 0xFF241C2A,
          gear: Gear.horns,
          eye: 0xFFFFD25A),
      _ => make(
          coat: 0xFF3F7D6E,
          hair: 0xFF6B4526,
          gear: woman ? Gear.none : Gear.hood,
          mantle: 0xFF5A4A33),
    };
  }

  /// The same person with the light gone out of them: what stands in the
  /// open door.
  Look shadow() {
    int dark(Ramp r) => mixColor(r[2], 0xFF1B1826, 0.74);
    return Look(
      height: height,
      bulk: bulk,
      woman: woman,
      skin: mixColor(skin[2], 0xFF8E90A8, 0.72),
      hair: dark(hair),
      coat: dark(coat),
      trim: mixColor(trim[2], 0xFFB8C4DC, 0.7),
      legs: dark(legs),
      boots: dark(boots),
      metal: dark(metal),
      blade: 0xFFB8C4DC,
      haft: dark(haft),
      hairStyle: hairStyle,
      beard: beard,
      tusks: tusks,
      ears: ears,
      gear: gear,
      dress: dress,
      shoulders: shoulders,
      cloak: cloak == null ? null : dark(cloak!),
      hold: hold,
      shield: shield,
      book: book,
      twin: twin,
      glow: 0xFFE4ECFF,
      eye: 0xFFFFFFFF,
    );
  }

  static final enemies = <String, Look>{
    'echo_fenn': Look(
        height: 1.06,
        bulk: 1.12,
        skin: 0xFF8A8C9C,
        coat: 0xFF4C5A74,
        trim: 0xFFB9C6D6,
        legs: 0xFF343A4C,
        metal: 0xFFA9B6C8,
        blade: 0xFFD6E6F4,
        gear: Gear.helm,
        dress: Coat.plate,
        shoulders: true,
        shield: true,
        cloak: 0xFF34437C,
        glow: 0xFFBFE4FF,
        eye: 0xFFCFF0FF,
        hold: Hold.sword),
    'cutpurse': Look(
        height: 0.95,
        bulk: 0.85,
        coat: 0xFF7D7157,
        trim: 0xFF54452F,
        legs: 0xFF54452F,
        gear: Gear.hood,
        hair: 0xFF4F4636,
        hold: Hold.dagger),
    'bandit': Look(
        bulk: 1.08,
        coat: 0xFF7A4A2A,
        trim: 0xFF8C2F39,
        legs: 0xFF4A3B2A,
        hair: 0xFF2E2320,
        beard: true,
        gear: Gear.bandana,
        dress: Coat.leather,
        hold: Hold.billhook),
    'toll_bruiser': Look(
        height: 1.08,
        bulk: 1.38,
        coat: 0xFF5A4030,
        trim: 0xFF2E2733,
        legs: 0xFF3B3642,
        hair: 0xFF3A2620,
        hairStyle: Hair.none,
        beard: true,
        dress: Coat.leather,
        hold: Hold.club),
    'hungry_levyman': Look(
        bulk: 0.9,
        coat: 0xFF8C8791,
        trim: 0xFF7A5230,
        legs: 0xFF6B5636,
        hair: 0xFF6B4526,
        gear: Gear.cap,
        hold: Hold.billhook),
    'gate_patrol': Look(
        bulk: 1.1,
        coat: 0xFF9A2F39,
        trim: 0xFFC9A227,
        legs: 0xFF3B3642,
        gear: Gear.kettle,
        dress: Coat.mail,
        shoulders: true,
        hold: Hold.spear),
    'palace_halberdiers': Look(
        height: 1.05,
        bulk: 1.15,
        coat: 0xFF34437C,
        trim: 0xFFEAD27A,
        legs: 0xFF2B3350,
        metal: 0xFFC2BEC6,
        gear: Gear.plume,
        dress: Coat.plate,
        shoulders: true,
        hold: Hold.halberd),
    'lamp_mob': Look(
        coat: 0xFF7A5230,
        trim: 0xFFC9A227,
        legs: 0xFF4A3B2A,
        hair: 0xFF4A3220,
        gear: Gear.cap,
        hold: Hold.chain),
    'caravan_guard': Look(
        bulk: 1.1,
        coat: 0xFF5B6C8C,
        trim: 0xFFC9A227,
        legs: 0xFF2B3350,
        gear: Gear.kettle,
        dress: Coat.mail,
        shoulders: true,
        shield: true,
        hold: Hold.spear),
    'deserter': Look(
        bulk: 1.08,
        coat: 0xFF6E7078,
        trim: 0xFF3B3642,
        legs: 0xFF3B3642,
        hair: 0xFF4A3220,
        beard: true,
        gear: Gear.helm,
        dress: Coat.plate,
        shoulders: true,
        cloak: 0xFF4C5648,
        hold: Hold.sword),
    'sea_raider': Look(
        height: 1.04,
        bulk: 1.2,
        coat: 0xFF2F4460,
        trim: 0xFFC4453A,
        legs: 0xFF5C3A4E,
        hair: 0xFFB5602A,
        hairStyle: Hair.braid,
        beard: true,
        dress: Coat.pelt,
        cloak: 0xFF5E5A55,
        hold: Hold.axe),
    'legion_soldier': Look(
        height: 1.1,
        bulk: 1.18,
        skin: 0xFF6B6474,
        coat: 0xFF332B40,
        trim: 0xFF7A4A9A,
        legs: 0xFF28222F,
        boots: 0xFF211B28,
        metal: 0xFF4A4256,
        blade: 0xFF3B3148,
        gear: Gear.legion,
        dress: Coat.plate,
        shoulders: true,
        cloak: 0xFF2A1F38,
        glow: 0xFF9A5BC8,
        eye: 0xFFD59BFF,
        hold: Hold.sword),
    'reckoner': Look(
        woman: true,
        bulk: 0.88,
        coat: 0xFF2F3A5C,
        trim: 0xFFC9A227,
        legs: 0xFF2E2733,
        hair: 0xFF8E8894,
        hairStyle: Hair.tail,
        gear: Gear.hood,
        dress: Coat.robe,
        cloak: 0xFF4C3158,
        blade: 0xFFDDE3EA,
        twin: true,
        hold: Hold.dagger),
  };
}
