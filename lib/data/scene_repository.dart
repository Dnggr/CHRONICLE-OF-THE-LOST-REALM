import 'dart:convert';
import 'package:flutter/services.dart' show rootBundle;

import '../models/scene_node.dart';

/// Loads scene JSON files bundled under assets/scenes/ and gives fast
/// lookup by sceneId. Add new files to the [sceneFiles] list AND to
/// pubspec.yaml's assets section when you add new chapters.
class SceneRepository {
  final Map<String, SceneNode> _scenesById = {};

  static const List<String> sceneFiles = [
    'assets/scenes/prologue.json',
    // Written by tool/story/eyes.py: each great event seen again through
    // somebody else's eyes, and what the hero takes from it.
    'assets/scenes/through_their_eyes.json',
    // Written by tool/story/home.py: long after, somebody from the first
    // page of each origin comes to say what became of it.
    'assets/scenes/somebody_from_home.json',
    'assets/scenes/unfinished_business.json',
    // Written by tool/story/herald.py: the enemy of the last chapters, met
    // three times on the road before them.
    'assets/scenes/herald.json',
    'assets/scenes/origin_prologues.json',
    'assets/scenes/crossroads.json',
    'assets/scenes/crossroads_reputation.json',
    'assets/scenes/love_orin.json',
    // PROBLEM: origin intros were a single scene each, far short of the
    // rule-10 density floor (15-20 real choice points before the first
    // common event). SOLUTION: Wanderer is the first origin rebuilt to
    // that standard - its own file, loaded alongside prologue.json, with
    // prologue_start routing straight into it instead of the old
    // single-scene prologue_wanderer_intro (removed). The other six
    // origins still use their single-scene intros in prologue.json and
    // are next in line for the same treatment - see
    // npc_dialogue_and_routes.txt's CURRENT PLAYABLE SEQUENCE note.
    'assets/scenes/wanderer_intro.json',
    'assets/scenes/wanderer_event_corwins_sister.json',
    // Wanderer's second common event: Corwin's 6 endings now route through
    // wanderer_saoirse_check (trust-gated) before rejoining the shared
    // spine, rather than straight to prologue_roadside_camp.
    'assets/scenes/wanderer_event_saoirse_past.json',
    // Wanderer's third common event: Saoirse's 3 endings now route through
    // wanderer_tollkeeper_check (only fires if he's still alive) before
    // rejoining the shared spine.
    'assets/scenes/wanderer_event_tollkeeper.json',
    // Civilian is the second origin rebuilt to rule 10's density floor -
    // 7 of a planned 15 choice points so far (their own hometown,
    // family, and departure), before rejoining the shared spine at the
    // same messenger scene that used to be the entire intro. See
    // npc_dialogue_and_routes.txt's CURRENT PLAYABLE SEQUENCE note.
    'assets/scenes/civilian_intro.json',
    // Was committed but never listed here, so civilian_intro_messenger's
    // only exit pointed at a scene that did not exist at runtime.
    'assets/scenes/civilian_event_aldenmoor.json',
    'assets/scenes/royal_heir_route.json',
    'assets/scenes/royal_aldous_route.json',
    'assets/scenes/mira_talbot_route.json',
    'assets/scenes/chapter1_harvest.json',
    // PROBLEM: Chapter 1 previously ended by returning to prologue_start,
    // making the Harvest Failure a loop instead of a world event with a
    // consequence. SOLUTION: Event 1 lives in its own scene graph and is
    // loaded beside the existing chapters, so Chapter 1 can lead into the
    // Salt Road rebellion without hard-coding narrative flow in the UI.
    'assets/scenes/event1_rebellion.json',
    'assets/scenes/route_interludes.json',
    'assets/scenes/salt_road_culture_route.json',
    // The authored early-campaign spine. Event 3's file is loaded for
    // validation, but its only entry choice is gated by sun_temple_destroyed.
    'assets/scenes/event2_northern_war.json',
    'assets/scenes/event3_sun_temple_schism.json',
    // The Dragon of Skell Ridge sits on the road between the War/Schism
    // codas and the Plague: every choice that used to lead straight to
    // event4_cough now leads to dragon_smoke, and dragon_coda hands on.
    'assets/scenes/event_dragon_skell_ridge.json',
    // Optional returns to the dragon's cast: the egg at court (entered
    // from event5_kings_health) and the Lowfold Tally (from event5_coda).
    'assets/scenes/dragon_aftermath_routes.json',
    'assets/scenes/event4_hollow_plague.json',
    'assets/scenes/event5_succession_crisis.json',
    'assets/scenes/event6_salt_sea_invasion.json',
    'assets/scenes/event7_dark_legion.json',
    'assets/scenes/event8_demon_lord.json',
    'assets/scenes/epilogue_survival.json',
    'assets/scenes/settled_events.json',
    // The romance layer, played as a harem story: Rhosyn, Vesper and
    // Corenna's routes, the jealousy scenes, the crossroads ensemble
    // scenes, and the finale's household ending. Entered from
    // road_crossroads, event3_coda and event8; counted with the numeric
    // flags `hearts` and `household` (see docs/story_timeline.md).
    'assets/scenes/harem_routes.json',
  ];

  Future<void> loadAll() async {
    for (final path in sceneFiles) {
      final raw = await rootBundle.loadString(path);
      final decoded = jsonDecode(raw);

      // Each file is a JSON array of scene node objects.
      final List<dynamic> list = decoded as List<dynamic>;
      for (final entry in list) {
        final node = SceneNode.fromJson(entry as Map<String, dynamic>);
        _scenesById[node.sceneId] = node;
      }
    }
  }

  SceneNode getScene(String sceneId) {
    final node = _scenesById[sceneId];
    if (node == null) {
      throw StateError(
        'No scene found with id "$sceneId". Check assets/scenes/*.json '
        'for a typo, and confirm the file is listed in pubspec.yaml assets.',
      );
    }
    return node;
  }

  bool hasScene(String sceneId) => _scenesById.containsKey(sceneId);
}
