import 'archetypes.dart';

/// A hero's face follows from their origin and gender: one male and one
/// female portrait per origin, files in assets/images/portraits/ drawn
/// by tool/pixel_portraits.py (`hero_<origin>_m` / `hero_<origin>_f`).
/// The older pickable faces (`p_*`) stay on disk so saves made before
/// this change still show their hero.
class Portraits {
  static const genders = ['Male', 'Female'];

  static String forHero(String originId, String gender) =>
      'hero_${originId}_${gender == 'Female' ? 'f' : 'm'}';

  static List<String> get all => [
        for (final a in Archetypes.all)
          for (final g in genders) forHero(a.id, g),
      ];
}
