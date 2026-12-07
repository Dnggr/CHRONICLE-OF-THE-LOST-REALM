import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/engine/condition_evaluator.dart';
import 'package:lost_realm/engine/legacy_engine.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/world_history.dart';

void main() {
  DeceasedHero fallen(String name, List<String> relics) => DeceasedHero(
        heroId: 'h_$name',
        name: name,
        title: 'the Wanderer',
        causeOfDeath: 'Pulled down by a starved wolf',
        yearOfDeath: 1203,
        ageAtDeath: 30,
        alignment: 'Honourable',
        graveLocation: 'beside the Salt Road, under a mile-stone',
        relicsLeft: relics,
        majorCanonEvents: const [],
      );

  test('great outcomes outlive the hero; a road\'s small flags do not', () {
    final world = WorldHistory()
      ..worldFlags.addAll({
        'dragon_of_skell_outcome': 'slain',
        'succession_crisis_outcome': 'marrow_ascends',
        'event5_kings_word': 'kept',
        'bread_in_pot': true,
      });
    final hero = CharacterState(name: 'Kestrel')
      ..npcTrust.addAll({'mira_talbot': 5, 'the_tollkeeper': -4, 'denn': 1});
    LegacyEngine.carryForward(hero, world);

    expect(world.legacy['dragon_of_skell_outcome'], 'slain');
    expect(world.legacy['event5_kings_word'], 'kept');
    expect(world.legacy.containsKey('bread_in_pot'), isFalse);
    expect(world.monarchInPower, 'Queen Marrow');
    expect(
        world.regard.keys, unorderedEquals(['mira_talbot', 'the_tollkeeper']));
    expect(
        LegacyEngine.remembered(world), contains('The Skell dragon is dead.'));

    final next = CharacterState(name: 'Bram');
    final ask = ConditionEvaluator(
        character: next,
        world: world..deceasedHeroes.add(fallen('Kestrel', [])));
    expect(ask.evaluate("legacy.dragon_of_skell_outcome == 'slain'"), isTrue);
    expect(ask.evaluate("legacy.dragon_of_skell_outcome != 'slain'"), isFalse);
    expect(
        ask.evaluate('legacy.plague_hollow_reaches_outcome == false'), isTrue);
    expect(ask.evaluate('legacy.heroes >= 1'), isTrue);
    expect(ask.evaluate('regard.mira_talbot >= 3'), isTrue);
    expect(ask.evaluate('regard.the_tollkeeper <= -3'), isTrue);
  });

  test('scene text names the last hero, and a grave gives each relic once', () {
    final world = WorldHistory()
      ..deceasedHeroes
          .add(fallen('Kestrel', ['Dwarven War-Axe', 'Worn Waterskin']));
    expect(
      LegacyEngine.fill('{last_hero} lies {last_grave}; {last_fate}.', world),
      'Kestrel lies beside the Salt Road, under a mile-stone; pulled down by a starved wolf.',
    );
    final dead = world.mostRecentHero!;
    world.relicsTaken['${dead.heroId}|Dwarven War-Axe'] = 'Bram';
    expect(world.relicsAt(dead), ['Worn Waterskin']);

    final again = WorldHistory.fromJson(world.toJson());
    expect(again.relicsAt(again.mostRecentHero!), ['Worn Waterskin']);
  });

  test('a grave is named for where the hero fell', () {
    expect(LegacyEngine.graveFor('dragon_lair'), 'in a cairn on Skell Ridge');
    expect(LegacyEngine.graveFor(null), contains('outskirt village'));
  });
}
