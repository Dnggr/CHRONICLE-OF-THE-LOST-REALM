import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../engine/game_controller.dart';
import '../effects.dart';
import '../pictures.dart';
import '../pixel.dart';
import 'history_screen.dart';
import 'settings_screen.dart';

/// The home screen. Every other top-level screen is reached from here,
/// and death returns here, so the Chronicle is always seen before the
/// next life begins.
///
/// It is a living picture: night scenes from the story pan slowly
/// behind the title and dissolve into one another in blocks, with their
/// own weather, stars, the odd shooting star and low fog. The title
/// drops in letter by letter and burns like a sign over a fire. Tapping
/// anywhere throws sparks. All of it stands still under reduced motion.
class MainMenuScreen extends StatelessWidget {
  const MainMenuScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<GameController>();
    final deceasedCount = controller.world.deceasedHeroes.length;

    final buttons = <_MenuButton>[
      if (controller.hasActiveRun)
        _MenuButton(
          label: 'Continue',
          filled: true,
          onTap: controller.resumeGame,
        ),
      _MenuButton(
        label: 'New Game',
        filled: !controller.hasActiveRun,
        onTap: () => _confirmNewGame(context, controller),
      ),
      _MenuButton(
        label: 'History',
        onTap: () => Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => const HistoryScreen()),
        ),
      ),
      _MenuButton(
        label: 'Settings',
        onTap: () => Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => const SettingsScreen()),
        ),
      ),
    ];

    return Scaffold(
      backgroundColor: Px.ink,
      body: _TapSparks(
        child: Stack(
          children: [
            const Positioned.fill(child: _Backdrop()),
            // Dark at the foot so the buttons read; a ring of shadow
            // round the edges like an old lantern-slide.
            const Positioned.fill(
              child: IgnorePointer(
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [
                        Color(0x441F1A24),
                        Color(0x001F1A24),
                        Color(0x661F1A24),
                        Color(0xCC1F1A24),
                      ],
                      stops: [0, 0.3, 0.55, 1],
                    ),
                  ),
                ),
              ),
            ),
            const Positioned.fill(
              child: IgnorePointer(
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    gradient: RadialGradient(
                      radius: 1.1,
                      colors: [Colors.transparent, Color(0xCC1F1A24)],
                      stops: [0.55, 1],
                    ),
                  ),
                ),
              ),
            ),
            const Positioned.fill(child: _Fog()),
            SafeArea(
              child: Center(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.fromLTRB(28, 24, 28, 60),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const _Title(),
                      const SizedBox(height: 14),
                      PopIn(
                        delay: const Duration(milliseconds: 1300),
                        // A dark strip: the picture behind can be as
                        // bright as an open book.
                        child: Container(
                          color: Px.ink.withValues(alpha: 0.6),
                          padding: const EdgeInsets.symmetric(
                              horizontal: 10, vertical: 3),
                          child: Text(
                            deceasedCount == 0
                                ? 'No hero has yet fallen. The realm awaits its first.'
                                : 'The realm remembers $deceasedCount who came before.',
                            textAlign: TextAlign.center,
                            style: Px.body(14, Px.vellum.withValues(alpha: 0.9))
                                .copyWith(shadows: _inkShadow),
                          ),
                        ),
                      ),
                      if (controller.world.mostRecentHero case final last?)
                        PopIn(
                          delay: const Duration(milliseconds: 1450),
                          child: Padding(
                            padding: const EdgeInsets.only(top: 6),
                            child: Text(
                              'Last: ${last.name}. ${last.causeOfDeath}.',
                              textAlign: TextAlign.center,
                              style:
                                  Px.body(13, Px.vellum.withValues(alpha: 0.75))
                                      .copyWith(shadows: _inkShadow),
                            ),
                          ),
                        ),
                      const SizedBox(height: 40),
                      for (final (i, button) in buttons.indexed)
                        PopIn(
                          key: ValueKey(button.label),
                          delay: Duration(milliseconds: 1500 + i * 120),
                          rise: 18,
                          bounce: true,
                          child:
                              button.filled ? _Breathe(child: button) : button,
                        ),
                    ],
                  ),
                ),
              ),
            ),
            const Positioned(
              left: 0,
              right: 0,
              bottom: 0,
              child: SafeArea(top: false, child: _Caption()),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _confirmNewGame(
    BuildContext context,
    GameController controller,
  ) async {
    if (!controller.hasActiveRun) {
      controller.goToCharacterCreation();
      return;
    }

    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Abandon current run?'),
        content: const Text(
          'Starting a new game will abandon your current adventurer '
          'without recording them in the Chronicle. This cannot be '
          'undone. Continue?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Abandon and start new'),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      controller.goToCharacterCreation();
    }
  }
}

const _inkShadow = [Shadow(color: Px.ink, offset: Offset(2, 2))];

/// The scenes the menu shows, with the air that goes with each and a
/// line naming where it is.
const _slides = [
  (
    id: 'wanderer_intro_01',
    weather: Weather.none,
    caption: 'Nobody sets out to be written down.'
  ),
  (
    id: 'dragon_night_raid',
    weather: Weather.embers,
    caption: 'Lowfold, the night the dogs went quiet.'
  ),
  (
    id: 'event7_omens',
    weather: Weather.snow,
    caption: 'Cawdle Cross, where the grain road meets the river.'
  ),
  (
    id: 'royal_last_vigil',
    weather: Weather.none,
    caption: 'The palace chapel, the last vigil.'
  ),
  (
    id: 'event2_burning',
    weather: Weather.embers,
    caption: 'The peaks above the northern war.'
  ),
  (
    id: 'event8_revealed',
    weather: Weather.ash,
    caption: 'The door where the Herald stood.'
  ),
];

/// Shared so the caption can follow the picture.
final _slide = ValueNotifier<int>(0);

/// A picture wider than the screen, drifting from one side to the other,
/// replaced every few seconds by the next one, which clears in over it
/// block by block.
class _Backdrop extends StatefulWidget {
  const _Backdrop();

  @override
  State<_Backdrop> createState() => _BackdropState();
}

class _BackdropState extends State<_Backdrop> with TickerProviderStateMixin {
  static const _hold = Duration(seconds: 10);

  late final _pan =
      AnimationController(vsync: this, duration: const Duration(seconds: 22));
  late final _swap = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 1400), value: 1);
  Timer? _timer;
  int _current = 0;
  int _previous = 0;

  @override
  void initState() {
    super.initState();
    _current = _slide.value;
    _previous = _current;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _timer?.cancel();
    if (motionOff(context)) {
      _pan.stop();
      _pan.value = 0.5;
      return;
    }
    if (!_pan.isAnimating) _pan.repeat(reverse: true);
    _timer = Timer.periodic(_hold, (_) => _next());
  }

  void _next() {
    if (!mounted) return;
    setState(() {
      _previous = _current;
      _current = (_current + 1) % _slides.length;
      _slide.value = _current;
    });
    _swap.forward(from: 0);
  }

  @override
  void dispose() {
    _timer?.cancel();
    _pan.dispose();
    _swap.dispose();
    super.dispose();
  }

  Widget _picture(int index, double width, double height) {
    final slide = _slides[index];
    return AnimatedBuilder(
      animation: _pan,
      builder: (context, child) {
        final travel = width - MediaQuery.of(context).size.width;
        final x = -travel * Curves.easeInOut.transform(_pan.value);
        // Snap to whole picture-pixels so the art steps, never smears.
        final px = height / 90;
        return Transform.translate(
          offset: Offset((x / px).round() * px, 0),
          child: child,
        );
      },
      child: OverflowBox(
        alignment: Alignment.topLeft,
        minWidth: width,
        maxWidth: width,
        minHeight: height,
        maxHeight: height,
        child: PixelPicture(slide.id, weather: slide.weather, framed: false),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: RepaintBoundary(
        child: LayoutBuilder(builder: (context, box) {
          // The picture fills the top of a tall phone screen, wide
          // enough to pan across, and fades into the night below where
          // the buttons sit. Any bigger and a 160-pixel picture turns
          // to mush.
          final height = min(
              box.maxHeight, max(box.maxHeight * 0.62, box.maxWidth * 9 / 16));
          final width = max(box.maxWidth, height * 16 / 9);
          return Stack(
            fit: StackFit.expand,
            children: [
              Positioned(
                left: 0,
                right: 0,
                top: 0,
                height: height,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    _picture(_previous, width, height),
                    AnimatedBuilder(
                      animation: _swap,
                      builder: (context, child) => ClipPath(
                        clipper: _BlockReveal(_swap.value),
                        child: child,
                      ),
                      child: KeyedSubtree(
                        key: ValueKey(_current),
                        child: _picture(_current, width, height),
                      ),
                    ),
                    // The foot of the picture sinks into the dark.
                    const Positioned(
                      left: 0,
                      right: 0,
                      bottom: -1,
                      height: 140,
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          gradient: LinearGradient(
                            begin: Alignment.topCenter,
                            end: Alignment.bottomCenter,
                            colors: [Color(0x001F1A24), Px.ink],
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const _Stars(),
              Positioned.fill(
                child: AmbientLayer(
                  weather: _slides[_current].weather,
                  strength: 0.8,
                ),
              ),
            ],
          );
        }),
      ),
    );
  }
}

/// The part of the screen the incoming picture has claimed at [t]:
/// square blocks, roughly from the top down, raggedly.
class _BlockReveal extends CustomClipper<Path> {
  final double t;
  _BlockReveal(this.t);

  @override
  Path getClip(Size size) {
    if (t >= 1) return Path()..addRect(Offset.zero & size);
    const block = 28.0;
    final cols = (size.width / block).ceil();
    final rows = (size.height / block).ceil();
    final r = Random(5);
    final path = Path();
    for (var y = 0; y < rows; y++) {
      for (var x = 0; x < cols; x++) {
        final at = y / rows * 0.6 + r.nextDouble() * 0.4;
        if (t >= at) {
          path.addRect(Rect.fromLTWH(x * block, y * block, block, block));
        }
      }
    }
    return path;
  }

  @override
  bool shouldReclip(_BlockReveal old) => old.t != t;
}

/// Stars that come and go across the top of the sky, and now and then
/// one that falls.
class _Stars extends StatefulWidget {
  const _Stars();

  @override
  State<_Stars> createState() => _StarsState();
}

class _StarsState extends State<_Stars> with SingleTickerProviderStateMixin {
  late final _clock =
      AnimationController(vsync: this, duration: const Duration(seconds: 9));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) {
      _clock.stop();
    } else if (!_clock.isAnimating) {
      _clock.repeat();
    }
  }

  @override
  void dispose() {
    _clock.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => RepaintBoundary(
        child: AnimatedBuilder(
          animation: _clock,
          builder: (context, _) => CustomPaint(
            size: Size.infinite,
            painter: _StarPainter(_clock.value),
          ),
        ),
      );
}

class _StarPainter extends CustomPainter {
  final double t;
  _StarPainter(this.t);

  @override
  void paint(Canvas canvas, Size size) {
    const px = 3.0;
    final paint = Paint()..isAntiAlias = false;
    final r = Random(21);
    for (var i = 0; i < 40; i++) {
      final x = r.nextDouble() * size.width;
      final y = r.nextDouble() * size.height * 0.32;
      final phase = r.nextDouble() * 2 * pi;
      final speed = 1 + r.nextInt(3);
      final glow = 0.5 + 0.5 * sin(t * 2 * pi * speed + phase);
      paint.color =
          const Color(0xFFF6F1E0).withValues(alpha: 0.15 + 0.7 * glow);
      final s = glow > 0.92 && i % 4 == 0 ? px * 2 : px;
      canvas.drawRect(
        Rect.fromLTWH((x / px).floor() * px, (y / px).floor() * px, s, s),
        paint,
      );
    }

    // One shooting star per loop, in its last fifth, somewhere new
    // each time the loop comes round is not needed: one place is fine.
    final fall = (t - 0.78) / 0.12;
    if (fall > 0 && fall < 1) {
      final start = Offset(size.width * 0.85, size.height * 0.05);
      final end = Offset(size.width * 0.3, size.height * 0.22);
      for (var k = 0; k < 9; k++) {
        final f = fall - k * 0.025;
        if (f < 0 || f > 1) continue;
        final p = Offset.lerp(start, end, f)!;
        paint.color = (k == 0 ? Px.vellum : Px.gold)
            .withValues(alpha: (1 - k / 9) * (1 - fall * 0.6));
        canvas.drawRect(
          Rect.fromLTWH(
              (p.dx / px).floor() * px, (p.dy / px).floor() * px, px, px),
          paint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(_StarPainter old) => old.t != t;
}

/// Two bands of low mist sliding past each other at the foot of the
/// picture, at different speeds, in hard-edged blocks.
class _Fog extends StatefulWidget {
  const _Fog();

  @override
  State<_Fog> createState() => _FogState();
}

class _FogState extends State<_Fog> with SingleTickerProviderStateMixin {
  late final _clock =
      AnimationController(vsync: this, duration: const Duration(seconds: 40));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) {
      _clock.stop();
    } else if (!_clock.isAnimating) {
      _clock.repeat();
    }
  }

  @override
  void dispose() {
    _clock.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => IgnorePointer(
        child: RepaintBoundary(
          child: AnimatedBuilder(
            animation: _clock,
            builder: (context, _) => CustomPaint(
              size: Size.infinite,
              painter: _FogPainter(_clock.value),
            ),
          ),
        ),
      );
}

class _FogPainter extends CustomPainter {
  final double t;
  _FogPainter(this.t);

  @override
  void paint(Canvas canvas, Size size) {
    const block = 12.0;
    final paint = Paint()..isAntiAlias = false;
    final cols = (size.width / block).ceil() + 1;
    for (final (band, top, speed, alpha) in [
      (0, 0.50, 1.0, 0.09),
      (1, 0.60, -2.0, 0.12),
    ]) {
      final shift = t * speed * size.width;
      for (var c = 0; c < cols; c++) {
        final x = (c * block + shift) % (cols * block) - block;
        // A rolling outline: thickness wanders along the band.
        final wave = sin((c + band * 7) * 0.45) + sin((c + band * 3) * 0.17);
        final h = block * (2 + (wave + 2).round());
        paint.color = const Color(0xFFD3C59B).withValues(alpha: alpha);
        canvas.drawRect(
          Rect.fromLTWH(x, size.height * top - h / 2, block, h),
          paint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(_FogPainter old) => old.t != t;
}

/// The title. Each letter falls into place, then the whole sign hangs
/// there, breathing a little, its glow flickering like it is lit from
/// below, with a glint crossing it now and then.
class _Title extends StatefulWidget {
  const _Title();

  @override
  State<_Title> createState() => _TitleState();
}

class _TitleState extends State<_Title> with SingleTickerProviderStateMixin {
  late final _clock =
      AnimationController(vsync: this, duration: const Duration(seconds: 4));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) {
      _clock.stop();
    } else if (!_clock.isAnimating) {
      _clock.repeat();
    }
  }

  @override
  void dispose() {
    _clock.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    const lines = ['CHRONICLE OF', 'THE LOST REALM'];
    var index = 0;
    final rows = [
      for (final line in lines)
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (final letter in line.split(''))
              PopIn(
                delay: Duration(milliseconds: 200 + 45 * index++),
                duration: const Duration(milliseconds: 420),
                rise: -28,
                bounce: true,
                child: Text(letter, style: Px.title(32, Px.gold)),
              ),
          ],
        ),
    ];
    return AnimatedBuilder(
      animation: _clock,
      builder: (context, child) {
        final t = _clock.value * 2 * pi;
        // Firelight: two waves out of step, so it never repeats evenly.
        final flicker = 0.55 + 0.25 * sin(t * 3) + 0.2 * sin(t * 7 + 1);
        return Transform.translate(
          offset: Offset(0, (sin(t) * 3).roundToDouble()),
          child: DecoratedBox(
            decoration: BoxDecoration(
              boxShadow: [
                BoxShadow(
                  color:
                      const Color(0xFFE07B2E).withValues(alpha: 0.22 * flicker),
                  blurRadius: 40,
                  spreadRadius: 4,
                ),
              ],
            ),
            child: child,
          ),
        );
      },
      child: Glint(
        every: const Duration(milliseconds: 4200),
        child: FittedBox(
          child: DefaultTextStyle.merge(
            style: const TextStyle(
              shadows: [
                Shadow(color: Color(0xFF5A3A12), offset: Offset(3, 3)),
                Shadow(color: Px.ink, offset: Offset(5, 5)),
              ],
            ),
            child: Column(children: rows),
          ),
        ),
      ),
    );
  }
}

/// Names the place on screen, and changes with it.
class _Caption extends StatelessWidget {
  const _Caption();

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 0, 24, 14),
      child: ValueListenableBuilder<int>(
        valueListenable: _slide,
        builder: (context, index, _) => AnimatedSwitcher(
          duration: const Duration(milliseconds: 900),
          child: Text(
            _slides[index].caption,
            key: ValueKey(index),
            textAlign: TextAlign.center,
            style: Px.body(12, Px.vellum.withValues(alpha: 0.55))
                .copyWith(fontStyle: FontStyle.italic, shadows: _inkShadow),
          ),
        ),
      ),
    );
  }
}

/// Wherever a finger lands, sparks fly off it.
class _TapSparks extends StatefulWidget {
  final Widget child;
  const _TapSparks({required this.child});

  @override
  State<_TapSparks> createState() => _TapSparksState();
}

class _TapSparksState extends State<_TapSparks> with TickerProviderStateMixin {
  final _bursts = <(Offset, AnimationController, int)>[];
  var _seed = 0;

  void _spark(Offset at) {
    if (motionOff(context)) return;
    final c = AnimationController(
        vsync: this, duration: const Duration(milliseconds: 650));
    final burst = (at, c, _seed++);
    c.addStatusListener((status) {
      if (status == AnimationStatus.completed && mounted) {
        setState(() => _bursts.remove(burst));
        c.dispose();
      }
    });
    setState(() => _bursts.add(burst));
    c.forward();
  }

  @override
  void dispose() {
    for (final (_, c, _) in _bursts) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Listener(
      behavior: HitTestBehavior.translucent,
      onPointerDown: (e) => _spark(e.localPosition),
      child: Stack(
        children: [
          Positioned.fill(child: widget.child),
          for (final (at, c, seed) in _bursts)
            Positioned.fill(
              child: IgnorePointer(
                child: AnimatedBuilder(
                  animation: c,
                  builder: (context, _) => CustomPaint(
                    painter: SparkPainter(
                      t: c.value,
                      origin: at,
                      color: seed.isEven ? Px.gold : const Color(0xFFE07B2E),
                      count: 14,
                      seed: seed,
                      reach: 54,
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

/// A slow gold glow round the button the player most likely wants.
class _Breathe extends StatefulWidget {
  final Widget child;
  const _Breathe({required this.child});

  @override
  State<_Breathe> createState() => _BreatheState();
}

class _BreatheState extends State<_Breathe>
    with SingleTickerProviderStateMixin {
  late final _c = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 1600));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat(reverse: true);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: _c,
        child: widget.child,
        builder: (context, child) => Stack(
          alignment: Alignment.center,
          children: [
            Positioned(
              left: -Px.unit * 2 - 2,
              right: -Px.unit * 2 + 4,
              top: 6 - Px.unit * 2 - 2,
              bottom: 6 - Px.unit * 2 + 4,
              child: IgnorePointer(
                child: Container(
                  decoration: BoxDecoration(
                    border: Border.all(
                      color: Px.gold.withValues(alpha: 0.15 + 0.45 * _c.value),
                      width: Px.unit,
                    ),
                  ),
                ),
              ),
            ),
            child!,
          ],
        ),
      );
}

class _MenuButton extends StatelessWidget {
  final String label;
  final VoidCallback onTap;
  final bool filled;

  const _MenuButton({
    required this.label,
    required this.onTap,
    this.filled = false,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: SizedBox(
        width: 240,
        child: PxButton(
          onTap: () {
            HapticFeedback.lightImpact();
            onTap();
          },
          fill: filled ? Px.gold : Px.inkPanel.withValues(alpha: 0.88),
          border: filled ? Px.ink : Px.gold,
          child: Text(
            label,
            textAlign: TextAlign.center,
            style: Px.title(14, filled ? Px.ink : Px.vellum),
          ),
        ),
      ),
    );
  }
}
