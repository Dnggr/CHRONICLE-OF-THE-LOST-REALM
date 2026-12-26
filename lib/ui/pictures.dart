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
