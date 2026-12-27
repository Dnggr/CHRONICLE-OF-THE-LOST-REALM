import 'dart:convert';

import 'package:flutter/services.dart';

import '../ui/pictures.dart' show Weather;
import 'audio.dart';

/// What each page sounds like, and what is heard in it. Read once when
/// the app starts; without it the story still plays, with plainer air.
class Score {
  static Map<String, dynamic> _places = const {}, _cues = const {};

  static Future<void> load() async {
    try {
      _places =
          jsonDecode(await rootBundle.loadString('assets/audio/places.json'))
              as Map<String, dynamic>;
      _cues = jsonDecode(await rootBundle.loadString('assets/audio/cues.json'))
          as Map<String, dynamic>;
    } catch (_) {}
  }

  static Air? airNamed(String? stem) {
    for (final a in Air.values) {
      if (a.stem == stem) return a;
    }
    return null;
  }

  /// The air of the page [sceneId], by where its picture is set
  /// (tool/find_places.py). Null for a close-up, which could be anywhere.
  static Air? placeOf(String sceneId) => airNamed(_places[sceneId]);

  /// The sound of a cue in cues.json. `hush` has none: it is the lack.
  static Sfx? cueNamed(String cue) {
    for (final s in Sfx.values) {
      if (s.stem == 'cue_$cue') return s;
    }
    return null;
  }

  /// Plays what [paragraph] says is heard. The lines were chosen by
  /// reading: "Nobody cheers" is in the story eleven times.
  static void hear(String paragraph) {
    for (final e in _cues.entries) {
      if (!paragraph.contains(e.key)) continue;
      final sound = cueNamed(e.value as String);
      if (sound == null) {
        Audio.hush();
      } else {
        Audio.later(const Duration(milliseconds: 420), sound);
      }
      return;
    }
  }
}

/// Which music and which air belong to a scene. Scenes are told apart by
/// id: only the first scene of a great event carries its arc id.
Track trackFor(String sceneId, [String arcId = '']) {
  bool on(List<String> starts) => starts.any(sceneId.startsWith);

  // Seen through somebody else's eyes: the tune is theirs, and it turns
  // where the night turns.
  if (on(
      const ['eyes_harvest_night', 'eyes_road', 'eyes_war', 'eyes_plague'])) {
    return sceneId == 'eyes_road_you' ? Track.hearth : Track.elegy;
  }
  if (on(const ['eyes_dragon', 'eyes_ships', 'rafe_'])) return Track.love;
  if (on(const ['eyes_crown'])) return Track.court;
  if (on(const ['eyes_', 'fire_'])) return Track.hearth;

  // The theme the door has been eating, whole again.
  if (on(const ['event8_survived', 'event8_closing'])) return Track.menu;

  // Graves and goodbyes, wherever they happen.
  if (sceneId.endsWith('_settled') ||
      sceneId.endsWith('_mourning') ||
      sceneId.endsWith('_passing') ||
      sceneId.endsWith('_grave') ||
      sceneId == 'royal_last_vigil') {
    return Track.elegy;
  }
  if (on(const ['love_', 'harem_', 'event8_ally_'])) return Track.love;
  if (sceneId.endsWith('_coda')) return Track.hearth;

  // The dragon's own hours; the pastures under her have another tune.
  if (on(const [
    'event7',
    'herald_',
    'origin_demon',
    'dragon_night_raid',
    'dragon_raid',
    'dragon_truth',
    'dragon_reckoning',
  ])) {
    return Track.dread;
  }
  if (on(const ['event1'])) return Track.unrest;
  if (on(const ['event2', 'war_'])) return Track.war;
  if (on(const ['event3'])) return Track.faith;
  if (on(const ['event4'])) return Track.plague;
  if (on(const ['event6', 'corwin_fishing', 'corwin_river'])) return Track.sea;
  if (on(const ['event8'])) return Track.door;
  if (on(const ['dragon_'])) return Track.hills;
  if (on(const ['event5', 'royal_'])) return Track.court;
  if (on(const [
    'own_',
    'rep_',
    'halla_',
    'wanderer_saoirse',
    'wanderer_tollkeeper',
    'wanderer_corwin',
    'wanderer_event',
    'corwin_',
  ])) {
    return Track.wander;
  }
  if (on(const [
        'road_',
        'home_',
        'mira_',
        'interlude_',
        'epilogue_',
        'chronicle_settled_end',
        'salt_road_',
        'civilian_return_home',
        'origin_civilian',
        'chapter1_harvest',
      ]) ||
      arcId.startsWith('epilogue')) {
    return Track.hearth;
  }
  return Track.road;
}

/// The air around a scene, under the music. [weather] is what falls in
/// the last picture shown, [place] the air of the last page that had one.
Air airFor(Weather weather, Air? place) {
  final open = place == null ||
      place == Air.wind ||
      place == Air.birds ||
      place == Air.forest;
  return switch (weather) {
    Weather.rain => Air.rain,
    Weather.embers when open => Air.fire,
    Weather.snow || Weather.ash when open => Air.wind,
    _ => place ?? Air.wind,
  };
}
