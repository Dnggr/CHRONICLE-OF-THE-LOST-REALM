import '../data/archetypes.dart';
import '../data/backgrounds.dart';
import '../data/equipment_kits.dart';
import '../data/items.dart';
import '../data/lessons.dart';
import '../data/traits.dart';

/// The active playthrough's character. This is wiped/reset on death -
/// permanent legacy data lives in WorldHistory instead.
///
/// CHANGE LOG (see /DEVLOG.md for the full story):
/// - Added [originTags] so the story can react to which Archetype the
///   player picked at creation (royal, elf, vampire, etc), not just to
///   raw attribute numbers.
/// - Added [gender], [portraitId] and the layered creation system
///   (Background/Trait/EquipmentKit/Stat Distribution - see
///   fromCreationData below).
/// - Added [reputation] and [npcTrust]/[npcStatus] this session, per the
///   Story & Systems Bible's Honor/Reputation System (bible section 4).
///   PROBLEM the bible identified: a single global "honor" number can't
///   represent a player who is simultaneously trusted by common folk,
///   distrusted by the crown, notorious, AND personally forgiven by one
///   specific NPC they wronged. SOLUTION: four separate tracked values
///   (honor/infamy/crown/commonfolk) plus a PER-NPC trust/status map,
///   read via ConditionEvaluator's new "reputation.<track>" and
///   "npc.<id>.trust" / "npc.<id>.status" patterns - same family as the
///   existing flags.<key>/origin.<tag> syntax, not a new subsystem.
class CharacterState {
  String name;
  String gender;
  String portraitId;
  int age;
  int maxAge;

  /// strength, dexterity, intelligence, wisdom, charisma, constitution
  Map<String, int> attributes;

  int healthCurrent;
  int healthMax;
  int gold;
  List<String> inventory;

  /// Slot name (weapon, armor, artifact) to the item worn there.
  Map<String, String> equipped;

  /// Picks an item up, and wears it if that slot is empty or it is
  /// plainly better than what is worn there. Returns what it replaced
  /// ('' for an empty slot), or null when it went into the pack.
  String? take(String name) {
    inventory.add(name);
    final item = Items.byName(name);
    if (!item.isGear) return null;
    final worn = equipped[item.slot.name];
    if (worn != null && item.worth <= owned(worn).worth) return null;
    equipped[item.slot.name] = name;
    return worn ?? '';
  }

  int get salves => inventory.where((i) => i == Items.salve).length;

  int carries(String item) => inventory.where((i) => i == item).length;

  /// How much a pot of salve is worth to this hero.
  int get salveHeals =>
      Items.salveHeals +
      (has(Power.hands) ? 10 : 0) +
      (has(Power.medic) ? 10 : 0);

  /// Gives back up to [points] of health, and says how many it was.
  int mend(int points) {
    final before = healthCurrent;
    healthCurrent = (healthCurrent + points).clamp(0, healthMax);
    return healthCurrent - before;
  }

  /// Uses up a pot. Returns the health it gave back. [part] is how much of
  /// its strength is left to it.
  int useSalve({double part = 1}) =>
      inventory.remove(Items.salve) ? mend((salveHeals * part).round()) : 0;

  /// Rounds of a smith's work in each piece of gear, by name.
  Map<String, int> worked;

  /// The thing as this hero owns it, a smith's work included.
  Item owned(String name) => Items.byName(name).worked(worked[name] ?? 0);

  /// Sum of one bonus across everything worn.
  int gear(int Function(Item) stat) =>
      equipped.values.fold(0, (sum, name) => sum + stat(owned(name)));

  /// Whether something worn, or carried for luck, does [power].
  bool has(Power power) =>
      equipped.values.any((i) => Items.byName(i).power == power) ||
      inventory.any((i) {
        final item = Items.byName(i);
        return item.power == power && !item.isGear;
      });
  List<String> statusEffects;

  /// Set once at character creation from Archetype + Background + Trait
  /// (each contributes its own id, plus any extraOriginTags). Never
  /// mutated during play - this is "what you were born as / became
  /// before the story started," not a flag you earn.
  List<String> originTags;

  /// The four public reputation tracks from the Story & Systems Bible:
  /// 'honor', 'infamy', 'crown', 'commonfolk'. All start at 0 and can go
  /// negative (a "cruel but keeps promises" character is possible:
  /// negative honor delta events avoided, but infamy still high from
  /// being feared). Read via "reputation.<track> >= N" in scene JSON.
  Map<String, int> reputation;

  /// Per-NPC private trust value, keyed by npc_id (see
  /// lib/data/npcs.dart for the Signature NPC registry this keys into).
  /// Distinct from the four public reputation tracks - this is
  /// "how does THIS specific person feel about you," not public opinion.
  /// Read via "npc.<npc_id>.trust >= N".
  Map<String, int> npcTrust;

  /// Per-NPC status string, e.g. 'alive' (default/absent), 'dead',
  /// 'estranged', 'turned_enemy'. Read via "npc.<npc_id>.status == 'x'".
  /// Only NPCs whose status has actually changed need an entry here -
  /// absence means 'alive' (the implicit default, see
  /// ConditionEvaluator's npc.<id>.status handling).
  Map<String, String> npcStatus;

  /// Log of major choices taken this run, used both for the Journal
  /// screen and to decide what gets written into WorldHistory on death.
  List<String> runHistory;

  /// Echoes this hero's choices will bring back and have not yet
  /// (lib/data/echoes.dart), oldest first.
  List<String> owed;

  /// Ids of what this life has taught them, in order (Lessons.all).
  List<String> lessons;

  /// Chapter titles for the Journal, as (first [runHistory] index, title)
  /// in the order the arcs began. Entries before the first belong to
  /// the road's beginning.
  List<(int, String)> chapters;

  String currentSceneId;

  /// What each speaker last saw of the hero and has already remarked
  /// on, keyed by speaker name. Written by NpcMind.
  Map<String, Map<String, dynamic>> npcMemory;

  /// Scenes entered this run, and the scene of the last passing remark.
  int steps;
  int lastRemarkStep;

  /// One person per run may see a dead hero in this one.
  bool saidLegacy;

  CharacterState({
    required this.name,
    this.gender = 'Unspecified',
    this.portraitId = 'p_wanderer',
    this.age = 18,
    this.maxAge = 65,
    Map<String, int>? attributes,
    this.healthCurrent = 100,
    this.healthMax = 100,
    this.gold = 10,
    List<String>? inventory,
    Map<String, String>? equipped,
    Map<String, int>? worked,
    List<String>? statusEffects,
    List<String>? originTags,
    Map<String, int>? reputation,
    Map<String, int>? npcTrust,
    Map<String, String>? npcStatus,
    List<String>? runHistory,
    List<String>? owed,
    List<String>? lessons,
    List<(int, String)>? chapters,
    this.currentSceneId = 'prologue_start',
    Map<String, Map<String, dynamic>>? npcMemory,
    this.steps = 0,
    this.lastRemarkStep = -99,
    this.saidLegacy = false,
  })  : npcMemory = npcMemory ?? {},
        attributes = attributes ??
            {
              'strength': 10,
              'dexterity': 10,
              'intelligence': 10,
              'wisdom': 10,
              'charisma': 10,
              'constitution': 10,
            },
        inventory = inventory ?? [],
        equipped = equipped ?? {},
        worked = worked ?? {},
        statusEffects = statusEffects ?? [],
        originTags = originTags ?? [],
        reputation = reputation ??
            {'honor': 0, 'infamy': 0, 'crown': 0, 'commonfolk': 0},
        npcTrust = npcTrust ?? {},
        npcStatus = npcStatus ?? {},
        runHistory = runHistory ?? [],
        owed = owed ?? [],
        lessons = lessons ?? [],
        chapters = chapters ?? [];

  /// Builds a brand-new character from every layer of the creation
  /// screen: name/gender/portrait, Archetype (race/origin), Background
  /// (life story), Trait (special talent), a player-allocated base stat
  /// spread (from Stat Distribution), and an EquipmentKit (class-style
  /// starting gear). This is the ONLY place any of those perks get
  /// applied - one source of truth instead of scattering "+gold if
  /// royal" logic across the UI and the engine.
  ///
  /// [baseAttributes] should already reflect the player's point-buy
  /// allocation (see CharacterCreationScreen's stat distribution step) -
  /// archetype/background/trait bonuses are added ON TOP of it here,
  /// not used to replace it.
  factory CharacterState.fromCreationData({
    required String name,
    required String gender,
    required String portraitId,
    required Archetype archetype,
    required Background background,
    required Trait trait,
    required EquipmentKit equipmentKit,
    required Map<String, int> baseAttributes,
  }) {
    final finalAttributes = Map<String, int>.from(baseAttributes);

    void applyBonus(String key, int bonus) {
      finalAttributes[key] = (finalAttributes[key] ?? 10) + bonus;
    }

    archetype.attributeBonuses.forEach(applyBonus);
    applyBonus(background.attributeKey, background.attributeBonus);
    trait.attributeBonuses.forEach(applyBonus);

    final gold = 10 +
        archetype.startingGoldBonus +
        background.goldBonus +
        equipmentKit.goldBonus;

    final inventory = <String>[
      ...archetype.startingInventory,
      ...equipmentKit.items,
      Items.salve,
    ];

    final originTags = <String>[
      archetype.id,
      ...archetype.extraOriginTags,
      background.id,
      trait.id,
    ];

    final hero = CharacterState(
      name: name,
      gender: gender,
      portraitId: portraitId,
      attributes: finalAttributes,
      gold: gold,
      originTags: originTags,
      maxAge: archetype.maxAgeOverride ?? 65,
    );
    inventory.forEach(hero.take);
    return hero;
  }

  /// Learns [id] once: true the first time. A lesson raises one
  /// attribute by one, so what a life teaches is of use in it.
  bool learn(String id) {
    final lesson = Lessons.byId(id);
    if (lesson == null || lessons.contains(id)) return false;
    lessons.add(id);
    attributes[lesson.attribute] = (attributes[lesson.attribute] ?? 10) + 1;
    return true;
  }

  bool get isDead => healthCurrent <= 0 || age >= maxAge;

  Map<String, dynamic> toJson() => {
        'name': name,
        'gender': gender,
        'portraitId': portraitId,
        'age': age,
        'maxAge': maxAge,
        'attributes': attributes,
        'healthCurrent': healthCurrent,
        'healthMax': healthMax,
        'gold': gold,
        'inventory': inventory,
        'equipped': equipped,
        'worked': worked,
        'statusEffects': statusEffects,
        'originTags': originTags,
        'reputation': reputation,
        'npcTrust': npcTrust,
        'npcStatus': npcStatus,
        'runHistory': runHistory,
        'owed': owed,
        'lessons': lessons,
        'chapters': [
          for (final (at, title) in chapters) {'at': at, 'title': title},
        ],
        'currentSceneId': currentSceneId,
        'npcMemory': npcMemory,
        'steps': steps,
        'lastRemarkStep': lastRemarkStep,
        'saidLegacy': saidLegacy,
      };

  factory CharacterState.fromJson(Map<String, dynamic> json) {
    return CharacterState(
      name: json['name'] as String,
      // COMPATIBILITY NOTE: gender/portraitId/reputation/npcTrust/
      // npcStatus were all added after the first save format shipped -
      // default rather than throw on an older save, same pattern as
      // originTags before them.
      gender: json['gender'] as String? ?? 'Unspecified',
      portraitId: json['portraitId'] as String? ?? 'p_wanderer',
      age: json['age'] as int,
      maxAge: json['maxAge'] as int,
      attributes: (json['attributes'] as Map).cast<String, int>(),
      healthCurrent: json['healthCurrent'] as int,
      healthMax: json['healthMax'] as int,
      gold: json['gold'] as int,
      inventory: (json['inventory'] as List).cast<String>(),
      equipped: (json['equipped'] as Map?)?.cast<String, String>() ?? {},
      worked: (json['worked'] as Map?)?.cast<String, int>() ?? {},
      statusEffects: (json['statusEffects'] as List).cast<String>(),
      originTags: (json['originTags'] as List?)?.cast<String>() ?? [],
      reputation: (json['reputation'] as Map?)?.cast<String, int>() ??
          {'honor': 0, 'infamy': 0, 'crown': 0, 'commonfolk': 0},
      npcTrust: (json['npcTrust'] as Map?)?.cast<String, int>() ?? {},
      npcStatus: (json['npcStatus'] as Map?)?.cast<String, String>() ?? {},
      runHistory: (json['runHistory'] as List).cast<String>(),
      owed: [...?(json['owed'] as List?)?.cast<String>()],
      lessons: (json['lessons'] as List?)?.cast<String>() ?? [],
      chapters: [
        for (final c in (json['chapters'] as List?) ?? const [])
          ((c as Map)['at'] as int, c['title'] as String),
      ],
      currentSceneId: json['currentSceneId'] as String,
      npcMemory: (json['npcMemory'] as Map?)?.map((k, v) =>
              MapEntry(k as String, Map<String, dynamic>.from(v as Map))) ??
          {},
      steps: json['steps'] as int? ?? 0,
      lastRemarkStep: json['lastRemarkStep'] as int? ?? -99,
      saidLegacy: json['saidLegacy'] as bool? ?? false,
    );
  }
}
