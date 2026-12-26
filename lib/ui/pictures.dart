import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';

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

/// A face that breathes, blinks and, while [speaking], talks. [id] is a
/// portrait file name without extension. The sheet has six frames:
/// rest, blink, talk, then the same three breathing in.
class Portrait extends StatefulWidget {
  final String id;
  final double size;
  final bool speaking;

  /// How long the mouth moves once [speaking] starts: as long as the
  /// words of the line take to arrive.
  final Duration talkFor;
  const Portrait(this.id,
      {super.key,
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
  };

  /// The same people under the other names the story calls them by.
  static const _aliases = {
    'Elder Maren': 'Maren',
    'Elder Pella': 'Pella',
    'Bailiff Reyes': 'Reyes',
    "Rafe's Letter": 'Rafe',
  };

  static String? forSpeaker(String name) {
    final speaker = _aliases[name] ?? name;
    return _speakers.contains(speaker)
        ? speaker.toLowerCase().replaceAll(RegExp('[ -]'), '_')
        : null;
  }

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
        frame: face + (_in ? 3 : 0),
        frames: 6,
      ),
    );
  }
}

enum Weather { none, rain, snow, embers, ash }

/// Pictures by the scene they open, with the weather that falls across
/// them. The image is assets/images/illustrations/<scene id>.png.
class Pictures {
  /// Loads every scene picture and portrait into memory, so a picture
  /// is already there when its scene arrives instead of filling in late.
  ///
  /// One at a time, once the page has settled: all of them at once made
  /// the first moments of a game stutter.
  static Future<void> warmUp(BuildContext context) async {
    await Future<void>.delayed(const Duration(milliseconds: 900));
    for (final file in [
      for (final speaker in Portrait._speakers)
        'portraits/${Portrait.forSpeaker(speaker)}',
      for (final id in all.keys) 'illustrations/$id',
    ]) {
      if (!context.mounted) return;
      await precacheImage(AssetImage('assets/images/$file.png'), context,
          onError: (_, __) {});
    }
  }

  static const all = <String, Weather>{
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
      AnimationController(vsync: this, duration: const Duration(seconds: 6))
        ..addListener(
            () => _frame.value = _flicker[(_clock.value * 8).floor() % 8]);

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
          // Its own layer: it changes a few times a second, what drifts
          // over it on every frame.
          RepaintBoundary(
            child: ValueListenableBuilder<int>(
              valueListenable: _frame,
              builder: (context, frame, _) => SheetFrame(
                'assets/images/illustrations/${widget.id}.png',
                frame: frame,
                fit: BoxFit.cover,
                alignment: Alignment.bottomCenter,
              ),
            ),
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
      child: AspectRatio(aspectRatio: _w / _h, child: picture),
    );
  }
}

class _WeatherPainter extends CustomPainter {
  final Weather weather;
  final Animation<double> clock;
  _WeatherPainter(this.weather, this.clock) : super(repaint: clock);

  @override
  void paint(Canvas canvas, Size size) {
    final t = clock.value;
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
