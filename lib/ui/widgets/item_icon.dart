import 'package:flutter/material.dart';

import '../../data/items.dart';
import '../pixel.dart';

/// How rare a thing is, as a colour.
const rarityColor = {
  Rarity.common: Color(0xFF8C8791),
  Rarity.fine: Px.verdigris,
  Rarity.rare: Color(0xFF5B7FB8),
  Rarity.legendary: Px.gold,
};

/// The picture of one item on a small square of its rarity's colour. A
/// thing nobody has found yet is only a shape.
class ItemIcon extends StatelessWidget {
  final Item item;
  final double size;
  final bool known, framed;
  const ItemIcon(this.item,
      {super.key, this.size = 48, this.known = true, this.framed = true});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final picture = Image.asset(
      item.asset,
      width: size,
      height: size,
      fit: BoxFit.fill,
      filterQuality: FilterQuality.none,
      gaplessPlayback: true,
      excludeFromSemantics: true,
      color: known ? null : c.muted.withValues(alpha: 0.4),
      colorBlendMode: known ? null : BlendMode.srcIn,
      // A keepsake a scene made up on the spot has no picture of its own.
      errorBuilder: (_, __, ___) => SizedBox.square(
        dimension: size,
        child: Center(child: Text('?', style: Px.title(size / 2, c.muted))),
      ),
    );
    if (!framed) return picture;
    final color = rarityColor[item.rarity]!;
    return Container(
      padding: const EdgeInsets.all(3),
      decoration: BoxDecoration(
        color: known ? Color.lerp(c.page, color, 0.22) : c.page,
        border: Border.all(color: known ? color : c.muted, width: 2),
      ),
      child: picture,
    );
  }
}

/// The numbers of a thing, and how they differ from what is worn now: an
/// upgrade in green, a loss in red.
class ItemNumbers extends StatelessWidget {
  final Item item;
  final Item? against;
  const ItemNumbers(this.item, {super.key, this.against});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final other = against;
    final rows = [
      ('hit', item.hit, other?.hit ?? 0),
      ('damage', item.damage, other?.damage ?? 0),
      ('defence', item.defense, other?.defense ?? 0),
    ];
    const better = Color(0xFF3F8F62), worse = Color(0xFFB03A35);
    return Wrap(
      spacing: 10,
      children: [
        for (final (name, value, was) in rows)
          if (value != 0 || other != null && was != 0)
            Text.rich(TextSpan(children: [
              TextSpan(text: '+$value $name', style: Px.body(13, c.text)),
              if (other != null && value != was)
                TextSpan(
                    text: value > was
                        ? ' (${value - was} up)'
                        : ' (${was - value} down)',
                    style: Px.body(13, value > was ? better : worse,
                        weight: FontWeight.w700)),
            ])),
      ],
    );
  }
}
