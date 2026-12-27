import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../models/scene_node.dart';
import 'pixel.dart';

/// Whether the pictures and faces below it move. The page keeps every
/// scene of a sitting; only the newest few are awake, or a long read
/// would cost more to draw with every scene.
class Awake extends InheritedWidget {
  final bool on;
  const Awake({super.key, required this.on, required super.child});

  static bool of(BuildContext context) =>
      !MediaQuery.disableAnimationsOf(context) &&
      (context.dependOnInheritedWidgetOfExactType<Awake>()?.on ?? true);

  @override
  bool updateShouldNotify(Awake old) => old.on != on;
}

/// One frame of a sprite sheet whose frames sit side by side. The art
/// is rendered by tool/blender_art.py (pictures) and
/// tool/pixel_portraits.py (portraits); nearest-neighbour scaling keeps
/// the pixels square.
class SheetFrame extends StatelessWidget {
  final String asset;
  final int frame;
  final int frames;
  final BoxFit fit;
  final Alignment alignment;

  const SheetFrame(
    this.asset, {
    super.key,
    required this.frame,
    this.frames = 2,
    this.fit = BoxFit.fill,
    this.alignment = Alignment.center,
  });

  @override
  Widget build(BuildContext context) {
    return ClipRect(
      child: FittedBox(
        fit: fit,
        alignment: alignment,
        clipBehavior: Clip.hardEdge,
        child: ClipRect(
          child: Align(
            alignment:
                Alignment(frames == 1 ? 0 : -1 + 2 * frame / (frames - 1), 0),
            widthFactor: 1 / frames,
            child: Image.asset(
              asset,
              filterQuality: FilterQuality.none,
              errorBuilder: (_, __, ___) => const SizedBox(width: 2, height: 1),
            ),
          ),
        ),
      ),
    );
  }
}

/// What a face shows. The order is that of the sheets, which
/// tool/pixel_portraits.py draws.
enum Mood { own, warm, sad, stern, shock }

/// What moves in the pictures and how the faces take their lines. Read
/// once when the app starts; without it everything still shows, stiller.
class LiveArt {
  static Map<String, dynamic> _life = const {}, _moods = const {};

  static Future<void> load() async {
    try {
      _life = jsonDecode(await rootBundle.loadString(
          'assets/images/illustrations/life.json')) as Map<String, dynamic>;
      _moods = jsonDecode(
              await rootBundle.loadString('assets/images/portraits/moods.json'))
          as Map<String, dynamic>;
    } catch (_) {}
  }

  /// The key a line has in moods.json. Each was chosen by reading it:
  /// guessing from words put smiles on people at a grave.
  static String keyOf(String speaker, String line) =>
      '$speaker|${line.length > 36 ? line.substring(0, 36) : line}';

  static Mood moodOf(String speaker, String line) =>
      Mood.values.asNameMap()[_moods[keyOf(speaker, line)]] ?? Mood.own;
}

/// A face that breathes, blinks and, while [speaking], talks. [id] is a
/// portrait file name without extension. The sheet has six frames:
/// rest, blink, talk, then the same three breathing in.
///
/// The sheet holds those six once for each [Mood].
class Portrait extends StatefulWidget {
  final String id;
  final Mood mood;
  final double size;
  final bool speaking;

  /// How long the mouth moves once [speaking] starts: as long as the
  /// words of the line take to arrive.
  final Duration talkFor;
  const Portrait(this.id,
      {super.key,
      this.mood = Mood.own,
      this.size = 48,
      this.speaking = false,
      this.talkFor = const Duration(milliseconds: 1650)});

  /// Dialogue speakers who have a face, by the name on their lines.
  static const _speakers = {
    'Hendrik',
    'Mira',
    'Tovin',
    'Aldous',
    'Once-Ser Aldous',
    'Iska',
    'Wren',
    'Pip',
    'Ilse',
    'Dagna',
    'Joss',
    'Karr',
    'Ruddock',
    'Quill',
    'Halvern',
    'Ysolde',
    'Corenna',
    'Vesper',
    'Rhosyn',
    'King Aldric',
    'Elowen',
    'Tobias',
    'Wexler',
    'Maren',
    'Torvald',
    'Reyva',
    'Yssa',
    'Nella',
    'Fen',
    'Orin',
    'Threska',
    'Wenna',
    'Yeva',
    'Petra',
    'Tamsin',
    'Sorne',
    'Tilde',
    'Saoirse',
    'Corwin',
    'Tollkeeper',
    'Ferrick',
    'Bram',
    'Nan',
    'Bettina',
    'Herald Unbound',
    'Standard-Bearer',
    'Halla',
    'Bellik',
    'Ash-Speaker',
    'Marit',
    'Ansa',
    'Jessa',
    'Rane',
    'Rafe',
    'Farrant',
    'Dessa',
    'Reyes',
    'Hobb',
    'Vell',
    'Nessa',
    'Corvin',
    'Tull',
    'Pedlar',
    'Sera Vaun',
    'Ineke',
    'Sten',
    'Tansy',
    'Jessamy',
    'Casswell',
    'Pask',
    'Aveline',
    'Wick',
    'Hesper',
    'Tibb',
    'Ioan',
    'Brakka',
    'Kesh',
    'Osric',
    'Gerta',
    'Lise',
    'Old Captain',
    'Summoner',
    'Father',
    'Stoat',
    'Warden',
    'Hanne',
    'Joren',
    'Ithar',
    'Nera',
    'Pim',
    'Odrin',
    'Cassin',
    'Abel',
    'Dorrie',
    'Elsa',
    'Coyle',
    'Pella',
    'Ithrenel',
    'Yannic',
    'Tob',
    'Harl',
    'Edric',
    'Mop',
    'Annet',
    'Jory',
    'Hazel',
    'Sella',
    'Tomas',
    'Bess',
    'Hob',
    'Denn',
    'Sael',
    'Piebald Fool',
    'Sweeper',
    'Drover',
    'Traveler',
    'Dunmow',
    'Garrow',
    'Net-mender',
    'Marn',
    'Carrier',
    'Baker',
    'Captain',
    'Ropewalker',
    'Provost-Serjeant',
    'Herald',
    'Innkeeper',
    'Landlord',
    'Girl',
    'Boy',
    'Child',
    'Lad',
    'Old Woman',
    'Old Shearer',
    'Guard',
    'Clerk',
    'Sergeant',
    'Tally-clerk',
    'Carter',
    'Dockworker',
    'Farmer',
    'Potboy',
    'Widow',
    'Miller',
    'Apprentice',
    'Mother Hask',
    'Pryce',
  };

  /// The same people under the other names the story calls them by.
  static const _aliases = {
    'Elder Maren': 'Maren',
    'Elder Pella': 'Pella',
    'Bailiff Reyes': 'Reyes',
    "Rafe's Letter": 'Rafe',
    'Bailiff': 'Reyes',
    'The woman on the roof': 'Rhosyn',
    'The fire-witch': 'Rhosyn',
    'Hob Dunning': 'Hob',
    'A Carter': 'Carter',
    'Scullery girl': 'Hanne',
    "A Man's Voice": 'Osric',
  };

  static String? forSpeaker(String name) {
    final speaker = _aliases[name] ?? name;
    return _speakers.contains(speaker)
        ? speaker.toLowerCase().replaceAll(RegExp('[ -]'), '_')
        : null;
  }

  /// The face of somebody known by their whole name: "Mira Talbot".
  static String? forPerson(String name) =>
      forSpeaker(name.replaceFirst('The ', '')) ??
      name.split(' ').map(forSpeaker).whereType<String>().firstOrNull;

  @visibleForTesting
  static Iterable<String> get speakers => _speakers;

  @override
  State<Portrait> createState() => _PortraitState();
}

class _PortraitState extends State<Portrait> {
  static final _random = Random();
  Timer? _blinkTimer;
  Timer? _breathTimer;
  Timer? _talkTimer;
  bool _blink = false;
  bool _in = false;
  bool _mouth = false;

  bool _still = false;

  void _scheduleBlink() {
    _blinkTimer = Timer(
      Duration(milliseconds: _blink ? 130 : 2200 + _random.nextInt(3200)),
      () {
        if (!mounted) return;
        setState(() => _blink = !_blink);
        _scheduleBlink();
      },
    );
  }

  void _startBreath() {
    // Everyone breathes at their own pace, so a row of faces never bobs
    // in step.
    final pace = 1300 + widget.id.codeUnits.fold<int>(0, (a, b) => a + b) % 500;
    _breathTimer = Timer.periodic(Duration(milliseconds: pace), (_) {
      if (mounted) setState(() => _in = !_in);
    });
  }

  /// The mouth opens and closes while the line comes in, then rests.
  void _talk() {
    _talkTimer?.cancel();
    var beats = 0;
    _talkTimer = Timer.periodic(const Duration(milliseconds: 150), (t) {
      if (!mounted) return t.cancel();
      beats++;
      final done = beats * 150 > widget.talkFor.inMilliseconds;
      setState(
          () => _mouth = !done && (beats.isOdd || _random.nextInt(4) == 0));
      if (done) t.cancel();
    });
  }

  void _stopAll() {
    _blinkTimer?.cancel();
    _breathTimer?.cancel();
    _talkTimer?.cancel();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _stopAll();
    _still = !Awake.of(context);
    if (_still) {
      _blink = _in = _mouth = false;
      return;
    }
    _scheduleBlink();
    _startBreath();
    if (widget.speaking) _talk();
  }

  @override
  void didUpdateWidget(Portrait old) {
    super.didUpdateWidget(old);
    if (widget.speaking && !old.speaking && !_still) _talk();
    if (!widget.speaking && old.speaking) {
      _talkTimer?.cancel();
      _mouth = false;
    }
  }

  @override
  void dispose() {
    _stopAll();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final face = _mouth
        ? 2
        : _blink
            ? 1
            : 0;
    return Container(
      width: widget.size,
      height: widget.size,
      decoration: BoxDecoration(
        border: Border.all(color: Px.of(context).text, width: 2),
      ),
      child: SheetFrame(
        'assets/images/portraits/${widget.id}.png',
        frame: widget.mood.index * 6 + face + (_in ? 3 : 0),
        frames: 30,
      ),
    );
  }
}

enum Weather { none, rain, snow, embers, ash }

/// Pictures by the scene they open, with the weather that falls across
/// them. The image is assets/images/illustrations/<scene id>.png.
class Pictures {
  static final _speaker = RegExp(r'^@([^:\n]+):', multiLine: true);

  /// The pictures and faces of the pages a choice away, so they are there
  /// when the page is instead of filling in late.
  ///
  /// It used to be every one in the game, unpacked, for as long as it ran:
  /// more than a small phone can hold. One at a time, once the page has
  /// settled, so that nothing stutters.
  static Future<void> warmUp(
      BuildContext context, Iterable<SceneNode> next) async {
    final files = <String>{
      for (final s in next) ...[
        if (all.containsKey(s.picture)) 'illustrations/${s.picture}',
        for (final m in _speaker.allMatches(s.narrative))
          if (Portrait.forSpeaker(m[1]!.trim()) case final face?)
            'portraits/$face',
      ],
    };
    await Future<void>.delayed(const Duration(milliseconds: 900));
    for (final file in files) {
      if (!context.mounted) return;
      await precacheImage(AssetImage('assets/images/$file.png'), context,
          onError: (_, __) {});
    }
  }

  static const all = <String, Weather>{
    'prologue_demon_intro': Weather.none,
    'prologue_orc_intro': Weather.none,
    'prologue_royal_intro': Weather.none,
    'prologue_ruin_encounter': Weather.none,
    'prologue_hendrik_story': Weather.none,
    'wanderer_intro_01': Weather.none,
    'event1_organized': Weather.none,
    'event2_treaty_ground': Weather.none,
    'event3_kitchen': Weather.none,
    'event4_ward': Weather.none,
    'event4_line': Weather.rain,
    'event5_elowen': Weather.none,
    'event5_council': Weather.none,
    'event6_parley': Weather.none,
    'event6_raids': Weather.embers,
    'event7_knock_opened': Weather.none,
    'event7_door_held': Weather.none,
    'event8_chorus': Weather.none,
    'dragon_morning': Weather.ash,
    'dragon_end_bound': Weather.none,
    'harem_end_home': Weather.none,
    'love_rhosyn_3': Weather.none,
    'love_mira_3': Weather.none,
    'salt_road_bell_custom': Weather.none,
    'ending_reunion_earned': Weather.none,
    'eyes_ships': Weather.none,
    'home_civilian': Weather.none,
    'home_elf': Weather.none,
    'home_dwarf': Weather.none,
    'home_vampire': Weather.none,
    'home_mercenary': Weather.none,
    'home_orc': Weather.none,
    'home_demon': Weather.none,
    'home_royal': Weather.none,
    'home_wanderer': Weather.none,
    'event2_skirmish': Weather.rain,
    'event4_market': Weather.none,
    'event6_evacuation': Weather.none,
    'event7_farms': Weather.none,
    'event8_dragon_door': Weather.none,
    'love_mira_1': Weather.none,
    'love_karr_2': Weather.none,
    'love_corenna_2': Weather.none,
    'harem_vesper_meet': Weather.none,
    'dragon_burial': Weather.none,
    'event3_coffin': Weather.none,
    'event1_courier': Weather.none,
    'event6_northwatch': Weather.none,
    'dragon_old_forge': Weather.none,
    'dragon_ilse_ask': Weather.none,
    'corwin_fishing_village': Weather.none,
    'prologue_start': Weather.none,
    'prologue_ruin_visit': Weather.none,
    'chapter1_harvest_intro': Weather.none,
    'event1_toll_trouble': Weather.rain,
    'event2_envoy': Weather.embers,
    'event3_empty_ground': Weather.ash,
    'dragon_smoke': Weather.embers,
    'event4_cough': Weather.rain,
    'event5_kings_health': Weather.none,
    'event6_strange_sails': Weather.none,
    'event7_omens': Weather.ash,
    'event8_revealed': Weather.embers,
    'event8_survived': Weather.none,
    'event7_survival_coda': Weather.none,
    'road_crossroads': Weather.none,
    // Moments inside the events.
    'prologue_village': Weather.none,
    'prologue_roadside_camp': Weather.rain,
    'chapter1_harvest_event': Weather.none,
    'event1_barricade': Weather.none,
    'event2_march': Weather.rain,
    'event2_burning': Weather.embers,
    'event2_mara_grave': Weather.none,
    'event3_vault': Weather.none,
    'dragon_lowfold': Weather.none,
    'dragon_night_raid': Weather.embers,
    'dragon_climb': Weather.snow,
    'dragon_truth': Weather.embers,
    'dragon_reckoning': Weather.none,
    'event4_pit': Weather.rain,
    'event4_hendrik_passing': Weather.none,
    'event5_mourning': Weather.none,
    'event6_beachhead': Weather.none,
    'event6_tide_turns': Weather.ash,
    'event7_first_knock': Weather.none,
    'event7_bridge': Weather.ash,
    'event8_barn': Weather.none,
    'event8_walk': Weather.ash,
    'event8_shadow': Weather.ash,
    'event1_carrier_table': Weather.none,
    'event1_uprising': Weather.none,
    'event3_preacher': Weather.ash,
    'event3_lodge': Weather.ash,
    'event5_winter_garden': Weather.none,
    'event5_claims': Weather.none,
    // The other routes.
    'wanderer_intro_03': Weather.none,
    'wanderer_intro_06': Weather.none,
    'wanderer_intro_07': Weather.none,
    'wanderer_intro_09': Weather.none,
    'civilian_intro_01': Weather.none,
    'harem_rhosyn_meet': Weather.none,
    'love_orin_1': Weather.none,
    'salt_road_yeva_market': Weather.none,
    'rep_notice': Weather.none,
    'corwin_river_crossing': Weather.none,
    'corwin_bakery_found': Weather.none,
    'wanderer_tollkeeper_approach': Weather.none,
    'civilian_intro_07': Weather.none,
    'civilian_return_home_01': Weather.none,
    'royal_birthright': Weather.rain,
    'royal_salt_road_tavern': Weather.none,
    'royal_last_vigil': Weather.none,
    'origin_elf_boundary': Weather.none,
    'origin_dwarf_forge': Weather.embers,
    'origin_orc_border': Weather.none,
    'origin_demon_name': Weather.none,
    'origin_civilian_table': Weather.none,
    'mira_return_home': Weather.none,
    'salt_road_petra_roof': Weather.none,
    'civilian_aldenmoor_organize': Weather.none,
    'halla_first': Weather.none,
    // Pages that share a picture, or got one late (illustrationId).
    'chapter1_harvest_end': Weather.none,
    'chapter1_harvest_meet_mira': Weather.none,
    'chapter1_harvest_time_passes': Weather.none,
    'chronicle_settled_end': Weather.none,
    'civilian_aldenmoor_dilemma': Weather.none,
    'civilian_intro_03': Weather.none,
    'civilian_intro_05': Weather.none,
    'civilian_intro_06': Weather.none,
    'civilian_intro_10': Weather.none,
    'civilian_intro_12': Weather.none,
    'civilian_intro_13': Weather.none,
    'civilian_intro_14': Weather.none,
    'civilian_intro_15': Weather.none,
    'civilian_return_fields': Weather.none,
    'dragon_court_glasshouse': Weather.none,
    'dragon_tally_house': Weather.none,
    'dragon_tally_ridge': Weather.none,
    'dragon_tally_road': Weather.none,
    'event1_settled': Weather.none,
    'event3_settled': Weather.none,
    'event4_settled': Weather.none,
    'event6_settled': Weather.none,
    'event8_settled': Weather.none,
    'halla_last': Weather.none,
    'halla_second': Weather.none,
    'interlude_salt_road_letters': Weather.none,
    'love_orin_2_clerk': Weather.none,
    'love_orin_4': Weather.none,
    'rep_dispute': Weather.none,
    'rumour_salt_road': Weather.none,
    'wanderer_intro_02': Weather.none,
    'wanderer_intro_04': Weather.none,
    'wanderer_intro_05': Weather.none,
    'wanderer_intro_10': Weather.none,
    'wanderer_intro_11': Weather.none,
    'wanderer_intro_14': Weather.none,
    'wanderer_intro_16': Weather.none,
    'wanderer_saoirse_flee': Weather.none,
    'wanderer_saoirse_watcher': Weather.none,
    'wanderer_toll_detour': Weather.none,
    'wanderer_tollkeeper_contact': Weather.none,
    'wanderer_tollkeeper_hostages_freed': Weather.none,
    'road_pedlar': Weather.none,
    'harem_watch': Weather.embers,
    'harem_lanterns': Weather.embers,
    'love_vesper_3': Weather.none,
    // Through other people's eyes, and the last pages.
    'eyes_harvest_feast': Weather.none,
    'eyes_harvest_morning': Weather.none,
    'eyes_road_after': Weather.none,
    'eyes_war_letter': Weather.none,
    'eyes_temple_after': Weather.ash,
    'eyes_dragon_after': Weather.embers,
    'eyes_plague': Weather.rain,
    'eyes_crown_night': Weather.none,
    'eyes_ships_after': Weather.none,
    'eyes_legion_after': Weather.none,
    'fire_rafe': Weather.embers,
    'epilogue_names': Weather.none,
    'epilogue_last_leaf': Weather.none,
    'dragon_tally_count': Weather.none,
    'wanderer_saoirse_return': Weather.none,
    'wanderer_saoirse_camp_night': Weather.embers,
    // The pages every road passes through.
    'event6_coda': Weather.none,
    'event8_gathering': Weather.embers,
    'epilogue_tidings': Weather.embers,
    'chapter1_harvest_mira_check': Weather.none,
    'event4_eve': Weather.none,
    'event5_unfelting': Weather.none,
    'event1_last_bell': Weather.none,
    'dragon_eve': Weather.none,
    'event1_closed_doors': Weather.embers,
    'event2_fenn_falls': Weather.embers,
    'event5_king': Weather.embers,
    'event6_net_loft': Weather.none,
    'event6_long_net': Weather.none,
    'dragon_wren_farewell': Weather.snow,
    'event4_coda': Weather.none,
    'event7_occupation': Weather.none,
    'event2_coda': Weather.none,
    'dragon_quill': Weather.none,
    'event7_last_road': Weather.none,
    // The smaller pages, one line each in tool/stages.txt.
    'prologue_altar_blessing': Weather.none,
    'prologue_altar_curse': Weather.none,
    'prologue_cutpurse_caught': Weather.none,
    'prologue_civilian_intro': Weather.none,
    'prologue_elf_intro': Weather.none,
    'prologue_dwarf_intro': Weather.none,
    'prologue_vampire_intro': Weather.none,
    'prologue_mercenary_intro': Weather.none,
    'prologue_hendrik_wheel_fixed': Weather.rain,
    'prologue_hendrik_wheel_failed': Weather.rain,
    'prologue_hendrik_warning': Weather.none,
    'origin_civilian_debt': Weather.none,
    'origin_elf_reedboat': Weather.none,
    'origin_elf_parting': Weather.none,
    'origin_vampire_inn': Weather.none,
    'origin_vampire_well': Weather.rain,
    'origin_mercenary_scout': Weather.none,
    'origin_mercenary_badge': Weather.none,
    'origin_mercenary_broken_company': Weather.none,
    'origin_demon_suspicion': Weather.none,
    'origin_demon_departure': Weather.rain,
    'chapter1_harvest_fence_fixed': Weather.none,
    'chapter1_harvest_fence_failed': Weather.none,
    'chapter1_harvest_mira_secret': Weather.none,
    'chapter1_harvest_elf_ward_success': Weather.none,
    'chapter1_harvest_elf_ward_fail': Weather.none,
    'chapter1_harvest_dwarf_mill_success': Weather.none,
    'chapter1_harvest_dwarf_mill_fail': Weather.none,
    'chapter1_harvest_vampire_compel_success': Weather.none,
    'chapter1_harvest_vampire_compel_fail': Weather.none,
    'chapter1_harvest_mira_intervention': Weather.none,
    'chapter1_harvest_blight_lore': Weather.none,
    'civilian_intro_02': Weather.none,
    'civilian_intro_04': Weather.none,
    'civilian_gate_look_back_good': Weather.none,
    'civilian_gate_look_back_rushed': Weather.none,
    'civilian_intro_08': Weather.none,
    'civilian_intro_09': Weather.none,
    'civilian_farm_skill_success': Weather.none,
    'civilian_farm_skill_fail': Weather.none,
    'civilian_intro_11': Weather.none,
    'civilian_aldenmoor_news': Weather.none,
    'civilian_return_aveline': Weather.none,
    'civilian_return_maren': Weather.none,
    'civilian_aldenmoor_knowledge': Weather.none,
    'civilian_aldenmoor_honest': Weather.none,
    'civilian_aldenmoor_resolution': Weather.none,
    'civilian_continue_road_01': Weather.none,
    'civilian_continue_road_02': Weather.none,
    'civilian_send_word_01': Weather.none,
    'civilian_send_word_02': Weather.none,
    'wanderer_denn_race_won': Weather.none,
    'wanderer_denn_race_lost': Weather.none,
    'wanderer_denn_banter': Weather.none,
    'wanderer_denn_ignored': Weather.none,
    'wanderer_field_read_success': Weather.none,
    'wanderer_field_read_fail': Weather.none,
    'wanderer_ferrick_bought': Weather.none,
    'wanderer_ferrick_betrayed': Weather.none,
    'wanderer_ferrick_declined': Weather.none,
    'wanderer_intro_08': Weather.none,
    'wanderer_toll_paid': Weather.none,
    'wanderer_toll_talked': Weather.none,
    'wanderer_toll_refused_tense': Weather.none,
    'wanderer_toll_forced': Weather.none,
    'wanderer_toll_backed_off': Weather.none,
    'wanderer_toll_detour_through': Weather.none,
    'wanderer_intro_12': Weather.none,
    'wanderer_saoirse_lesson_good': Weather.none,
    'wanderer_saoirse_lesson_rushed': Weather.none,
    'wanderer_saoirse_lesson_partial': Weather.none,
    'wanderer_lore_suntemple': Weather.none,
    'wanderer_lore_king': Weather.none,
    'wanderer_lore_monster': Weather.none,
    'wanderer_intro_15': Weather.none,
    'wanderer_corwin_commit': Weather.none,
    'wanderer_corwin_decline': Weather.none,
    'wanderer_corwin_skeptical': Weather.none,
    'wanderer_tollkeeper_news': Weather.none,
    'wanderer_tollkeeper_scouted': Weather.none,
    'wanderer_tollkeeper_spotted': Weather.none,
    'wanderer_tollkeeper_reyes': Weather.none,
    'wanderer_tollkeeper_negotiate_win': Weather.none,
    'wanderer_tollkeeper_negotiate_fail': Weather.none,
    'wanderer_tollkeeper_infiltrate_win': Weather.none,
    'wanderer_tollkeeper_infiltrate_fail': Weather.none,
    'wanderer_tollkeeper_assault_win': Weather.none,
    'wanderer_tollkeeper_assault_fail': Weather.none,
    'ending_tollkeeper_crown_justice': Weather.none,
    'ending_tollkeeper_released': Weather.none,
    'ending_tollkeeper_redeemed': Weather.none,
    'ending_tollkeeper_dead': Weather.none,
    'wanderer_tollkeeper_dread': Weather.none,
    'wanderer_tollkeeper_reyes_history': Weather.none,
    'wanderer_tollkeeper_prep': Weather.none,
    'wanderer_tollkeeper_tactic_choice': Weather.none,
    'wanderer_tollkeeper_grievance': Weather.none,
    'wanderer_tollkeeper_guards_texture': Weather.none,
    'wanderer_tollkeeper_violence_aftermath': Weather.none,
    'wanderer_tollkeeper_standoff_moment': Weather.none,
    'wanderer_tollkeeper_disposition': Weather.none,
    'wanderer_tollkeeper_ferrick_reflects': Weather.none,
    'wanderer_tollkeeper_redeemed_where': Weather.none,
    'wanderer_tollkeeper_reyes_word': Weather.none,
    'wanderer_event_corwins_sister_01': Weather.none,
    'wanderer_corwin_rumors': Weather.none,
    'wanderer_corwin_waypoints': Weather.none,
    'wanderer_corwin_retrace': Weather.none,
    'wanderer_event_corwins_sister_02': Weather.none,
    'wanderer_event_corwins_sister_03': Weather.none,
    'corwin_river_crossed_safe': Weather.none,
    'corwin_river_crossed_rough': Weather.rain,
    'corwin_millhaven_reveal': Weather.none,
    'corwin_millhaven_travel': Weather.none,
    'corwin_millhaven_arrival': Weather.none,
    'corwin_the_truth': Weather.none,
    'corwin_talk_to_elsa': Weather.none,
    'elsa_reveals': Weather.none,
    'corwin_elsa_choice': Weather.none,
    'ending_privacy_protected': Weather.none,
    'ending_told_directly': Weather.none,
    'corwin_immediate_reunion': Weather.none,
    'ending_reunion_messy': Weather.none,
    'corwin_watch_elsa': Weather.none,
    'corwin_watch_decision': Weather.none,
    'ending_watched_told': Weather.none,
    'ending_watched_let_go': Weather.none,
    'wanderer_saoirse_explains': Weather.none,
    'wanderer_saoirse_history': Weather.none,
    'wanderer_saoirse_confront_won': Weather.none,
    'wanderer_saoirse_trap_won': Weather.none,
    'wanderer_saoirse_confront_hurt': Weather.none,
    'wanderer_saoirse_aftermath': Weather.none,
    'wanderer_saoirse_full_truth': Weather.none,
    'wanderer_saoirse_decision': Weather.none,
    'ending_saoirse_disappeared': Weather.none,
    'ending_saoirse_confronts': Weather.none,
    'ending_saoirse_stays': Weather.none,
    'wanderer_saoirse_approach': Weather.none,
    'wanderer_saoirse_trust_test': Weather.none,
    'wanderer_saoirse_court_lore': Weather.none,
    'wanderer_saoirse_marrow_methods': Weather.none,
    'wanderer_saoirse_flee_texture': Weather.none,
    'wanderer_saoirse_interrogation_lore': Weather.none,
    'wanderer_saoirse_disappear_prep': Weather.none,
    'wanderer_saoirse_stays_terms': Weather.none,
    'wanderer_saoirse_watcher_person': Weather.none,
    'road_bounty_won': Weather.none,
    'road_bounty_fled': Weather.none,
    'road_rob_won': Weather.none,
    'road_rob_fled': Weather.none,
    'love_mira_2': Weather.none,
    'love_karr_1': Weather.none,
    'love_karr_3': Weather.none,
    'rep_notice_altered': Weather.none,
    'rep_notice_seen': Weather.none,
    'rep_inn_barred': Weather.none,
    'rep_inn_welcome': Weather.none,
    'rep_dispute_terms': Weather.none,
    'rep_dispute_botched': Weather.none,
    'rep_dispute_return': Weather.none,
    'rumour_dragon': Weather.none,
    'rumour_plague': Weather.none,
    'rumour_court': Weather.none,
    'rumour_coast': Weather.rain,
    'halla_first_reading': Weather.none,
    'halla_first_page_two': Weather.none,
    'halla_first_stance': Weather.none,
    'halla_second_caught': Weather.none,
    'halla_second_missed': Weather.none,
    'halla_second_case': Weather.none,
    'halla_second_mule': Weather.none,
    'halla_third': Weather.none,
    'halla_third_table': Weather.none,
    'halla_bought': Weather.none,
    'halla_parole': Weather.none,
    'halla_outthought': Weather.none,
    'halla_argument_failed': Weather.none,
    'halla_test_failed': Weather.none,
    'halla_ally': Weather.none,
    'halla_parted': Weather.none,
    'halla_ran': Weather.none,
    'halla_fought_fled': Weather.none,
    'halla_slain': Weather.none,
    'halla_last_hunted': Weather.none,
    'halla_last_slipped': Weather.none,
    'halla_last_distrained': Weather.none,
    'halla_last_slain': Weather.none,
    'event1_levy_lore': Weather.none,
    'event1_courier_away': Weather.none,
    'event1_courier_broke_off': Weather.rain,
    'event1_courier_caught': Weather.none,
    'event1_courier_reward': Weather.none,
    'event1_courier_aside': Weather.none,
    'event1_bell_codes': Weather.none,
    'event1_road_morning': Weather.none,
    'event1_guild_office': Weather.none,
    'event1_unrest': Weather.none,
    'event1_brokered': Weather.none,
    'event1_brokered_cost': Weather.none,
    'event1_broker_failed': Weather.none,
    'event1_slow_carry': Weather.none,
    'event1_three_and_two': Weather.none,
    'event1_grain_thief': Weather.none,
    'event1_thief_down': Weather.none,
    'event1_thief_fled': Weather.none,
    'event1_eve': Weather.none,
    'event1_ram': Weather.none,
    'event1_between_lines': Weather.none,
    'event1_regime_change': Weather.none,
    'event1_council_night': Weather.none,
    'event1_farrant_spared': Weather.none,
    'event1_farrant_hanged': Weather.none,
    'event1_last_compromise': Weather.none,
    'event1_compromise_cost': Weather.none,
    'event1_sentences': Weather.rain,
    'event1_commuted': Weather.none,
    'event1_gallows': Weather.none,
    'event2_envoy_private': Weather.none,
    'event2_envoy_claim': Weather.none,
    'event2_envoy_spurned': Weather.none,
    'event2_recruitment': Weather.none,
    'event2_brewing': Weather.none,
    'event2_deserter_posted': Weather.none,
    'event2_provost': Weather.rain,
    'event2_eve': Weather.none,
    'event2_active': Weather.ash,
    'event2_fenn_out': Weather.none,
    'event2_rescue_fails': Weather.none,
    'war_wanderer_reach': Weather.none,
    'war_wanderer_fail': Weather.rain,
    'war_civilian_organize': Weather.none,
    'war_civilian_fail': Weather.none,
    'war_elf_ward_attempt': Weather.embers,
    'war_elf_fail': Weather.embers,
    'war_dwarf_engineer': Weather.none,
    'war_dwarf_fail': Weather.ash,
    'war_vampire_extract': Weather.ash,
    'war_vampire_fail': Weather.none,
    'war_mercenary_exploit': Weather.ash,
    'war_mercenary_fail': Weather.none,
    'event2_treaty': Weather.none,
    'event2_northern_victory': Weather.none,
    'event2_road_home': Weather.none,
    'event2_salt_road_checkin': Weather.none,
    'event2_salt_road_checkin_end': Weather.none,
    'event3_sweeping': Weather.none,
    'event3_offerings': Weather.none,
    'event3_lore': Weather.ash,
    'event3_vault_dust': Weather.none,
    'event3_vault_shown_out': Weather.none,
    'event3_rane_dismissed': Weather.none,
    'event3_rane_doubts': Weather.none,
    'event3_night_vault': Weather.none,
    'event3_finder_caught': Weather.none,
    'event3_finder_gone': Weather.none,
    'event3_ash_doubt': Weather.none,
    'event3_mourning': Weather.none,
    'event3_heap_searched': Weather.none,
    'event3_gathering': Weather.none,
    'event3_box_clear': Weather.none,
    'event3_box_seen': Weather.none,
    'event3_split': Weather.none,
    'event3_ash_stand': Weather.none,
    'event3_unify_held': Weather.none,
    'event3_unify_broke': Weather.embers,
    'event3_chains': Weather.none,
    'event3_new_orthodoxy': Weather.none,
    'event3_zealots': Weather.none,
    'event3_abandoned': Weather.rain,
    'dragon_supper': Weather.none,
    'dragon_warden': Weather.none,
    'dragon_shearing': Weather.none,
    'dragon_quill_lore': Weather.none,
    'dragon_gilt_lances': Weather.none,
    'dragon_wagon_seen': Weather.none,
    'dragon_wagon_rebuffed': Weather.none,
    'dragon_karr_fire': Weather.none,
    'dragon_raid_pip_saved': Weather.none,
    'dragon_raid_pip_burned': Weather.none,
    'dragon_raid_bell': Weather.none,
    'dragon_raid_ballista_hit': Weather.embers,
    'dragon_raid_ballista_miss': Weather.embers,
    'dragon_cairn': Weather.none,
    'dragon_wardstones': Weather.none,
    'dragon_tunnels': Weather.none,
    'dragon_nest_fail': Weather.none,
    'dragon_descent_blind': Weather.none,
    'dragon_karr_law': Weather.none,
    'dragon_karr_yields': Weather.none,
    'dragon_karr_refuses': Weather.none,
    'dragon_egg_taken': Weather.none,
    'dragon_egg_caught': Weather.none,
    'dragon_end_appeased': Weather.embers,
    'dragon_end_fled': Weather.none,
    'dragon_end_slain': Weather.embers,
    'dragon_end_slain_without': Weather.none,
    'dragon_coda': Weather.rain,
    'dragon_court_karr': Weather.none,
    'dragon_court_freed': Weather.none,
    'dragon_court_refused': Weather.none,
    'dragon_court_quill': Weather.none,
    'dragon_court_footnote': Weather.none,
    'dragon_tally_pip': Weather.none,
    'dragon_tally_leave': Weather.none,
    'event4_stove': Weather.none,
    'event4_lore': Weather.none,
    'event4_rumors': Weather.none,
    'event4_water': Weather.none,
    'event4_ruin': Weather.none,
    'event4_ruin_ok': Weather.none,
    'event4_ruin_bad': Weather.none,
    'event4_outbreak': Weather.none,
    'event4_corvin_grief': Weather.none,
    'event4_corvin_wall': Weather.none,
    'event4_hendrik_night': Weather.none,
    'event4_rest': Weather.none,
    'event4_line_held': Weather.none,
    'event4_line_broke': Weather.none,
    'event4_quarantine': Weather.none,
    'event4_crisis': Weather.none,
    'event4_crisis_turn': Weather.none,
    'event4_crisis_slip': Weather.none,
    'event4_spreads': Weather.none,
    'event4_mystery': Weather.none,
    'event4_hendrik_aftermath': Weather.none,
    'event4_hendrik_lesson': Weather.none,
    'event4_hendrik_rest_easy': Weather.none,
    'event4_hendrik_grief_stay': Weather.none,
    'event4_hendrik_grief_go': Weather.none,
    'event4_mira_letter_friend': Weather.none,
    'event4_mira_letter_estranged': Weather.none,
    'event5_halvern_table': Weather.none,
    'event5_marrow': Weather.none,
    'event5_belltower': Weather.none,
    'event5_precinct': Weather.none,
    'event5_precinct_ansa': Weather.none,
    'event5_precinct_rane': Weather.none,
    'event5_king_clear': Weather.none,
    'event5_king_muddled': Weather.none,
    'event5_kings_word': Weather.none,
    'event5_eulogy': Weather.none,
    'event5_wake': Weather.none,
    'event5_wake_small_hours': Weather.none,
    'event5_wake_held': Weather.none,
    'event5_wake_fell': Weather.none,
    'event5_cookshop': Weather.none,
    'event5_rolls_found': Weather.none,
    'event5_rolls_stub': Weather.none,
    'event5_eve': Weather.none,
    'event5_aldric': Weather.none,
    'event5_aldric_after': Weather.none,
    'event5_marrow_ascends': Weather.none,
    'event5_marrow_after': Weather.none,
    'event5_council_after': Weather.none,
    'event5_civil_war': Weather.none,
    'event5_war_mercy': Weather.none,
    'event5_war_death': Weather.none,
    'event5_word_seized': Weather.none,
    'event5_word_lost': Weather.none,
    'event6_sten_lore': Weather.none,
    'event6_harbour_office': Weather.none,
    'event6_torvald_yard': Weather.none,
    'event6_unify': Weather.none,
    'event6_one_plan': Weather.none,
    'event6_chain_work': Weather.none,
    'event6_council_breaks': Weather.none,
    'event6_own_shores': Weather.none,
    'event6_cairnwake_bell': Weather.none,
    'event6_yannic_map': Weather.none,
    'event6_blue_cord': Weather.none,
    'event6_cord_caught': Weather.none,
    'event6_chain_holds': Weather.none,
    'event6_chain_hurt': Weather.none,
    'event6_ebb': Weather.none,
    'event6_slack_water': Weather.none,
    'event6_levy': Weather.none,
    'event6_cairnwake_stand': Weather.embers,
    'event6_northwatch_stand': Weather.embers,
    'event6_under': Weather.none,
    'event6_gave_ground': Weather.embers,
    'event6_last_charge': Weather.embers,
    'event6_repelled': Weather.none,
    'event6_partial': Weather.none,
    'event6_full': Weather.none,
    'event6_other_name': Weather.none,
    'event7_fool': Weather.none,
    'event7_iska_doors': Weather.none,
    'event7_inn_night': Weather.none,
    'event7_knock_stopped': Weather.none,
    'event7_weight': Weather.none,
    'event7_aldous_arrives': Weather.none,
    'event7_iska_keys': Weather.none,
    'event7_mira_kitchen': Weather.none,
    'event7_farms_refused': Weather.none,
    'event7_hendrik_tools': Weather.none,
    'event7_sorne_steps': Weather.none,
    'event7_incursion': Weather.none,
    'event7_parley': Weather.none,
    'event7_evacuation': Weather.none,
    'event7_evac_routes': Weather.none,
    'event7_evac_doors': Weather.none,
    'event7_evac_caught': Weather.none,
    'event7_bridge_aldous': Weather.none,
    'event7_bridge_held': Weather.none,
    'event7_bridge_lost': Weather.none,
    'event7_bridge_cut': Weather.none,
    'event7_once_aldous': Weather.none,
    'event7_echo_remembers': Weather.none,
    'event7_echo_strikes': Weather.none,
    'event7_aldous_offer': Weather.none,
    'event7_strike_fails': Weather.none,
    'event7_bargained': Weather.none,
    'event7_realm_falls': Weather.none,
    'event7_epilogue_farm': Weather.none,
    'event7_epilogue_road': Weather.none,
    'event7_epilogue_tower': Weather.none,
    'event7_epilogue_row': Weather.none,
    'event7_epilogue_lowfold': Weather.none,
    'event8_unnamed': Weather.none,
    'event8_ally_aldous': Weather.none,
    'event8_ally_mira': Weather.none,
    'event8_ally_hendrik': Weather.none,
    'event8_ally_lowfold': Weather.none,
    'event8_ally_karr': Weather.none,
    'event8_ally_orin': Weather.none,
    'event8_ally_road': Weather.none,
    'event8_relic': Weather.none,
    'event8_night': Weather.none,
    'event8_threshold': Weather.none,
    'event8_closing': Weather.none,
    'event8_inside': Weather.none,
    'event8_fallen': Weather.none,
    'event8_counted_back': Weather.none,
    'eyes_harvest': Weather.none,
    'eyes_harvest_night': Weather.none,
    'eyes_harvest_you': Weather.none,
    'eyes_road': Weather.none,
    'eyes_road_you': Weather.none,
    'eyes_war': Weather.none,
    'eyes_war_you': Weather.rain,
    'eyes_temple': Weather.none,
    'eyes_temple_you': Weather.none,
    'eyes_dragon': Weather.none,
    'eyes_dragon_you': Weather.none,
    'eyes_plague_after': Weather.none,
    'eyes_plague_you': Weather.none,
    'eyes_crown': Weather.none,
    'eyes_crown_you': Weather.none,
    'eyes_ships_you': Weather.none,
    'eyes_legion': Weather.none,
    'eyes_legion_you': Weather.none,
    'rafe_letter': Weather.none,
    'rafe_walks': Weather.none,
    'harem_rhosyn_stung': Weather.none,
    'harem_rhosyn_supper': Weather.none,
    'love_rhosyn_2': Weather.embers,
    'love_vesper_2': Weather.none,
    'harem_corenna_meet': Weather.none,
    'love_corenna_3': Weather.none,
    'harem_jealous_mira': Weather.none,
    'harem_jealous_karr': Weather.none,
    'harem_jealous_vesper': Weather.none,
    'harem_jealous_rhosyn': Weather.none,
    'harem_jealous_corenna': Weather.none,
    'harem_kitchen': Weather.none,
    'harem_dice': Weather.none,
    'harem_bath': Weather.none,
    'event8_ally_vesper': Weather.none,
    'event8_ally_rhosyn': Weather.none,
    'event8_ally_corenna': Weather.none,
    'love_orin_2': Weather.none,
    'love_orin_2_cornered': Weather.none,
    'love_orin_2_statement': Weather.none,
    'love_orin_3': Weather.none,
    'love_orin_elsewhere': Weather.none,
    'mira_kitchen_talk': Weather.none,
    'mira_valley_meeting': Weather.none,
    'mira_goodbye': Weather.none,
    'mira_estranged_road': Weather.none,
    'mira_estranged_departure': Weather.none,
    'royal_tavern_attack': Weather.none,
    'royal_tavern_after': Weather.none,
    'royal_border_watch': Weather.ash,
    'royal_elowen_night': Weather.none,
    'royal_childhood_fenn': Weather.none,
    'royal_family_dinner': Weather.none,
    'royal_departure': Weather.none,
    'salt_road_yeva_debt': Weather.none,
    'salt_road_petra_truth': Weather.none,
    'home_civilian_after': Weather.none,
    'home_elf_after': Weather.none,
    'home_dwarf_after': Weather.none,
    'home_vampire_after': Weather.none,
    'home_mercenary_after': Weather.none,
    'home_orc_after': Weather.none,
    'home_demon_after': Weather.none,
    'home_wanderer_after': Weather.none,
    'herald_one': Weather.none,
    'herald_one_talk': Weather.none,
    'herald_one_open': Weather.none,
    'herald_two': Weather.none,
    'herald_two_price': Weather.none,
    'herald_three': Weather.none,
    'herald_three_step': Weather.snow,
    'own_elf': Weather.none,
    'own_elf_choice': Weather.none,
    'own_elf_one': Weather.none,
    'own_elf_two': Weather.none,
    'own_dwarf': Weather.none,
    'own_dwarf_choice': Weather.none,
    'own_dwarf_one': Weather.none,
    'own_dwarf_two': Weather.none,
    'own_vampire': Weather.none,
    'own_vampire_choice': Weather.none,
    'own_vampire_one': Weather.none,
    'own_vampire_two': Weather.embers,
    'own_mercenary': Weather.none,
    'own_mercenary_choice': Weather.none,
    'own_mercenary_one': Weather.rain,
    'own_mercenary_two': Weather.none,
    'own_orc': Weather.none,
    'own_orc_choice': Weather.embers,
    'own_orc_one': Weather.embers,
    'own_orc_two': Weather.none,
    'own_demon': Weather.rain,
    'own_demon_choice': Weather.none,
    'own_demon_one': Weather.none,
    'own_demon_two': Weather.none,
    'own_civilian': Weather.none,
    'own_civilian_choice': Weather.snow,
    'own_civilian_one': Weather.none,
    'own_civilian_two': Weather.snow,
    'own_royal': Weather.none,
    'own_royal_choice': Weather.none,
    'own_royal_one': Weather.none,
    'own_royal_two': Weather.none,
    'own_wanderer': Weather.rain,
    'own_wanderer_choice': Weather.none,
    'own_wanderer_one': Weather.none,
    'own_wanderer_two': Weather.none,
    'event2_settled': Weather.none,
    'dragon_settled': Weather.none,
    'event5_settled': Weather.none,
    'event7_settled': Weather.none,
    'interlude_tamsin_rumor': Weather.none,
    'epilogue_jessa': Weather.none,
    'epilogue_year': Weather.none,
    'event3_procession': Weather.none,
    'event3_wake_after': Weather.none,
    'harem_end_square': Weather.none,
    'event2_well_hour': Weather.none,
    'event2_crown_victory': Weather.none,
    'event7_last_evening': Weather.none,
    'event7_strike': Weather.none,
    'event1_crushed': Weather.none,
    'event2_veteran': Weather.embers,
    'event1_collector_table': Weather.embers,
    'event3_rane': Weather.none,
    'event6_cairnwake': Weather.none,
    'event5_rolls': Weather.none,
    'event5_war_gallery': Weather.ash,
    'event5_war_after': Weather.none,
    'event5_coda': Weather.none,
    'event4_last_story': Weather.none,
    'event3_coda': Weather.none,
    'event1_coda': Weather.none,
    'salt_road_departure': Weather.none,
    'event4_mira_check': Weather.none,
    'event4_contained': Weather.none,
  };
}

const _w = 160;
const _h = 90;

/// A story picture: two frames that trade places (lights flicker, water
/// and smoke move) with weather drifting over the top.
class PixelPicture extends StatefulWidget {
  final String id;
  final Weather weather;
  final bool framed;
  const PixelPicture(
    this.id, {
    super.key,
    this.weather = Weather.none,
    this.framed = true,
  });

  @override
  State<PixelPicture> createState() => _PixelPictureState();
}

class _PixelPictureState extends State<PixelPicture>
    with SingleTickerProviderStateMixin {
  late final AnimationController _clock =
      AnimationController(vsync: this, duration: const Duration(seconds: 48))
        ..addListener(
            () => _frame.value = _flicker[(_clock.value * 64).floor() % 8]);

  /// Eight beats in the loop: mostly frame 0, with an uneven flicker so
  /// firelight does not tick like a clock.
  static const _flicker = [0, 0, 1, 0, 1, 1, 0, 1];
  final _frame = ValueNotifier<int>(0);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!Awake.of(context)) {
      _clock.stop();
    } else if (!_clock.isAnimating) {
      _clock.repeat();
    }
  }

  @override
  void dispose() {
    _clock.dispose();
    _frame.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final picture = RepaintBoundary(
      child: Stack(
        fit: StackFit.expand,
        children: [
          // Shows only until the picture has loaded (or if it never
          // does): a dusk panel, never an empty frame.
          const DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [Color(0xFF2B2A4A), Color(0xFF4A3220)],
              ),
            ),
          ),
          // The camera leans a little one way and back. The picture is
          // its own layer, so that only moves it; nothing is redrawn.
          Flow(
            delegate: _Drift(_clock),
            children: [
              RepaintBoundary(
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    ValueListenableBuilder<int>(
                      valueListenable: _frame,
                      builder: (context, frame, _) => SheetFrame(
                        'assets/images/illustrations/${widget.id}.png',
                        frame: frame,
                        fit: BoxFit.cover,
                        alignment: Alignment.bottomCenter,
                      ),
                    ),
                    if (LiveArt._life[widget.id] case final Map life?)
                      if (widget.framed)
                        RepaintBoundary(
                          child:
                              CustomPaint(painter: _LifePainter(life, _clock)),
                        ),
                  ],
                ),
              ),
            ],
          ),
          if (widget.weather != Weather.none)
            CustomPaint(painter: _WeatherPainter(widget.weather, _clock)),
        ],
      ),
    );
    if (!widget.framed) return picture;
    return Container(
      decoration: BoxDecoration(
        border: Border.all(color: Px.of(context).text, width: Px.unit),
      ),
      child: AspectRatio(aspectRatio: _w / _h, child: ClipRect(child: picture)),
    );
  }
}

/// Leans the picture a little one way and back while it is painted. A
/// Transform would do the same, but it also asks for the page's whole
/// reading order to be worked out again on every frame.
class _Drift extends FlowDelegate {
  final Animation<double> clock;
  _Drift(this.clock) : super(repaint: clock);

  @override
  void paintChildren(FlowPaintingContext context) {
    const more = 0.06;
    final a = clock.value * 2 * pi;
    final x = -context.size.width * more * (0.5 + 0.5 * sin(a * 2));
    final y = -context.size.height * more * (0.6 + 0.4 * cos(a));
    context.paintChild(0,
        transform: Matrix4.translationValues(x, y, 0)
          ..multiply(Matrix4.diagonal3Values(1 + more, 1 + more, 1)));
  }

  @override
  BoxConstraints getConstraintsForChild(int i, BoxConstraints constraints) =>
      BoxConstraints.tight(constraints.biggest);

  @override
  bool shouldRepaint(_Drift old) => old.clock != clock;
}

/// The small things that move in a picture: light breathing over its
/// fires with sparks and smoke going up, stars that twinkle, and whatever
/// the air of the place holds. Where they are comes from
/// tool/find_lights.py, which reads it off the picture itself.
class _LifePainter extends CustomPainter {
  final Map life;
  final Animation<double> clock;
  _LifePainter(this.life, this.clock) : super(repaint: clock);

  @override
  void paint(Canvas canvas, Size size) {
    // Whole turns only of anything over the 48 seconds, or it would jump
    // when the clock starts again.
    final t = clock.value;
    final px = size.width / _w;
    final rows = size.height / px;
    final paint = Paint()..isAntiAlias = false;
    void dot(double x, double y, double w, double h, Color c, double a) {
      if (a <= 0) return;
      paint.color = c.withValues(alpha: a.clamp(0.0, 1.0));
      canvas.drawRect(Rect.fromLTWH(x * px, y * px, w * px, h * px), paint);
    }

    double wave(double turns, [double at = 0]) =>
        sin((t * turns + at) * 2 * pi);
    canvas.clipRect(Offset.zero & size);

    for (final (i, star) in (life['stars'] as List).indexed) {
      final x = (star[0] as int).toDouble(), y = (star[1] as int).toDouble();
      final a = wave(9.0 + i * 5 % 13, i * 0.37);
      // Out for a moment, or flaring into a small cross.
      if (a < -0.4) dot(x, y, 1, 1, const Color(0xFF141830), (-a - 0.4) * 1.3);
      if (a > 0.75) {
        final f = (a - 0.75) * 3;
        dot(x - 1, y, 3, 1, Px.vellum, f);
        dot(x, y - 1, 1, 3, Px.vellum, f);
      }
    }

    for (final (i, light) in (life['lights'] as List).indexed) {
      final x = (light[0] as int) + 0.5, y = (light[1] as int) + 0.5;
      final big = (light[2] as int).toDouble();
      final breath = 0.5 + 0.28 * wave(37, i * 0.31) + 0.22 * wave(83, i * 0.7);
      final at = Offset(x * px, y * px), r = (7 + big * 5 + breath * 2.5) * px;
      canvas.drawCircle(
        at,
        r,
        Paint()
          ..blendMode = BlendMode.plus
          ..shader = RadialGradient(colors: [
            const Color(0xFFFFA04A).withValues(alpha: 0.13 + 0.13 * breath),
            const Color(0x00FF8A3A),
          ]).createShader(Rect.fromCircle(center: at, radius: r)),
      );
      // A lamp keeps to itself; a fire throws sparks and smoke.
      if (big < 2) continue;
      for (var k = 0; k < 5; k++) {
        final p = (t * (20 + k * 3) + k * 0.23 + i * 0.4) % 1;
        dot(
            x + sin(p * 7 + k * 2) * (1.5 + p * 4),
            y - 2 - p * (16 + big * 4),
            1,
            1,
            k.isEven ? const Color(0xFFFFC46B) : const Color(0xFFE8742C),
            1.2 * (1 - p));
      }
      if (life['air'] == 'dust') continue;
      for (var k = 0; k < 4; k++) {
        final p = (t * 9 + k / 4 + i * 0.17) % 1;
        dot(x - 2 + p * 9 + sin(p * 5 + k) * 1.5, y - 8 - p * 28, 2 + p * 4,
            2 + p * 3, const Color(0xFFB9B3BE), 0.2 * sin(p * pi));
      }
    }

    final r = Random(5);
    switch (life['air']) {
      case 'dust':
        for (var i = 0; i < 16; i++) {
          final x = r.nextDouble() * _w, y = r.nextDouble() * rows;
          final n = 1.0 + r.nextInt(2);
          dot(x + wave(n, i * 0.3) * 6, (y - t * rows * n) % rows, 1, 1,
              const Color(0xFFF3DDA8), 0.22 + 0.22 * wave(n * 5, i * 0.17));
        }
      case 'birds':
        // Now and then a few cross the sky together.
        for (var i = 0; i < 5; i++) {
          final p = (t * 2 + 0.55) % 1;
          final x = p * (_w + 90) - 40 - i % 3 * 7.0 - i * 3;
          final y = rows * 0.2 + (i - 2).abs() * 3.0 + wave(6, i * 0.1) * 1.5;
          final up = wave(96, i * 0.21) > 0;
          const c = Color(0xFF2B2430);
          dot(x, y, 1, 1, c, 0.85);
          dot(x - 1, y + (up ? -1 : 0), 1, 1, c, 0.85);
          dot(x + 1, y + (up ? -1 : 0), 1, 1, c, 0.85);
          dot(x - 2, y + (up ? -1 : 1), 1, 1, c, 0.7);
          dot(x + 2, y + (up ? -1 : 1), 1, 1, c, 0.7);
        }
      case 'fireflies':
        for (var i = 0; i < 14; i++) {
          final x = r.nextDouble() * _w,
              y = rows * (0.6 + 0.36 * r.nextDouble());
          final n = 2.0 + r.nextInt(3);
          final a = wave(n * 6, i * 0.29);
          final at =
              Offset(x + wave(n, i * 0.4) * 7, y + wave(n + 1, i * 0.7) * 4);
          dot(at.dx - 1, at.dy - 1, 3, 3, const Color(0xFFD8E86A), a * 0.2);
          dot(at.dx, at.dy, 1, 1, const Color(0xFFF2F5A0), a);
        }
      case 'mist':
        for (var i = 0; i < 5; i++) {
          final w = 60.0 + r.nextInt(50), y = rows * (0.56 + i * 0.07);
          final x = (r.nextDouble() * 260 + t * 260 * (1 + i % 2)) % 260 - 100;
          for (var k = 0; k < 3; k++) {
            dot(x + k * 7, y + k - 1, w - k * 14, 3.0 - k * 0.6,
                const Color(0xFFDDE2E6), 0.07);
          }
        }
    }
  }

  @override
  bool shouldRepaint(_LifePainter old) => old.life != life;
}

class _WeatherPainter extends CustomPainter {
  final Weather weather;
  final Animation<double> clock;
  _WeatherPainter(this.weather, this.clock) : super(repaint: clock);

  @override
  void paint(Canvas canvas, Size size) {
    final t = clock.value * 8 % 1;
    final px = size.width / _w;
    final rows = size.height / px;
    final paint = Paint()..isAntiAlias = false;
    void dot(num x, num y, num w, num h, Color c) {
      paint.color = c;
      canvas.drawRect(Rect.fromLTWH(x * px, y * px, w * px, h * px), paint);
    }

    canvas.clipRect(Offset.zero & size);
    final r = Random(11);
    switch (weather) {
      case Weather.none:
        return;
      case Weather.rain:
        for (var i = 0; i < 70; i++) {
          final x = r.nextInt(_w + 30), y0 = r.nextDouble() * rows;
          final y = (y0 + t * rows * 4) % rows;
          dot(x - y * 0.25, y, 1, 3, const Color(0x88C2BEC6));
        }
      case Weather.snow:
        for (var i = 0; i < 50; i++) {
          final x0 = r.nextInt(_w), y0 = r.nextDouble() * rows;
          dot(x0 + sin(t * 2 * pi + i) * 2, (y0 + t * rows) % rows, 1, 1,
              Px.vellum);
        }
      case Weather.embers:
        for (var i = 0; i < 36; i++) {
          final x0 = r.nextInt(_w), y0 = r.nextDouble() * rows;
          dot(x0 + sin(t * 4 * pi + i) * 3, (y0 - t * rows * 2) % rows, 1, 1,
              i.isEven ? const Color(0xFFE07B2E) : Px.gold);
        }
      case Weather.ash:
        for (var i = 0; i < 44; i++) {
          final x0 = r.nextInt(_w), y0 = r.nextDouble() * rows;
          dot((x0 + t * 30 + sin(i + t * 2 * pi) * 2) % _w,
              (y0 + t * rows * 0.5) % rows, 1, 1, const Color(0xAA8C8791));
        }
    }
  }

  @override
  bool shouldRepaint(_WeatherPainter old) => old.weather != weather;
}
