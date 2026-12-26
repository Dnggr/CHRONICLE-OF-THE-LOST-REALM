import '../engine/battle.dart' show Intent;
import 'items.dart';

/// How a kind of enemy fights when it is not thinking about you: the
/// weights it picks its moves by.
enum Nature {
  /// Lunges and little else; frenzies when badly hurt.
  beast({Intent.strike: 6, Intent.heavy: 2}),

  /// Tricks over force; runs when the fight turns.
  coward({Intent.strike: 4, Intent.feint: 3, Intent.brace: 2}),

  /// Drilled: a bit of everything.
  soldier(
      {Intent.strike: 4, Intent.heavy: 2, Intent.brace: 2, Intent.feint: 1}),

  /// Does not protect itself.
  zealot({Intent.strike: 4, Intent.heavy: 4, Intent.feint: 1}),

  /// Patient. Waits, then tricks.
  hunter({Intent.strike: 3, Intent.brace: 3, Intent.feint: 3, Intent.heavy: 1}),

  /// Fire, mostly, and behind it teeth.
  wyrm({Intent.strike: 3, Intent.heavy: 4, Intent.brace: 2, Intent.feint: 1});

  final Map<Intent, int> habits;
  const Nature(this.habits);
}

/// The one rule each enemy brings with it. It is told to the player from
/// the first turn, because a rule nobody knows is only bad luck.
enum Quirk {
  lightFingers('Light fingers',
      'A trick that works costs you silver. Win and it comes back, unless he gets away with it.'),
  bloodScent('Smells blood', 'While you are bleeding, it bites for 3 more.'),
  opportunist('Kicks the fallen',
      'Once you are under half your health, he hits for 3 more.'),
  slowTurner('Slow to turn', 'Break does 4 more to him. He is a big target.'),
  desperate(
      'Nothing to lose', 'The less blood he has left, the harder he hits.'),
  closedRanks('Closed ranks',
      'Strikes do 3 less until you have broken their guard once.'),
  longSteel('Long steel', 'Miss them, and the points find you for 3.'),
  faintHearts('Faint hearts',
      'Turn any blow of theirs on your guard and the front rank loses heart: 3 damage.'),
  mailed('Good mail', 'Strikes do 2 less. Break does not care about mail.'),
  sourBite('Sour bite', 'It gets in the blood. Salve gives back only half.'),
  restless('Never still', 'He never makes the same move twice running.'),
  tireless('Tireless', 'It mends 3 health on any turn you do not hurt it.'),
  ledger('Writes it down',
      'Your great art works on her once. After that it does half.'),
  fire('Fire',
      'A guard only halves it. Break while she breathes in, and it goes out.'),
  drill('By the book',
      'Always in order: attack, heavy blow, set guard, feint. Then again.'),
  mirror('Your own hands',
      'It does what you did last. A Break brings a heavy blow.');

  final String label, rule;
  const Quirk(this.label, this.rule);
}

/// Who the hero can be killed by. `defense` is the number a strike must
/// reach on d20 + modifier; `attack` is added to the enemy's own d20.
class Enemy {
  final String id;
  final String name;
  final String intro;
  final int hp;
  final int defense;
  final int attack;
  final int minDamage;
  final int maxDamage;
  final String deathCause;

  /// Taken from the body the first time the hero wins.
  final String? loot;

  /// 0 to 3: how often it fights the hero's habits instead of its own,
  /// and how hard its next move is to read.
  final int cunning;
  final Nature nature;

  /// What the hero sees before each kind of move. Missing ones fall
  /// back to plain descriptions in Battle.
  final Map<Intent, String> tells;
  final String? blankTell;

  /// Said once, when it has guessed the hero right twice.
  final String? learnLine;
  final String? routLine;

  /// Said when half its blood is gone. Having one means having a second
  /// phase: surer blows, and plain attacks that come in twos.
  final String? secondLine;

  /// Its cleanest hits leave the hero bleeding.
  final bool bleeds;

  /// There is nothing in it to bleed.
  final bool bloodless;

  final Quirk quirk;

  /// What the winner finds, besides [loot]: about this much silver, and
  /// often enough one of [drops].
  final int silver;
  final List<String> drops;

  const Enemy({
    required this.id,
    required this.name,
    required this.intro,
    required this.hp,
    required this.defense,
    required this.attack,
    required this.minDamage,
    required this.maxDamage,
    required this.deathCause,
    this.loot,
    this.cunning = 1,
    this.nature = Nature.soldier,
    this.tells = const {},
    this.blankTell,
    this.learnLine,
    this.routLine,
    this.secondLine,
    this.bleeds = false,
    this.bloodless = false,
    required this.quirk,
    this.silver = 3,
    this.drops = const [],
  });
}

class Enemies {
  /// The hard fights: their own music, and a second phase.
  static final bosses = {
    for (final e in all.values)
      if (e.secondLine != null) e.id,
  };

  static const all = <String, Enemy>{
    'cutpurse': Enemy(
      id: 'cutpurse',
      quirk: Quirk.lightFingers,
      silver: 3,
      drops: [Items.lime, Items.smoke],
      name: 'Road Cutpurse',
      intro:
          'Thin, quick, and more frightened of you than you are of the knife.',
      hp: 12,
      defense: 10,
      attack: 0,
      minDamage: 2,
      maxDamage: 5,
      deathCause: 'Knifed by a cutpurse on the Salt Road',
      loot: "Cutpurse's Knife",
      cunning: 1,
      nature: Nature.coward,
      bleeds: true,
      tells: {
        Intent.feint:
            'His eyes go to your purse and his knife goes somewhere else.',
        Intent.brace:
            'He backs to the ditch, knife out, hoping you will not come.',
      },
      routLine: 'The cutpurse drops his knife and runs for the hedge.',
    ),
    'wolf': Enemy(
      id: 'wolf',
      quirk: Quirk.bloodScent,
      silver: 2,
      drops: [Items.root],
      name: 'Starved Wolf',
      intro:
          'All ribs and patience. It has followed the smell of you for a mile.',
      hp: 16,
      defense: 11,
      attack: 2,
      minDamage: 3,
      maxDamage: 7,
      deathCause: 'Pulled down by a starved wolf',
      loot: "Wolf-Pelt Mantle",
      cunning: 0,
      nature: Nature.beast,
      bleeds: true,
      tells: {
        Intent.strike: 'It comes in low, at the leg.',
        Intent.heavy: 'It drops its haunches. It is going for the throat.',
      },
    ),
    'bandit': Enemy(
      id: 'bandit',
      quirk: Quirk.opportunist,
      silver: 5,
      drops: [Items.oil, Items.salve],
      name: 'Salt Road Bandit',
      intro:
          'A farmer\'s billhook, a soldier\'s stance. Hunger taught him both.',
      hp: 20,
      defense: 11,
      attack: 2,
      minDamage: 3,
      maxDamage: 8,
      deathCause: 'Cut down by a bandit on the Salt Road',
      loot: "Notched Falchion",
      cunning: 1,
      nature: Nature.soldier,
      tells: {
        Intent.heavy: 'The billhook goes back over his shoulder, two-handed.',
        Intent.feint: 'He looks at your head. His hands are already going low.',
      },
      learnLine: 'The bandit grins. He has seen men fight like you before.',
    ),
    'toll_bruiser': Enemy(
      id: 'toll_bruiser',
      quirk: Quirk.slowTurner,
      silver: 6,
      drops: [Items.salve, Items.root],
      name: "The Tollkeeper's Man",
      intro: 'Big, bored, and paid to make refusing cost more than paying.',
      hp: 18,
      defense: 11,
      attack: 1,
      minDamage: 3,
      maxDamage: 7,
      deathCause: "Beaten to death at a tollkeeper's roadblock",
      loot: 'Iron-Shod Cudgel',
      cunning: 1,
      nature: Nature.soldier,
      tells: {
        Intent.heavy:
            'He lifts the cudgel in both fists like he is splitting wood.',
        Intent.brace: 'He plants himself across the road. He has all day.',
      },
      learnLine: 'He grunts. You are not the first to try that on him.',
    ),
    'hungry_levyman': Enemy(
      id: 'hungry_levyman',
      quirk: Quirk.desperate,
      silver: 1,
      drops: [Items.root],
      name: 'Hungry Levyman',
      intro: "A farmer's billhook, a soldier's stance. Hunger taught him both.",
      hp: 20,
      defense: 11,
      attack: 2,
      minDamage: 3,
      maxDamage: 8,
      deathCause: 'Cut down over a sack of seed grain on the Salt Road',
      loot: 'Levy Billhook',
      cunning: 1,
      nature: Nature.soldier,
      tells: {
        Intent.heavy: 'The billhook goes back over his shoulder, two-handed.',
        Intent.feint: 'He looks at your head. His hands are already going low.',
      },
      learnLine: 'He has stood in a levy line. He knows this rhythm.',
    ),
    'gate_patrol': Enemy(
      id: 'gate_patrol',
      quirk: Quirk.closedRanks,
      silver: 9,
      drops: [Items.oil, Items.salve],
      name: 'Crown Gate Patrol',
      intro:
          'Six pikes in a street two carts wide, and a bailiff holding the lantern.',
      hp: 36,
      defense: 13,
      attack: 4,
      minDamage: 5,
      maxDamage: 10,
      deathCause:
          'Run through by a crown gate patrol on the Salt Road, covering the escape of a courier who never learned their name',
      cunning: 2,
      nature: Nature.soldier,
      secondLine:
          'The bailiff drops the lantern and takes a pike himself. Now they come in pairs.',
      tells: {
        Intent.strike: 'The front pike dips and comes for your belly.',
        Intent.heavy: 'Two pikes level together. They mean to pin you.',
        Intent.brace:
            'The line closes up, points out. Come onto them if you like.',
        Intent.feint: 'One pike rattles high; another is already sliding low.',
      },
      learnLine: 'The bailiff calls your rhythm to his men. They have it now.',
    ),
    'palace_halberdiers': Enemy(
      id: 'palace_halberdiers',
      quirk: Quirk.longSteel,
      silver: 9,
      drops: [Items.salve],
      name: 'Halberdiers of the Bedchamber',
      intro:
          'Six of them through one door, in the King\'s colours, with a dying man two rooms away. They do not shout.',
      hp: 38,
      defense: 13,
      attack: 4,
      minDamage: 5,
      maxDamage: 10,
      deathCause:
          "Cut down by the palace halberdiers after drawing steel on the Regent-Marshal outside the dying King's chamber",
      cunning: 2,
      nature: Nature.soldier,
      secondLine:
          'Two are down in the doorway. The rest step over them, and stop being careful of the furniture.',
      tells: {
        Intent.heavy:
            'A halberd goes up overhead, the axe-blade turned to you.',
        Intent.brace:
            'They close the doorway, points low, and wait for you to come.',
        Intent.feint:
            'The hook of one halberd reaches for your ankle while another rises.',
      },
      learnLine:
          'Halvern says something quiet. The halberds change their spacing.',
    ),
    'lamp_mob': Enemy(
      id: 'lamp_mob',
      quirk: Quirk.faintHearts,
      silver: 0,
      drops: [Items.oil],
      name: "The Night's Forty",
      intro:
          'Forty people with off-cuts of gate-chain, who were carrying lamps on Tuesday. The ones at the front do not want to do this.',
      hp: 34,
      defense: 10,
      attack: 3,
      minDamage: 4,
      maxDamage: 9,
      deathCause:
          'Beaten to death with gate-chain in the door of the Lamp Kitchen, the night the Sun Temple\'s ground was shut',
      cunning: 0,
      nature: Nature.coward,
      secondLine:
          'Somebody has seen their own blood. The chains are swinging in earnest.',
      tells: {
        Intent.strike:
            'Somebody at the front swings the chain, not hard, hoping you will move.',
        Intent.heavy:
            'The back of the crowd shoves. The front comes at you with all of them behind it.',
        Intent.brace:
            'They bunch up in the yard, arguing, chain swinging, not coming on.',
        Intent.feint: 'A shout from the left; the chain comes from the right.',
      },
      routLine:
          'Somebody at the back says _enough_, and the forty become a crowd again, and then forty people going home.',
    ),
    'caravan_guard': Enemy(
      id: 'caravan_guard',
      quirk: Quirk.mailed,
      silver: 8,
      drops: [Items.salve, Items.smoke],
      name: 'Caravan Guard',
      intro: 'Paid to stand between you and the wagon. He means to earn it.',
      hp: 24,
      defense: 12,
      attack: 3,
      minDamage: 4,
      maxDamage: 9,
      deathCause: 'Killed robbing a merchant caravan',
      loot: "Guard's Mail Shirt",
      cunning: 2,
      nature: Nature.soldier,
      tells: {
        Intent.brace:
            'He sets his back to the wagon wheel and waits. He is paid by the hour.',
      },
      learnLine: 'The guard nods to himself. He has counted your steps.',
    ),
    'deserter': Enemy(
      id: 'deserter',
      quirk: Quirk.mailed,
      silver: 4,
      drops: [Items.salve, Items.lime],
      name: 'Northern Deserter',
      intro: 'Good mail, no badge, and nothing left that he is afraid to lose.',
      hp: 26,
      defense: 12,
      attack: 3,
      minDamage: 4,
      maxDamage: 10,
      deathCause: 'Killed by a deserter from the northern war',
      loot: "Deserter's Brigandine",
      cunning: 2,
      nature: Nature.soldier,
      tells: {
        Intent.heavy: 'A drill-yard overhand, slow and by the book.',
        Intent.feint: 'A half step you have seen sergeants teach. It is a lie.',
      },
      learnLine:
          'The deserter has your rhythm. The army taught him to find it.',
    ),
    'blight_hound': Enemy(
      id: 'blight_hound',
      quirk: Quirk.sourBite,
      silver: 0,
      drops: [Items.root],
      name: 'Blight Hound',
      intro: 'It was a sheepdog once. The grey has got into its eyes.',
      hp: 22,
      defense: 12,
      attack: 3,
      minDamage: 4,
      maxDamage: 10,
      deathCause: 'Torn apart by a blight hound',
      loot: "Blight-Hound Fang",
      cunning: 0,
      nature: Nature.beast,
      bleeds: true,
      tells: {
        Intent.strike: 'It snaps at whatever is nearest.',
        Intent.heavy: 'It gathers itself, all four feet together.',
      },
    ),
    'sea_raider': Enemy(
      id: 'sea_raider',
      quirk: Quirk.restless,
      silver: 7,
      drops: [Items.oil, Items.smoke],
      name: 'Salt Sea Raider',
      intro: 'Tarred braids, a boarding axe, and the calm of long practice.',
      hp: 28,
      defense: 13,
      attack: 4,
      minDamage: 4,
      maxDamage: 10,
      deathCause: 'Killed by a raider from across the Salt Sea',
      loot: "Raider's Sea-Axe",
      cunning: 2,
      nature: Nature.hunter,
      bleeds: true,
      tells: {
        Intent.heavy: 'The axe swings out wide on its lanyard, building.',
        Intent.brace:
            'He stands as if on a deck, knees soft, letting you come.',
        Intent.feint: 'The axe goes up. The other hand has a knife in it.',
      },
      learnLine: 'The raider laughs once. He boards ships; he knows a pattern.',
    ),
    'legion_soldier': Enemy(
      id: 'legion_soldier',
      quirk: Quirk.tireless,
      silver: 5,
      drops: [Items.lime, Items.root],
      name: 'Soldier of the Dark Legion',
      intro: 'It does not hurry, and it does not blink.',
      hp: 30,
      defense: 13,
      attack: 4,
      minDamage: 5,
      maxDamage: 11,
      deathCause: 'Fell in battle against the Dark Legion',
      loot: "Legion Black Blade",
      cunning: 2,
      nature: Nature.zealot,
      secondLine:
          'The helm turns, a little, as if it has only now noticed you. It quickens.',
      bloodless: true,
      tells: {
        Intent.strike: 'It steps in. No more to it than that.',
        Intent.heavy:
            'The black blade rises, unhurried, to the top of its arc.',
        Intent.feint:
            'It starts a cut and stops it. It is watching what you do.',
      },
      blankTell: 'Nothing in the face. Nothing in the shoulders.',
      learnLine: 'It has stopped testing you. It knows what you do next.',
    ),
    'reckoner': Enemy(
      id: 'reckoner',
      quirk: Quirk.ledger,
      silver: 10,
      drops: [Items.smoke, Items.salve],
      name: 'Halla Wend, Reckoner',
      intro:
          'She has read everything written about you, and she is in no hurry.',
      hp: 30,
      defense: 13,
      attack: 4,
      minDamage: 4,
      maxDamage: 10,
      deathCause: 'Brought in dead by the reckoner Halla Wend',
      loot: "Reckoner's Ledger-Knife",
      cunning: 3,
      nature: Nature.hunter,
      secondLine:
          'Halla Wend puts the ledger down on the grass, open, so as to have both hands.',
      bleeds: true,
      tells: {
        Intent.strike: 'She comes straight in, because you expected a trick.',
        Intent.heavy: 'She commits, for once. The whole arm.',
        Intent.brace:
            'She waits with the point low. She would like you to hurry.',
        Intent.feint: 'She shows you the knife. Watch the other hand.',
      },
      blankTell: 'She gives you nothing. She has practised giving nothing.',
      learnLine: 'Halla Wend smiles. "Guard, then cut. You do it every time."',
    ),
    // Somebody the hero knew, sent back down the road in his own kit.
    'echo_fenn': Enemy(
      id: 'echo_fenn',
      quirk: Quirk.drill,
      silver: 0,
      drops: [Items.salve],
      name: 'Once-Ser Aldous',
      intro:
          'Forty years of a door-ward\'s swordsmanship, and nobody in it to get tired.',
      hp: 36,
      defense: 13,
      attack: 5,
      minDamage: 5,
      maxDamage: 11,
      deathCause:
          'Cut down by what the Dark Legion made of Ser Aldous Fenn, who would have been sorry',
      cunning: 2,
      nature: Nature.soldier,
      secondLine:
          'It stops, and starts the drill again from the other end: feint, set guard, heavy blow, attack.',
      bloodless: true,
      tells: {
        Intent.strike: 'First form. The step, and then the cut.',
        Intent.heavy:
            'Second form. The blade goes up exactly as far as it should.',
        Intent.brace:
            'Third form. He used to say this one was for thinking in.',
        Intent.feint: 'Fourth form. He never liked it. It does it perfectly.',
      },
      blankTell:
          'The visor tells you nothing. You will have to know the drill.',
      learnLine: '"Again," it says. It is the voice he used for teaching.',
    ),
    // The Grey Dam of Skell Ridge. She has come for her egg.
    'dragon': Enemy(
      id: 'dragon',
      quirk: Quirk.fire,
      silver: 0,
      drops: [Items.salve],
      name: 'The Grey Dam',
      intro:
          'The bolt skips off her jaw. Now she is in the yard with you, and the engine wants a minute to wind.',
      hp: 46,
      defense: 13,
      attack: 5,
      minDamage: 6,
      maxDamage: 11,
      deathCause:
          'Burned in the Tally yard at Lowfold, standing between a dragon and her stolen egg',
      cunning: 1,
      nature: Nature.wyrm,
      secondLine:
          'She has stopped looking at the stable. She is looking at you now, and only at you.',
      tells: {
        Intent.strike: 'The neck draws back. Teeth, then.',
        Intent.heavy:
            'She breathes in, and goes on breathing in. There is a light in her throat.',
        Intent.brace: 'Her wings close in front of her like a door.',
        Intent.feint:
            'Her head goes one way, slowly. Her shoulder does not go with it.',
      },
      blankTell: 'Smoke. You cannot see what she is doing in it.',
      learnLine:
          'One clouded eye follows your feet. She has hunted quicker things.',
    ),
    // At the open door. It looks like whoever is reading this.
    'own_shadow': Enemy(
      id: 'own_shadow',
      quirk: Quirk.mirror,
      silver: 0,
      drops: [],
      name: 'What You Set Down',
      intro:
          'It is wearing your coat. It stands with its weight where you put yours.',
      hp: 40,
      defense: 13,
      attack: 5,
      minDamage: 5,
      maxDamage: 11,
      deathCause:
          'Fell at the open door to somebody with their own face, forty yards from the end',
      cunning: 3,
      nature: Nature.hunter,
      secondLine: 'It stops copying you. It has remembered what you do next.',
      bloodless: true,
      blankTell: 'It is standing the way you stood a moment ago.',
      learnLine: '"You always do that," it says, in your voice, not unkindly.',
    ),
  };
}
