import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/items.dart';
import '../../data/weapons.dart';
import '../../engine/game_controller.dart';
import '../pixel.dart';
import '../sprites.dart';
import '../widgets/hero_stand.dart';

const _rarityColor = {
  Rarity.common: Color(0xFF8C8791),
  Rarity.fine: Px.verdigris,
  Rarity.rare: Color(0xFF5B6C8C),
  Rarity.legendary: Px.gold,
};

const _icons = {
  ItemSlot.weapon: Sprite([
    '.....kkk',
    '....kCCk',
    '...kCCCk',
    'kk.kCCk.',
    '.kkCCk..',
    '..kkk...',
    '.kokkk..',
    'kok..k..',
  ]),
  ItemSlot.armor: Sprite([
    'kk....kk',
    'kCkkkkCk',
    'kCCCCCCk',
    '.kCCCCk.',
    '.kCwCCk.',
    '.kCCCCk.',
    '.kCCCCk.',
    '..kkkk..',
  ]),
  ItemSlot.artifact: Sprite([
    '...kk...',
    '..kCCk..',
    '.kCwCCk.',
    '.kCCCCk.',
    '..kCCk..',
    '.kykkyk.',
    '.ky..yk.',
    '..kkkk..',
  ]),
  ItemSlot.keepsake: Sprite([
    '........',
    'kkkkkkkk',
    'kCkvvkCk',
    'kvCkkCvk',
    'kvvCCvvk',
    'kvvvvvvk',
    'kkkkkkkk',
    '........',
  ]),
};

const _slotNames = {
  ItemSlot.weapon: 'Weapon',
  ItemSlot.armor: 'Armour',
  ItemSlot.artifact: 'Off-hand',
};

/// What the hero wears and carries, and everything any hero has found.
class PackScreen extends StatelessWidget {
  const PackScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<GameController>();
    final hero = controller.character!;
    final c = Px.of(context);
    final found = controller.world.collected;
    final carried = hero.inventory.toSet().map(Items.byName).toList()
      ..sort((a, b) => b.rarity.index.compareTo(a.rarity.index));
    final total = [
      ('to hit', hero.gear((i) => i.hit)),
      ('damage', hero.gear((i) => i.damage)),
      ('defence', hero.gear((i) => i.defense)),
    ].where((b) => b.$2 != 0).map((b) => '+${b.$2} ${b.$1}').join(', ');

    Widget heading(String text) => Padding(
          padding: const EdgeInsets.only(top: 22, bottom: 8),
          child: Text(text, style: Px.title(15, c.text)),
        );

    return Scaffold(
      appBar: AppBar(title: const Text('Pack')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
        children: [
          const SizedBox(height: 6),
          PxBox(
            fill: Px.ink,
            border: c.text,
            padding: const EdgeInsets.all(Px.unit),
            child: HeroStand(hero: hero),
          ),
          heading('Wearing'),
          for (final slot in _slotNames.keys)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 3),
              child: Row(
                children: [
                  SizedBox(
                    width: 84,
                    child:
                        Text(_slotNames[slot]!, style: Px.title(11, c.muted)),
                  ),
                  Expanded(
                    child: Text(
                      hero.equipped[slot.name] ?? 'Nothing',
                      style: Px.body(15, c.text),
                    ),
                  ),
                ],
              ),
            ),
          const SizedBox(height: 6),
          Text(
            total.isEmpty
                ? 'Nothing you wear helps in a fight.'
                : 'In a fight: $total.',
            style: Px.body(14, c.muted),
          ),
          heading('Carrying'),
          if (carried.isEmpty)
            Text('Nothing but the road.', style: Px.body(15, c.muted)),
          for (final item in carried)
            _ItemCard(
              item: item,
              worn: hero.equipped[item.slot.name] == item.name,
              count: hero.inventory.where((i) => i == item.name).length,
              action: item.name == Items.salve
                  ? (hero.healthCurrent < hero.healthMax ? 'Use' : null)
                  : null,
              onTap: item.name == Items.salve
                  ? (hero.healthCurrent < hero.healthMax
                      ? controller.useSalve
                      : null)
                  : item.slot == ItemSlot.keepsake
                      ? null
                      : () => controller.equip(item.name),
            ),
          heading('Collection'),
          Text(
            'Found ${Items.all.where((i) => found.contains(i.name)).length} '
            'of ${Items.all.length}, across every life.',
            style: Px.body(14, c.muted),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final item in Items.all)
                Tooltip(
                  message:
                      found.contains(item.name) ? item.name : 'Not found yet',
                  triggerMode: TooltipTriggerMode.tap,
                  child: PxBox(
                    fill: found.contains(item.name) ? c.panel : c.page,
                    border: found.contains(item.name)
                        ? _rarityColor[item.rarity]!
                        : c.muted,
                    padding: const EdgeInsets.all(6),
                    child: _Icon(item, known: found.contains(item.name)),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _Icon extends StatelessWidget {
  final Item item;
  final bool known;
  const _Icon(this.item, {this.known = true});

  @override
  Widget build(BuildContext context) => SpriteView(
        _icons[item.slot]!.recolor({'C': _rarityColor[item.rarity]!}),
        pixel: 3,
        flash: known ? null : Px.of(context).muted.withValues(alpha: 0.35),
      );
}

class _ItemCard extends StatelessWidget {
  final Item item;
  final bool worn;
  final int count;

  /// What a tap does, when it is not wearing the thing.
  final String? action;
  final VoidCallback? onTap;
  const _ItemCard({
    required this.item,
    required this.worn,
    this.count = 1,
    this.action,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final color = _rarityColor[item.rarity]!;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: GestureDetector(
        onTap: onTap,
        child: PxBox(
          fill: c.panel,
          border: worn ? color : c.text,
          padding: const EdgeInsets.all(10),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: const EdgeInsets.only(top: 2, right: 10),
                child: _Icon(item),
              ),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(count > 1 ? '${item.name} ×$count' : item.name,
                        style: Px.body(16, c.text, weight: FontWeight.w600)),
                    const SizedBox(height: 3),
                    Row(
                      children: [
                        Container(
                          color: color,
                          padding: const EdgeInsets.symmetric(
                              horizontal: 5, vertical: 1),
                          child: Text(item.rarity.name,
                              style: Px.title(9, Px.ink)),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(item.bonus, style: Px.body(13, c.text)),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(item.lore, style: Px.body(13, c.muted, height: 1.35)),
                    if (item.slot == ItemSlot.weapon)
                      Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: Text(Hold.of(item.name).trait,
                            style: Px.body(13, c.text, height: 1.35)),
                      ),
                  ],
                ),
              ),
              if (onTap != null)
                Padding(
                  padding: const EdgeInsets.only(left: 8),
                  child: Text(
                    action ?? (worn ? 'Worn' : 'Wear'),
                    style: Px.title(10, worn ? c.muted : c.text),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
