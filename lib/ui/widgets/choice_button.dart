import 'package:flutter/material.dart';

import '../pixel.dart';
import '../pixel_icons.dart';

/// What a choice asks of the hero, told by the icon at its head so a page
/// of options can be read at a glance.
enum ChoiceKind {
  act(PxGlyph.forward, null),
  speak(PxGlyph.speech, null),
  roll(PxGlyph.die, 'A roll of the dice'),
  pay(PxGlyph.coin, 'Costs silver'),
  fight(PxGlyph.sword, 'A fight'),
  deadly(PxGlyph.skull, 'This can end your life'),
  locked(PxGlyph.lock, 'Out of reach');

  final PxGlyph glyph;

  /// Read out for a screen reader.
  final String? spoken;
  const ChoiceKind(this.glyph, this.spoken);

  bool get danger => this == fight || this == deadly;
}

/// The words of a choice without their stage directions: "(Wisdom check)"
/// and "(-15 Silver)" are shown as tags, so the label is only the thing
/// the hero does or says.
({String text, int? silver}) readLabel(String label) {
  final tail = _tail.firstMatch(label);
  if (tail == null) return (text: label, silver: null);
  final silver = _silver.firstMatch(tail.group(1)!);
  return (
    text: label.replaceFirst(_tail, '').trimRight() + (tail.group(2) ?? ''),
    silver: silver == null ? null : int.parse(silver.group(1)!),
  );
}

final _tail =
    RegExp(r'\s*\(([^()]*(?:check|silver))\)("?)\s*$', caseSensitive: false);
final _silver = RegExp(r'([+-]\d+)\s*silver', caseSensitive: false);

/// How good a chance is, in a word.
String oddsWord(int chance) => chance >= 80
    ? 'likely'
    : chance >= 55
        ? 'fair odds'
        : chance >= 35
            ? 'risky'
            : 'a long shot';

/// One option: an icon for the kind of thing it is, what the hero does or
/// says, a line on where it leads, and tags for what it costs or risks.
///
///   - [isChosen]: the tapped option stays pushed in and turns gold.
///   - [isDimmed]: every sibling fades back.
///   - [quiet]: the only way on. It is a page to turn, not a decision, so
///     it is drawn slim and does not pretend otherwise.
/// SceneScreen holds the first two for a short beat (see GameController's
/// `minFeedback` delay) before collapsing the list into the recap line.
class ChoiceButton extends StatelessWidget {
  final String label;
  final String? preview;
  final VoidCallback? onTap;
  final bool isChosen;
  final bool isDimmed;
  final bool quiet;
  final ChoiceKind kind;

  /// Attribute rolled against, if this choice is a stat check.
  final String? check;

  /// The hero's chance of passing [check], 0-100, shown before choosing.
  final int? chance;

  /// A price known beforehand, or silver earned. Negative is a cost.
  final int? silver;

  /// Set on a choice the hero cannot pay for: what they would need.
  final int? needs;

  const ChoiceButton({
    super.key,
    required this.label,
    this.preview,
    required this.onTap,
    this.isChosen = false,
    this.isDimmed = false,
    this.quiet = false,
    this.kind = ChoiceKind.act,
    this.check,
    this.chance,
    this.silver,
    this.needs,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final locked = kind == ChoiceKind.locked;
    final text = isChosen
        ? Px.ink
        : locked
            ? c.muted
            : c.text;
    final small = isChosen ? Px.ink : c.muted;
    // Red for blood, gold for silver and dice, the page's own accent for
    // everything else.
    final mark = locked
        ? c.muted
        : kind.danger
            ? Px.oxblood
            : c.accent;

    final tags = <Widget>[
      if (kind == ChoiceKind.fight)
        _Tag('Fight', isChosen ? Px.ink : _bad(c.dark)),
      if (kind == ChoiceKind.deadly)
        _Tag('Deadly', isChosen ? Px.ink : _bad(c.dark)),
      if (check != null)
        _Tag(
          '${check![0].toUpperCase()}${check!.substring(1)}'
          '${chance == null ? '' : ' $chance%, ${oddsWord(chance!)}'}',
          small,
        ),
      if (silver != null && needs == null)
        _Tag('${silver! < 0 ? '\u2212' : '+'}${silver!.abs()} silver', small),
      if (needs != null) _Tag('You need $needs silver', small),
    ];

    final words = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: Px.body(quiet ? 15 : 16, text,
              weight: FontWeight.w600, height: 1.3),
        ),
        if (preview != null)
          Padding(
            padding: const EdgeInsets.only(top: 3),
            child: Text(preview!, style: Px.body(13.5, small, height: 1.3)),
          ),
        if (tags.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Wrap(spacing: 6, runSpacing: 5, children: tags),
          ),
      ],
    );

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: AnimatedOpacity(
        opacity: isDimmed ? 0.4 : 1,
        duration: const Duration(milliseconds: 180),
        child: Semantics(
          selected: isChosen,
          hint: kind.spoken,
          child: ConstrainedBox(
            // Never smaller than a thumb.
            constraints: const BoxConstraints(minHeight: 48),
            child: PxButton(
              onTap: onTap,
              pressed: isChosen || locked,
              fill: isChosen
                  ? Px.gold
                  : quiet || locked
                      ? c.page
                      : c.panel,
              border: isChosen
                  ? Px.ink
                  : locked
                      ? c.muted.withValues(alpha: 0.5)
                      : kind.danger
                          ? Px.oxblood
                          : c.text,
              padding: EdgeInsets.symmetric(
                  horizontal: 11, vertical: quiet ? 9 : 12),
              child: Row(
                crossAxisAlignment: quiet && preview == null
                    ? CrossAxisAlignment.center
                    : CrossAxisAlignment.start,
                children: [
                  if (quiet)
                    PxIcon(kind.glyph,
                        size: 14, color: isChosen ? Px.ink : mark)
                  else
                    _Tile(
                      glyph: kind.glyph,
                      colour: isChosen ? Px.ink : mark,
                      beats: kind.danger && !isChosen,
                    ),
                  const SizedBox(width: 11),
                  Expanded(child: words),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  static Color _bad(bool dark) => dark ? const Color(0xFFF08A7E) : Px.oxblood;
}

/// A small outlined word.
class _Tag extends StatelessWidget {
  final String text;
  final Color colour;
  const _Tag(this.text, this.colour);

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
        decoration: BoxDecoration(
          border: Border.all(color: colour.withValues(alpha: 0.6), width: 1.5),
        ),
        child: Text(text,
            style: Px.body(12.5, colour, weight: FontWeight.w600, height: 1.2)),
      );
}

/// The icon at the head of a choice, on a block of its own colour. A
/// dangerous one has a slow pulse.
class _Tile extends StatefulWidget {
  final PxGlyph glyph;
  final Color colour;
  final bool beats;
  const _Tile({required this.glyph, required this.colour, required this.beats});

  @override
  State<_Tile> createState() => _TileState();
}

class _TileState extends State<_Tile> with SingleTickerProviderStateMixin {
  late final _c = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 900));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _run();
  }

  @override
  void didUpdateWidget(_Tile old) {
    super.didUpdateWidget(old);
    _run();
  }

  void _run() {
    if (!widget.beats || MediaQuery.of(context).disableAnimations) {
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
        builder: (context, _) {
          final fill = widget.beats && _c.value > 0.5
              ? const Color(0xFFB8414B)
              : widget.colour;
          return Container(
            width: 26,
            height: 26,
            alignment: Alignment.center,
            color: fill,
            child: PxIcon(widget.glyph,
                size: 15,
                color: fill.computeLuminance() > 0.35 ? Px.ink : Colors.white),
          );
        },
      );
}
