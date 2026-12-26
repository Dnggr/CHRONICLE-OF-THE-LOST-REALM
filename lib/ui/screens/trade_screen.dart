import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/items.dart';
import '../../engine/game_controller.dart';
import '../page_themes.dart';
import '../pixel.dart';
import '../widgets/item_icon.dart';
import 'pack_screen.dart';

/// The pedlar's cart: supplies to buy, spare gear to sell, and an hour of
/// his small anvil for what the hero is wearing. It is where silver and
/// the third sword in the pack turn into something.
class TradeScreen extends StatelessWidget {
  const TradeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<GameController>();
    final hero = controller.character!;
    final c = Px.of(context);
    final spares = controller.spares;

    Widget heading(String text, String under) => Padding(
          padding: const EdgeInsets.only(top: 20, bottom: 6),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(text, style: Px.title(15, c.text)),
              Text(under, style: Px.body(13.5, c.muted, height: 1.3)),
            ],
          ),
        );

    return Scaffold(
      appBar: AppBar(
        title: const Text("The pedlar's cart"),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 16),
            child: Center(
              child: Text('${hero.gold} silver', style: Px.title(13, c.text)),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
        children: [
          heading('An hour of his anvil',
              'He has a hammer the size of a spoon, and he knows what he is doing with it.'),
          if (hero.equipped.isEmpty)
            Text('You are wearing nothing he could improve.',
                style: Px.body(15, c.muted)),
          for (final name in hero.equipped.values)
            _work(controller, c, hero.owned(name), hero.worked[name] ?? 0),
          heading('For the satchel', 'Each is good for one moment.'),
          for (final item in Items.supplies.map(Items.byName))
            ItemCard(
              item: item,
              count: hero.carries(item.name),
              action: '${Items.prices[item.name]} silver',
              onTap: hero.gold >= Items.prices[item.name]!
                  ? () => controller.buy(item.name)
                  : null,
            ),
          heading(
              'What you could part with',
              spares.isEmpty
                  ? 'Nothing you carry is both spare and worth his time.'
                  : 'He looks at the thing, then at you, then at the thing.'),
          for (final item in spares)
            ItemCard(
              item: hero.owned(item.name),
              count: hero.carries(item.name),
              work: hero.worked[item.name] ?? 0,
              action:
                  'Sell: ${hero.carries(item.name) > 1 ? Items.resale(item) : controller.resaleOf(item)}',
              onTap: () => controller.sell(item),
            ),
        ],
      ),
    );
  }

  Widget _work(GameController controller, PageTheme c, Item item, int level) {
    final full = level >= Items.workMax;
    final cost = Items.workCost(level);
    final can = !full && controller.character!.gold >= cost;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: PxBox(
        fill: c.panel,
        border: c.text,
        padding: const EdgeInsets.all(10),
        child: Row(
          children: [
            ItemIcon(item),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(named(item, level),
                      style: Px.body(16, c.text,
                          weight: FontWeight.w600, height: 1.2)),
                  ItemNumbers(item),
                  Text(
                      full
                          ? 'There is no more metal in it to improve.'
                          : item.slot == ItemSlot.weapon
                              ? 'A new edge: 1 more damage.'
                              : 'Closed up and reinforced: 1 more defence.',
                      style: Px.body(13, c.muted, height: 1.3)),
                ],
              ),
            ),
            if (!full) ...[
              const SizedBox(width: 8),
              PxButton(
                onTap: can ? () => controller.work(item.name) : null,
                fill: can ? Px.gold : c.panel,
                border: can ? c.text : c.muted,
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
                child: Text('$cost silver',
                    style: Px.title(11, can ? Px.ink : c.muted)),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
