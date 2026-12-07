import 'backgrounds.dart';
import 'equipment_kits.dart';
import 'traits.dart';

/// A hero's past in one choice: where they grew up, what that made them
/// good at, and what they carry because of it. Upbringing, gift and kit
/// used to be three separate lists, which allowed redundant mixes like
/// "Orphaned by War + Brawler + Warrior" that all said the same thing.
/// Each calling now bundles one of each. The background and trait ids
/// still go into the hero's origin tags, so scene conditions like
/// `origin.orphaned_by_war` keep working.
class Calling {
  final String id;
  final String displayName;
  final String description;
  final Background background;
  final Trait trait;
  final EquipmentKit kit;

  const Calling({
    required this.id,
    required this.displayName,
    required this.description,
    required this.background,
    required this.trait,
    required this.kit,
  });

  /// Stat bonuses from the upbringing and the gift together.
  Map<String, int> get bonuses {
    final out = Map<String, int>.from(trait.attributeBonuses);
    out[background.attributeKey] =
        (out[background.attributeKey] ?? 0) + background.attributeBonus;
    return out;
  }

  int get silver => background.goldBonus + kit.goldBonus;

  String get perkSummary {
    const short = {
      'strength': 'STR',
      'dexterity': 'DEX',
      'constitution': 'CON',
      'intelligence': 'INT',
      'wisdom': 'WIS',
      'charisma': 'CHA',
    };
    return [
      for (final e in bonuses.entries) '+${e.value} ${short[e.key]}',
      if (silver > 0) '+$silver silver',
    ].join(', ');
  }
}

class Callings {
  static const soldiersOrphan = Calling(
    id: 'soldiers_orphan',
    displayName: "Soldier's Orphan",
    description: 'War took your family. You grew up following the army '
        'from camp to camp, and learned to fight before you learned to '
        'read.',
    background: Backgrounds.orphanedByWar,
    trait: Traits.brawler,
    kit: EquipmentKits.warrior,
  );

  static const runawayWard = Calling(
    id: 'runaway_ward',
    displayName: 'Runaway Ward',
    description: 'You were raised in a manor library, where a trace of '
        'the old power woke in you. You slipped out the servants\' gate '
        'the night before your betrothal, with a spellbook under your arm.',
    background: Backgrounds.runawayNoblesWard,
    trait: Traits.magical,
    kit: EquipmentKits.wizard,
  );

  static const merchantsApprentice = Calling(
    id: 'merchants_apprentice',
    displayName: "Merchant's Apprentice",
    description: 'You can read a room, a ledger and a lie, and people '
        'believe you before they mean to. You outgrew the stall, but you '
        'kept the knife.',
    background: Backgrounds.merchantsApprentice,
    trait: Traits.silverTongue,
    kit: EquipmentKits.trader,
  );

  static const templeAcolyte = Calling(
    id: 'temple_acolyte',
    displayName: 'Temple Acolyte',
    description: 'Years of dawn prayers left you patient, and fear finds '
        'nowhere to land in you. You travel light, and trust to something '
        'larger.',
    background: Backgrounds.templeAcolyte,
    trait: Traits.ironWill,
    kit: EquipmentKits.pilgrim,
  );

  static const outlawsKin = Calling(
    id: 'outlaws_kin',
    displayName: "Outlaw's Kin",
    description: 'Your family\'s name still turns heads in the wrong '
        'taverns. You learned to be the first one moving, and to explain '
        'nothing.',
    background: Backgrounds.outlawsKin,
    trait: Traits.swift,
    kit: EquipmentKits.rogue,
  );

  static const wouldBeHero = Calling(
    id: 'would_be_hero',
    displayName: 'Would-be Hero',
    description: 'You grew up on stories of heroes and swore to become '
        'one. Years of sleeping under open sky made you hard to kill.',
    background: Backgrounds.aspiringAdventurer,
    trait: Traits.hardy,
    kit: EquipmentKits.ranger,
  );

  static const List<Calling> all = [
    soldiersOrphan,
    runawayWard,
    merchantsApprentice,
    templeAcolyte,
    outlawsKin,
    wouldBeHero,
  ];

  static Calling byId(String id) =>
      all.firstWhere((c) => c.id == id, orElse: () => all.first);
}
