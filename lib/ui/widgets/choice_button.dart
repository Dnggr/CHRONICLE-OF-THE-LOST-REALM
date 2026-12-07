import 'package:flutter/material.dart';

import '../pixel.dart';

/// One option in a pixel dialogue menu: a full-width box with a cursor,
/// the line the player is about to speak, and an optional preview of
/// what kind of moment it leads to.
///
/// Two states sit on top of the press animation so the interface visibly
/// agrees with the player about what they picked:
///   - [isChosen]: the tapped option stays pushed in and turns gold.
///   - [isDimmed]: every sibling fades back.
/// SceneScreen holds that state for a short beat (see GameController's
/// `minFeedback` delay) before collapsing the list into the recap line.
class ChoiceButton extends StatelessWidget {
  final String label;
  final String? preview;
  final VoidCallback? onTap;
  final bool isChosen;
  final bool isDimmed;

  /// A fight or a choice that can kill: the marker turns red and beats.
  final bool danger;

  /// Attribute rolled against, if this choice is a stat check.
  final String? check;

  /// The hero's chance of passing [check], 0-100, shown before choosing.
  final int? chance;

  const ChoiceButton({
    super.key,
    required this.label,
    this.preview,
    required this.onTap,
    this.isChosen = false,
    this.isDimmed = false,
    this.danger = false,
    this.check,
    this.chance,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final text = isChosen ? Px.ink : c.text;

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: AnimatedOpacity(
        opacity: isDimmed ? 0.4 : 1,
        duration: const Duration(milliseconds: 180),
        child: Semantics(
          selected: isChosen,
          child: PxButton(
            onTap: onTap,
            pressed: isChosen,
            fill: isChosen ? Px.gold : c.panel,
            border: c.text,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                danger && !isChosen
                    ? const _Beat()
                    : Text('> ',
                        style: Px.title(13, isChosen ? Px.ink : Px.oxblood)),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        label,
                        style: Px.body(15, text,
                            weight: FontWeight.w600, height: 1.35),
                      ),
                      if (check != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 4),
                          child: Row(
                            children: [
                              Container(
                                  width: 8,
                                  height: 8,
                                  color: isChosen ? Px.ink : Px.gold),
                              const SizedBox(width: 6),
                              Text(
                                'ROLL ${check!.substring(0, 3).toUpperCase()}'
                                '${chance == null ? '' : ' · $chance%'}',
                                style: Px.title(9, isChosen ? Px.ink : c.muted),
                              ),
                            ],
                          ),
                        ),
                      if (preview != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 3),
                          child: Text(
                            preview!,
                            style: Px.body(13, isChosen ? Px.ink : c.muted,
                                height: 1.3),
                          ),
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// The marker on a dangerous choice: a red block with a slow pulse.
class _Beat extends StatefulWidget {
  const _Beat();

  @override
  State<_Beat> createState() => _BeatState();
}

class _BeatState extends State<_Beat> with SingleTickerProviderStateMixin {
  late final _c = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 900));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.of(context).disableAnimations) {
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
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(right: 9, top: 4),
        child: AnimatedBuilder(
          animation: _c,
          builder: (context, _) => Container(
            width: 10,
            height: 10,
            color: Color.lerp(
                Px.oxblood, const Color(0xFFE0564A), _c.value > 0.5 ? 1 : 0),
          ),
        ),
      );
}
