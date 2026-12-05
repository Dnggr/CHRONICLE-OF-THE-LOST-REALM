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

  const ChoiceButton({
    super.key,
    required this.label,
    this.preview,
    required this.onTap,
    this.isChosen = false,
    this.isDimmed = false,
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
                Text('> ', style: Px.title(13, isChosen ? Px.ink : Px.oxblood)),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        label,
                        style: Px.body(15, text,
                            weight: FontWeight.w600, height: 1.35),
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
