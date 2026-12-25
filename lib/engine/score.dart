import '../ui/pictures.dart' show Weather;
import 'audio.dart';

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

  // Graves and goodbyes, wherever they happen.
  if (sceneId.endsWith('_settled') ||
      sceneId.endsWith('_mourning') ||
      sceneId.endsWith('_passing') ||
      sceneId.endsWith('_grave') ||
      on(const ['event8_survived', 'royal_last_vigil'])) {
    return Track.elegy;
  }
  if (on(const ['love_', 'harem_', 'event8_ally_'])) return Track.love;
  if (on(const ['event4', 'event7', 'event8', 'dragon_', 'origin_demon'])) {
    return Track.dread;
  }
  if (on(const ['event5', 'royal_'])) return Track.court;
  if (on(const [
        'road_',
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
/// the last picture shown.
Air airFor(String sceneId, Weather weather) {
  bool has(List<String> words) => words.any(sceneId.contains);
  switch (weather) {
    case Weather.rain:
      return Air.rain;
    case Weather.embers:
      return Air.fire;
    case Weather.snow || Weather.ash:
      return Air.wind;
    case Weather.none:
  }
  if (has(const ['event6', 'harbour', 'corsair', 'coast'])) return Air.coast;
  if (has(const ['night', 'vigil', 'camp', 'vault', 'dream'])) return Air.night;
  if (has(const [
    'inn',
    'kitchen',
    'table',
    'tavern',
    'supper',
    'stove',
    'forge',
    'lodge',
    'barn',
    'crossroads',
    'hearth'
  ])) {
    // "beginning" and the like are not inns.
    if (!has(const ['beginning', 'winning'])) return Air.fire;
  }
  if (has(const ['event5', 'royal_', 'court'])) return Air.hall;
  return Air.wind;
}
