/// The story in plain words: what is happening, and what could be lost.
/// Shown on the chapter card, at the top of the Journal, and when the
/// reader comes back to the book. The scenes may be as sly as they like;
/// this never is.
class Arc {
  /// What is going on.
  final String now;

  /// Why it matters.
  final String stake;
  const Arc(this.now, this.stake);
}

class Arcs {
  static const _byId = <String, Arc>{
    'arc0_hungry_winter': Arc(
      'The crops have failed in a small village. There is not enough food to '
          'last the winter.',
      'If nobody helps, the youngest and the oldest will starve first.',
    ),
    'arc1_salt_road_rebellion': Arc(
      'The Crown has raised the toll on the Salt Road. The carters cannot pay, '
          'and they have blocked the gate.',
      'Soldiers and carters grew up together here. If it comes to a fight, '
          'families will be on both sides of it.',
    ),
    'arc2_northern_war': Arc(
      'Two countries both want the same well and the same forty farms. Now '
          'they are at war.',
      'Nobody who gave the order will be doing the dying.',
    ),
    'arc3_sun_temple_schism': Arc(
      'The great temple burned twenty years ago. Its people cannot agree '
          'whether to rebuild it or let it go.',
      'They loved the same place. That may be enough to make them kill each '
          'other.',
    ),
    'arc_dragon_skell_ridge': Arc(
      'A dragon is attacking the shepherds of Skell Ridge. Hunters have been '
          'paid to kill her.',
      'Nobody has asked why she started. The answer could save the village, '
          'and her.',
    ),
    'arc4_hollow_plague': Arc(
      'A sickness is spreading in the Hollow Reaches. One healer and a handful '
          'of others are holding it back.',
      'If it gets out, it will reach the Capital. If it is locked in, the '
          'people here die alone.',
    ),
    'arc5_succession_crisis': Arc(
      'The old King is dying, and he has not said who should follow him. '
          'Several people want the chair.',
      'If they cannot agree, there will be war in the streets.',
    ),
    'arc6_salt_sea_invasion': Arc(
      'Red ships have come from across the sea, and they mean to land. Nobody '
          'knows who they are.',
      'There are fishing towns in the way. There are also families on the '
          'ships.',
    ),
    'arc7_dark_legion': Arc(
      'The dead are walking down the valley. They knock on doors, and they '
          'speak in the voices of people you love.',
      'They cannot come in unless somebody opens. And somebody always wants '
          'to.',
    ),
    'arc8_demon_lord': Arc(
      'The door between the living and the dead is open. The Capital has '
          'fallen. A few hundred people are left.',
      'If the door is not closed, there will be nobody to remember that any '
          'of this happened.',
    ),
    'epilogue_survival': Arc(
      'It is over. The realm is still here, and so are you.',
      'There are people to visit, and a life to choose.',
    ),
  };

  static Arc? byId(String? arcId) => _byId[arcId];

  /// The chapter a scene title opens, for a save that only knows titles.
  static Arc? byTitle(String title) {
    for (final (words, id) in const [
      ('Hungry Winter', 'arc0_hungry_winter'),
      ('Rebellion of the Salt Road', 'arc1_salt_road_rebellion'),
      ('Northern', 'arc2_northern_war'),
      ('Sun Temple Schism', 'arc3_sun_temple_schism'),
      ('Dragon of Skell Ridge', 'arc_dragon_skell_ridge'),
      ('Plague of the Hollow', 'arc4_hollow_plague'),
      ('Succession Crisis', 'arc5_succession_crisis'),
      ('Foreign Invasion', 'arc6_salt_sea_invasion'),
      ('Dark Legion', 'arc7_dark_legion'),
      ('Demon Lord', 'arc8_demon_lord'),
      ('Epilogue', 'epilogue_survival'),
    ]) {
      if (title.contains(words) && !title.contains('Afterward')) {
        return _byId[id];
      }
    }
    return null;
  }
}
