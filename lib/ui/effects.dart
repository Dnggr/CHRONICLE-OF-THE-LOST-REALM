import 'dart:math';

import 'package:flutter/material.dart';

import 'pictures.dart';
import 'pixel.dart';

/// Motion and atmosphere shared by every screen. Everything here is
/// decoration: it ignores touches, stays behind or above the content
/// without moving it, and stands still when the device asks for
/// reduced motion.

bool motionOff(BuildContext context) =>
    MediaQuery.of(context).disableAnimations;

/// Slow square motes drifting over a whole screen: dust in a quiet room,
/// embers near fire, ash, snow or rain. Drawn on the pixel grid so it
/// belongs to the art.
class AmbientLayer extends StatefulWidget {
  final Weather weather;

  /// 0..1. The reading screen keeps this low so prose stays readable.
  final double strength;
  const AmbientLayer({
    super.key,
    this.weather = Weather.none,
    this.strength = 0.5,
  });

  @override
  State<AmbientLayer> createState() => _AmbientLayerState();
}

class _AmbientLayerState extends State<AmbientLayer>
    with SingleTickerProviderStateMixin {
  late final _clock =
      AnimationController(vsync: this, duration: const Duration(seconds: 24));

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
    if (motionOff(context)) return const SizedBox.shrink();
    return IgnorePointer(
      child: RepaintBoundary(
        child: AnimatedSwitcher(
          duration: const Duration(milliseconds: 1200),
          child: AnimatedBuilder(
            key: ValueKey(widget.weather),
            animation: _clock,
            builder: (context, _) => CustomPaint(
              size: Size.infinite,
              painter: _MotePainter(
                widget.weather,
                _clock.value,
                widget.strength,
                Theme.of(context).brightness == Brightness.dark,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _MotePainter extends CustomPainter {
  final Weather weather;
  final double t;
  final double strength;
  final bool dark;
  _MotePainter(this.weather, this.t, this.strength, this.dark);

  @override
  void paint(Canvas canvas, Size size) {
    const px = Px.unit;
    final paint = Paint()..isAntiAlias = false;
    final r = Random(7);
    final w = size.width, h = size.height;
    void dot(double x, double y, double s, Color c, double alpha) {
      paint.color = c.withValues(alpha: (alpha * strength).clamp(0.0, 1.0));
      // Snap to the pixel grid so motes step rather than slide.
      canvas.drawRect(
        Rect.fromLTWH((x / px).floor() * px, (y / px).floor() * px, s, s),
        paint,
      );
    }

    // A loop of [t] must return every mote to where it started, so each
    // travels a whole number of screens.
    switch (weather) {
      case Weather.none:
        final c = dark ? Px.vellum : Px.ink;
        for (var i = 0; i < 26; i++) {
          final x0 = r.nextDouble() * w, y0 = r.nextDouble() * h;
          final phase = r.nextDouble() * 2 * pi;
          final x = (x0 + sin(t * 2 * pi + phase) * 14) % w;
          final y = (y0 - t * h * (1 + i % 2)) % h;
          final twinkle = 0.5 + 0.5 * sin(t * 2 * pi * 6 + phase);
          dot(x, y, px, c, 0.10 + 0.14 * twinkle);
        }
      case Weather.embers:
        for (var i = 0; i < 34; i++) {
          final x0 = r.nextDouble() * w, y0 = r.nextDouble() * h;
          final phase = r.nextDouble() * 2 * pi;
          final x = (x0 + sin(t * 2 * pi * 3 + phase) * 18) % w;
          final y = (y0 - t * h * (3 + i % 3)) % h;
          final glow = 0.5 + 0.5 * sin(t * 2 * pi * 9 + phase);
          dot(x, y, i % 5 == 0 ? px * 2 : px,
              i.isEven ? const Color(0xFFE07B2E) : Px.gold, 0.25 + 0.5 * glow);
        }
      case Weather.ash:
        for (var i = 0; i < 40; i++) {
          final x0 = r.nextDouble() * w, y0 = r.nextDouble() * h;
          final phase = r.nextDouble() * 2 * pi;
          final x = (x0 + t * w + sin(t * 2 * pi * 2 + phase) * 10) % w;
          final y = (y0 + t * h * (1 + i % 2)) % h;
          dot(x, y, px, const Color(0xFF8C8791), 0.45);
        }
      case Weather.snow:
        for (var i = 0; i < 46; i++) {
          final x0 = r.nextDouble() * w, y0 = r.nextDouble() * h;
          final phase = r.nextDouble() * 2 * pi;
          final x = (x0 + sin(t * 2 * pi * 2 + phase) * 12) % w;
          final y = (y0 + t * h * (2 + i % 3)) % h;
          dot(x, y, i % 4 == 0 ? px * 2 : px,
              dark ? Px.vellum : const Color(0xFF8C8791), 0.55);
        }
      case Weather.rain:
        final c = dark ? const Color(0xFFC2BEC6) : const Color(0xFF5B6C8C);
        for (var i = 0; i < 60; i++) {
          final x0 = r.nextDouble() * (w + 80), y0 = r.nextDouble() * h;
          final y = (y0 + t * h * (10 + i % 4)) % h;
          paint.color = c.withValues(alpha: (0.30 * strength).clamp(0.0, 1.0));
          canvas.drawRect(
            Rect.fromLTWH(((x0 - y * 0.2) / px).floor() * px,
                (y / px).floor() * px, px, px * 4),
            paint,
          );
        }
    }
  }

  @override
  bool shouldRepaint(_MotePainter old) =>
      old.t != t || old.weather != weather || old.dark != dark;
}

/// Reacts to a number changing (the hero's health): a drop shakes the
/// child and washes the screen red from the edges, a rise washes it
/// green. While [danger] is true the red edge stays and beats slowly,
/// like a pulse.
class Impact extends StatefulWidget {
  final int value;
  final bool danger;
  final Widget child;
  const Impact({
    super.key,
    required this.value,
    required this.child,
    this.danger = false,
  });

  @override
  State<Impact> createState() => _ImpactState();
}

class _ImpactState extends State<Impact> with TickerProviderStateMixin {
  late final _hit = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 520), value: 1);
  late final _pulse = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 1100));
  int _delta = 0;

  @override
  void didUpdateWidget(Impact old) {
    super.didUpdateWidget(old);
    if (widget.value != old.value && !motionOff(context)) {
      _delta = widget.value - old.value;
      _hit.forward(from: 0);
    }
    _syncPulse();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _syncPulse();
  }

  void _syncPulse() {
    final on = widget.danger && !motionOff(context);
    if (on && !_pulse.isAnimating) {
      _pulse.repeat(reverse: true);
    } else if (!on && _pulse.isAnimating) {
      _pulse.stop();
      _pulse.value = 0;
    }
  }

  @override
  void dispose() {
    _hit.dispose();
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: Listenable.merge([_hit, _pulse]),
      child: widget.child,
      builder: (context, child) {
        final t = _hit.value;
        final live = t < 1;
        final hurt = _delta < 0;
        // Bigger wounds shake harder, up to a point.
        final force = hurt ? min(10.0, 3 + _delta.abs() / 4) : 0.0;
        final shake = live && hurt ? sin(t * pi * 9) * force * (1 - t) : 0.0;
        final wash = live ? (1 - t) * (hurt ? 0.55 : 0.35) : 0.0;
        final beat = widget.danger ? 0.07 + 0.13 * _pulse.value : 0.0;
        final edge = max(wash, beat);
        return Stack(
          fit: StackFit.passthrough,
          children: [
            Transform.translate(offset: Offset(shake, 0), child: child),
            if (edge > 0)
              Positioned.fill(
                child: IgnorePointer(
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      gradient: RadialGradient(
                        radius: 1.05,
                        colors: [
                          Colors.transparent,
                          Colors.transparent,
                          (live && !hurt ? Px.verdigris : Px.oxblood)
                              .withValues(alpha: edge),
                        ],
                        stops: const [0, 0.7, 1],
                      ),
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }
}

/// Fades, rises and (optionally) overshoots into place once, after
/// [delay]. For anything that should arrive rather than appear.
class PopIn extends StatefulWidget {
  final Widget child;
  final Duration delay;
  final Duration duration;

  /// Start this far below (logical pixels) and this much smaller.
  final double rise;
  final double from;
  final bool bounce;
  const PopIn({
    super.key,
    required this.child,
    this.delay = Duration.zero,
    this.duration = const Duration(milliseconds: 320),
    this.rise = 10,
    this.from = 1,
    this.bounce = false,
  });

  @override
  State<PopIn> createState() => _PopInState();
}

class _PopInState extends State<PopIn> with SingleTickerProviderStateMixin {
  late final _c = AnimationController(vsync: this, duration: widget.duration);

  @override
  void initState() {
    super.initState();
    Future<void>.delayed(widget.delay, () {
      if (mounted) _c.forward();
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) _c.value = 1;
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _c,
      child: widget.child,
      builder: (context, child) {
        final fade = Curves.easeOut.transform(_c.value);
        final move = (widget.bounce ? Curves.easeOutBack : Curves.easeOutCubic)
            .transform(_c.value);
        return Opacity(
          opacity: fade.clamp(0.0, 1.0),
          child: Transform.translate(
            offset: Offset(0, (1 - move) * widget.rise),
            child: Transform.scale(
              scale: widget.from + (1 - widget.from) * move,
              child: child,
            ),
          ),
        );
      },
    );
  }
}

/// A band of light that crosses its child every few seconds, in hard
/// pixel steps. For the title and for anything legendary.
class Glint extends StatefulWidget {
  final Widget child;
  final Duration every;
  const Glint({
    super.key,
    required this.child,
    this.every = const Duration(milliseconds: 3600),
  });

  @override
  State<Glint> createState() => _GlintState();
}

class _GlintState extends State<Glint> with SingleTickerProviderStateMixin {
  late final _c = AnimationController(vsync: this, duration: widget.every);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _c,
      child: widget.child,
      builder: (context, child) {
        // The band crosses in the first third of the loop, then rests.
        // Always the same widgets: swapping the mask in and out would
        // rebuild the child and replay anything animating inside it.
        final sweep = (_c.value * 3).clamp(0.0, 1.0);
        final at = sweep >= 1 ? -1.0 : (sweep * 12).floor() / 12 * 1.6 - 0.3;
        return ShaderMask(
          blendMode: BlendMode.srcATop,
          shaderCallback: (rect) => LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              Colors.transparent,
              sweep >= 1 ? Colors.transparent : const Color(0xCCFFF6D6),
              Colors.transparent,
            ],
            stops: [
              (at - 0.08).clamp(0.0, 1.0),
              at.clamp(0.0, 1.0),
              (at + 0.08).clamp(0.0, 1.0),
            ],
          ).createShader(rect),
          child: child,
        );
      },
    );
  }
}

/// Square sparks thrown from a point, for a blow landing. [t] runs 0..1.
class SparkPainter extends CustomPainter {
  final double t;
  final Offset origin;
  final Color color;
  final int count;
  final int seed;
  final double reach;
  SparkPainter({
    required this.t,
    required this.origin,
    required this.color,
    this.count = 12,
    this.seed = 1,
    this.reach = 46,
  });

  @override
  void paint(Canvas canvas, Size size) {
    if (t <= 0 || t >= 1) return;
    final paint = Paint()..isAntiAlias = false;
    final r = Random(seed);
    const px = 4.0;
    for (var i = 0; i < count; i++) {
      final angle = r.nextDouble() * 2 * pi;
      final speed = 0.4 + r.nextDouble() * 0.6;
      final d = Curves.easeOut.transform(t) * reach * speed;
      final x = origin.dx + cos(angle) * d;
      // Sparks fall as they fly.
      final y = origin.dy + sin(angle) * d + t * t * 26;
      paint.color = (i % 3 == 0 ? Px.vellum : color).withValues(alpha: 1 - t);
      canvas.drawRect(
        Rect.fromLTWH((x / px).floor() * px, (y / px).floor() * px, px, px),
        paint,
      );
    }
  }

  @override
  bool shouldRepaint(SparkPainter old) => old.t != t || old.seed != seed;
}

/// A curved cut drawn in blocks, sweeping in the direction of the blow.
class SlashPainter extends CustomPainter {
  final double t;
  final Offset center;
  final bool leftward;
  final Color color;
  SlashPainter({
    required this.t,
    required this.center,
    required this.leftward,
    required this.color,
  });

  @override
  void paint(Canvas canvas, Size size) {
    if (t <= 0 || t >= 1) return;
    final paint = Paint()..isAntiAlias = false;
    const px = 4.0;
    const steps = 14;
    // The arc is drawn up to a moving head and fades from its tail.
    final head = (t * 1.6).clamp(0.0, 1.0);
    final tail = ((t - 0.35) * 1.6).clamp(0.0, 1.0);
    for (var i = 0; i < steps; i++) {
      final f = i / (steps - 1);
      if (f > head || f < tail) continue;
      final angle = -pi * 0.75 + f * pi * 0.9;
      final dir = leftward ? -1.0 : 1.0;
      final x = center.dx + cos(angle) * 30 * dir;
      final y = center.dy + sin(angle) * 34 + 10;
      paint.color = color.withValues(alpha: (1 - t) * 0.95);
      final thick = (f > 0.25 && f < 0.8) ? 2 * px : px;
      canvas.drawRect(
        Rect.fromLTWH((x / px).floor() * px, (y / px).floor() * px, thick, px),
        paint,
      );
    }
  }

  @override
  bool shouldRepaint(SlashPainter old) => old.t != t;
}
