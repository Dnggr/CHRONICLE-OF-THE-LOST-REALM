/// What a hero did before a fight, walking into it with them. Each is
/// something the story already remembers, so nothing new has to be saved.
class Edge {
  /// As in a scene's `condition`.
  final String condition;

  /// Said at the start of the fight, so the player knows what it was for.
  final String line;

  /// The part of the enemy's health already gone, focus the hero begins
  /// with, and health they get back.
  final double foe;
  final int focus, heal;

  const Edge(this.condition, this.line,
      {this.foe = 0, this.focus = 0, this.heal = 0});
}

class Edges {
  static const all = <String, List<Edge>>{
    'dragon': [
      Edge('flags.dragon_wounded == true',
          'The bolt from the other night is still in her wing.',
          foe: 0.2),
      Edge('flags.dragon_ward_known == true',
          'You say a line off the lease-stones. Her head tilts. She knows it.',
          focus: 1),
      Edge('npc.isolde_karr.trust >= 4',
          'Karr has her sixty spread wide. They will take her eye off you.',
          foe: 0.1),
    ],
    'own_shadow': [
      Edge('flags.demon_names_spoken == true',
          'You read forty names last night. They are all still in your mouth.',
          focus: 1),
      Edge('flags.demon_ally_any == true',
          'Behind you somebody shouts what you are called.',
          heal: 14),
      Edge('flags.gaps_answered == true',
          'It is made of what was let go. You kept the places. It is thin.',
          foe: 0.12),
      Edge('lessons >= 5',
          'It has your hands. It was not there for what you learned.',
          foe: 0.15),
    ],
    'echo_fenn': [
      Edge('npc.ser_aldous_fenn.trust >= 3',
          'You stood beside these forms for a long road. You know them.',
          focus: 1),
      Edge('flags.legion_bridge_held == true',
          'You have seen one of these go down, on the bridge. So has it.',
          foe: 0.12),
    ],
    'palace_halberdiers': [
      Edge('npc.ser_aldous_fenn.trust >= 4',
          'One of the six was taught by Aldous Fenn. He is slow to level.',
          foe: 0.12),
    ],
    'gate_patrol': [
      Edge('reputation.commonfolk >= 5',
          'Shutters go up along the street. Somebody throws a pot.',
          foe: 0.12),
    ],
    'lamp_mob': [
      Edge('reputation.honor >= 5',
          'Some of the front rank know your face, and hang back.',
          foe: 0.15),
    ],
    'legion_soldier': [
      Edge('flags.legion_sorne_oil == true',
          "Sorne's lamps are lit behind you. It does not like the light.",
          foe: 0.12),
    ],
    'sea_raider': [
      Edge('flags.invasion_harbor_ready == true',
          'The harbour is ready. Nobody is coming up behind him.',
          foe: 0.12),
    ],
    'reckoner': [
      Edge('lessons >= 3', 'You have changed since she wrote that page.',
          focus: 1),
    ],
  };
}

/// How hard fights are. It changes nothing the story knows about.
enum Trial {
  gentle(
      'Gentle',
      'Blows hurt less, enemies are easier to read, and once a fight a '
          'killing blow leaves you standing.',
      0.65,
      6),
  fair('Fair', 'Read them and you live. Do not, and you may not.', 1, 0),
  grim('Grim', 'Blows hurt more, and they show you less.', 1.3, -4);

  final String label, line;
  final double hurt;
  final int read;
  const Trial(this.label, this.line, this.hurt, this.read);
}
