import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../engine/audio.dart';
import 'page_themes.dart';
import 'pixel_icons.dart';

/// The whole pixel-art look lives here: one palette, two fonts, one
/// hard-edged box, one button. Screens compose these instead of each
/// hardcoding its own browns and ambers, which is also what finally lets
/// the dark-mode setting reach the reading screen.
class Px {
  static const ink = Color(0xFF1F1A24);
  static const inkPanel = Color(0xFF2E2733);
  static const vellum = Color(0xFFE8DCB8);
  static const vellumShade = Color(0xFFD3C59B);
  static const oxblood = Color(0xFF8C2F39);
  static const verdigris = Color(0xFF3F7D6E);
  static const gold = Color(0xFFC9A227);

  /// One pixel of the UI grid. Borders, notches and shadows are all
  /// multiples of this so edges line up like sprite art.
  static const unit = 3.0;

  /// The colours of the page the reader chose (page_themes.dart).
  static PageTheme of(BuildContext context) {
    final theme = Theme.of(context);
    return theme.extension<PageTheme>() ??
        PageTheme.byId(
            theme.brightness == Brightness.dark ? 'night' : 'parchment');
  }

  /// Headings and labels: Cinzel, carved-inscription capitals. Prose and
  /// everything else: Alegreya, a book face made for long reading. (The
  /// pixel fonts were hard to read; the user asked for a plain one.)
  /// Alegreya runs small for its size, so it is scaled up a little.
  static const _titleScale = 0.95;
  static const _bodyScale = 1.08;

  static TextStyle title(double size, Color color) => titleFace(
      fontSize: size, color: color, fontWeight: FontWeight.w600, height: 1.15);

  static TextStyle body(
    double size,
    Color color, {
    FontWeight weight = FontWeight.w400,
    double height = 1.5,
  }) =>
      bodyFace(
          fontSize: size, color: color, fontWeight: weight, height: height);

  static TextStyle titleFace({
    double? fontSize,
    Color? color,
    FontWeight? fontWeight,
    FontStyle? fontStyle,
    double? height,
    double? letterSpacing,
  }) =>
      GoogleFonts.cinzel(
        fontSize: fontSize == null ? null : fontSize * _titleScale,
        color: color,
        fontWeight: fontWeight,
        fontStyle: fontStyle,
        height: height,
        letterSpacing: letterSpacing ?? 0.4,
      );

  static TextStyle bodyFace({
    double? fontSize,
    Color? color,
    FontWeight? fontWeight,
    FontStyle? fontStyle,
    double? height,
    double? letterSpacing,
  }) =>
      GoogleFonts.alegreya(
        fontSize: fontSize == null ? null : fontSize * _bodyScale,
        color: color,
        fontWeight: fontWeight,
        fontStyle: fontStyle,
        height: height,
        letterSpacing: letterSpacing ?? 0.1,
      );

  static ThemeData theme(PageTheme look) {
    final PageTheme(:dark, :page, :panel, :text) = look;
    final base = ThemeData(
      useMaterial3: true,
      brightness: dark ? Brightness.dark : Brightness.light,
      colorScheme: ColorScheme.fromSeed(
        seedColor: gold,
        brightness: dark ? Brightness.dark : Brightness.light,
        surface: page,
        onSurface: text,
        primary: look.accent,
      ),
      scaffoldBackgroundColor: page,
      pageTransitionsTheme: PageTransitionsTheme(builders: {
        for (final p in TargetPlatform.values) p: const _PageTurn(),
      }),
    );
    final edge = Border.all(color: text, width: unit);
    const square = RoundedRectangleBorder();
    return base.copyWith(
      extensions: [look],
      hintColor: look.muted,
      // The app bar's back arrow is drawn in pixels like everything else.
      actionIconTheme: ActionIconThemeData(
        backButtonIconBuilder: (_) =>
            PxIcon(PxGlyph.back, size: 18, color: text),
      ),
      textTheme: GoogleFonts.alegreyaTextTheme(base.textTheme),
      appBarTheme: AppBarTheme(
        backgroundColor: panel,
        foregroundColor: text,
        elevation: 0,
        scrolledUnderElevation: 0,
        titleTextStyle: title(16, text),
        shape: Border(bottom: BorderSide(color: text, width: unit)),
      ),
      cardTheme: CardThemeData(
        color: panel,
        elevation: 0,
        shape: Border.all(color: text, width: 2),
      ),
      dialogTheme: DialogThemeData(backgroundColor: page, shape: edge),
      dividerTheme: DividerThemeData(color: text.withValues(alpha: 0.25)),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(shape: square, elevation: 0),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(shape: square),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(shape: square),
      ),
    );
  }
}

/// How one page covers another: it comes up a little and fades in. The
/// page below stays as it is, so nothing has to be drawn twice at two
/// sizes, which is what made the usual zoom stutter on a slow phone.
class _PageTurn extends PageTransitionsBuilder {
  const _PageTurn();

  @override
  Duration get transitionDuration => const Duration(milliseconds: 240);

  @override
  Widget buildTransitions<T>(
      PageRoute<T> route,
      BuildContext context,
      Animation<double> animation,
      Animation<double> secondaryAnimation,
      Widget child) {
    final t = CurvedAnimation(
        parent: animation,
        curve: Curves.easeOutCubic,
        reverseCurve: Curves.easeInCubic);
    return FadeTransition(
      opacity: t,
      child: SlideTransition(
        position:
            Tween(begin: const Offset(0, 0.035), end: Offset.zero).animate(t),
        child: child,
      ),
    );
  }
}

/// A hard-edged panel with one-pixel notched corners and a solid offset
/// shadow: no blur, no radius, no anti-aliasing.
class PxBox extends StatelessWidget {
  final Widget child;
  final Color fill;
  final Color border;
  final EdgeInsets padding;

  /// Shadow offset in logical pixels; 0 draws the box flat.
  final double shadow;

  const PxBox({
    super.key,
    required this.child,
    required this.fill,
    required this.border,
    this.padding = const EdgeInsets.all(12),
    this.shadow = 0,
  });

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      painter: _PxPainter(fill, border, shadow),
      child: Padding(
        padding: padding + EdgeInsets.only(right: shadow, bottom: shadow),
        child: child,
      ),
    );
  }
}

class _PxPainter extends CustomPainter {
  final Color fill;
  final Color border;
  final double shadow;

  _PxPainter(this.fill, this.border, this.shadow);

  @override
  void paint(Canvas canvas, Size size) {
    const u = Px.unit;
    final paint = Paint()..isAntiAlias = false;
    final body = Offset.zero & Size(size.width - shadow, size.height - shadow);

    // A rectangle with its four corner pixels knocked out.
    void notched(Rect r, Color color) {
      paint.color = color;
      canvas.drawRect(
          Rect.fromLTRB(r.left + u, r.top, r.right - u, r.bottom), paint);
      canvas.drawRect(
          Rect.fromLTRB(r.left, r.top + u, r.right, r.bottom - u), paint);
    }

    if (shadow > 0) {
      notched(body.shift(Offset(shadow, shadow)),
          Colors.black.withValues(alpha: 0.35));
    }
    notched(body, border);
    notched(body.deflate(u), fill);
  }

  @override
  bool shouldRepaint(_PxPainter old) =>
      old.fill != fill || old.border != border || old.shadow != shadow;
}

/// A [PxBox] that sinks into its own shadow while pressed, the way a
/// sprite button does. [pressed] holds it down from outside (used to keep
/// the chosen dialogue option visibly pushed in).
class PxButton extends StatefulWidget {
  final Widget child;
  final VoidCallback? onTap;
  final Color fill;
  final Color border;
  final EdgeInsets padding;
  final bool pressed;

  const PxButton({
    super.key,
    required this.child,
    required this.onTap,
    required this.fill,
    required this.border,
    this.padding = const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
    this.pressed = false,
  });

  @override
  State<PxButton> createState() => _PxButtonState();
}

class _PxButtonState extends State<PxButton> {
  bool _down = false;

  @override
  Widget build(BuildContext context) {
    final down = _down || widget.pressed;
    return Semantics(
      button: true,
      enabled: widget.onTap != null,
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: widget.onTap,
        onTapDown: (_) {
          setState(() => _down = true);
          if (widget.onTap != null) Audio.play(Sfx.tap);
        },
        onTapUp: (_) => setState(() => _down = false),
        onTapCancel: () => setState(() => _down = false),
        // Down at once, so the thumb feels it, and back up on a spring.
        // Same outer size throughout: pressing never shifts the layout.
        child: TweenAnimationBuilder<double>(
          tween: Tween(end: down ? 1 : 0),
          duration: Duration(milliseconds: down ? 45 : 170),
          curve: down ? Curves.easeOut : Curves.easeOutBack,
          child: widget.child,
          builder: (context, t, child) {
            final in_ = Px.unit * t.clamp(0.0, 1.0);
            return Padding(
              padding: EdgeInsets.only(left: in_, top: in_),
              child: PxBox(
                fill: widget.fill,
                border: widget.border,
                padding: widget.padding,
                shadow: Px.unit - in_,
                child: child!,
              ),
            );
          },
        ),
      ),
    );
  }
}
