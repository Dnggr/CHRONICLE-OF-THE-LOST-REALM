import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/items.dart';
import '../../data/weapons.dart';
import '../../engine/game_controller.dart';
import '../pixel.dart';
import '../widgets/hero_stand.dart';
import '../widgets/item_icon.dart';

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
      ..sort((a, b) {
        final slot = a.slot.index.compareTo(b.slot.index);
        return slot != 0 ? slot : b.rarity.index.compareTo(a.rarity.index);
      });
    final total = [
      ('to hit', hero.gear((i) => i.hit)),
      ('damage', hero.gear((i) => i.damage)),
      ('defence', hero.gear((i) => i.defense)),
    ].where((b) => b.$2 != 0).map((b) => '+${b.$2} ${b.$1}').join(', ');

    Widget heading(String text) => Padding(
          padding: const EdgeInsets.only(top: 22, bottom: 8),
          child: Text(text, style: Px.title(15, c.text)),
        );

    List<Widget> cards(String title, bool Function(Item) which) {
      final items = carried.where(which).toList();
      return [
        if (items.isNotEmpty) heading(title),
        for (final item in items)
          ItemCard(
            item: hero.owned(item.name),
            worn: hero.equipped[item.slot.name] == item.name,
            against: switch (hero.equipped[item.slot.name]) {
              final worn? when worn != item.name => hero.owned(worn),
              _ => null,
            },
            count: hero.carries(item.name),
            work: hero.worked[item.name] ?? 0,
            action: item.isGear
                ? (hero.equipped[item.slot.name] == item.name ? 'Worn' : 'Wear')
                : controller.canUse(item.name)
                    ? 'Use'
                    : null,
            onTap: item.isGear
                ? () => controller.equip(item.name)
                : controller.canUse(item.name)
                    ? () => controller.useSupply(item.name)
                    : null,
          ),
      ];
    }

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
            _Worn(
              slot: _slotNames[slot]!,
              item: switch (hero.equipped[slot.name]) {
                final name? => hero.owned(name),
                _ => null,
              },
              work: hero.worked[hero.equipped[slot.name]] ?? 0,
            ),
          const SizedBox(height: 6),
          Text(
            total.isEmpty
                ? 'Nothing you wear helps in a fight.'
                : 'In a fight: $total. Health ${hero.healthCurrent} of ${hero.healthMax}.',
            style: Px.body(14, c.muted),
          ),
          if (carried.isEmpty) ...[
            heading('Carrying'),
            Text('Nothing but the road.', style: Px.body(15, c.muted)),
          ],
          ...cards('Satchel', (i) => i.slot == ItemSlot.supply),
          ...cards('Gear', (i) => i.isGear),
          ...cards('Kept', (i) => i.slot == ItemSlot.keepsake),
          heading('Collection'),
          Text(
            'Found ${Items.all.where((i) => found.contains(i.name)).length} '
            'of ${Items.all.length}, across every life.',
            style: Px.body(14, c.muted),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final item in Items.all)
                Tooltip(
                  message:
                      found.contains(item.name) ? item.name : 'Not found yet',
                  triggerMode: TooltipTriggerMode.tap,
                  child: ItemIcon(item,
                      size: 36, known: found.contains(item.name)),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

/// One slot of what is worn: the thing, its numbers, and what it does.
class _Worn extends StatelessWidget {
  final String slot;
  final Item? item;
  final int work;
  const _Worn({required this.slot, required this.item, required this.work});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final item = this.item;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (item == null)
            Container(
              width: 58,
              height: 58,
              decoration:
                  BoxDecoration(border: Border.all(color: c.muted, width: 2)),
            )
          else
            ItemIcon(item),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(slot, style: Px.title(10, c.muted)),
                Text(item == null ? 'Nothing' : named(item, work),
                    style: Px.body(16, c.text, weight: FontWeight.w600)),
                if (item != null) ItemNumbers(item),
                if (item?.power case final power?)
                  Text(power.text, style: Px.body(13, c.muted, height: 1.3)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// "Iron Sword, twice worked".
String named(Item item, int work) => switch (work) {
      0 => item.name,
      1 => '${item.name}, worked once',
      2 => '${item.name}, worked twice',
      _ => '${item.name}, fully worked',
    };

/// Everything there is to know about one thing in the pack, and one thing
/// to do with it.
class ItemCard extends StatelessWidget {
  final Item item;
  final bool worn;
  final int count, work;

  /// What is worn in its place now, to compare with.
  final Item? against;
  final String? action;
  final VoidCallback? onTap;
  const ItemCard({
    super.key,
    required this.item,
    this.worn = false,
    this.count = 1,
    this.work = 0,
    this.against,
    this.action,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final color = rarityColor[item.rarity]!;
    final does = [
      if (item.slot == ItemSlot.weapon) Hold.of(item.name).trait,
      if (item.power case final power?) power.text,
    ].join(' ');
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: PxBox(
        fill: c.panel,
        border: worn ? color : c.text,
        padding: const EdgeInsets.all(10),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ItemIcon(item),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                      count > 1
                          ? '${named(item, work)} ×$count'
                          : named(item, work),
                      style: Px.body(16, c.text,
                          weight: FontWeight.w600, height: 1.2)),
                  if (item.isGear) ...[
                    const SizedBox(height: 2),
                    ItemNumbers(item, against: against),
                  ],
                  if (does.isNotEmpty) ...[
                    const SizedBox(height: 3),
                    Text(does, style: Px.body(13, c.text, height: 1.35)),
                  ],
                  const SizedBox(height: 3),
                  Text(item.lore, style: Px.body(13, c.muted, height: 1.35)),
                ],
              ),
            ),
            if (action != null) ...[
              const SizedBox(width: 8),
              PxButton(
                onTap: onTap,
                fill: worn ? c.panel : c.page,
                border: onTap == null || worn ? c.muted : c.text,
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
                child: Text(action!,
                    style:
                        Px.title(11, onTap == null || worn ? c.muted : c.text)),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
