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
  });
}

class Enemies {
  static const all = <String, Enemy>{
    'cutpurse': Enemy(
      id: 'cutpurse',
      name: 'Road Cutpurse',
      intro: 'Thin, quick, and more frightened of you than you are of the knife.',
      hp: 12, defense: 10, attack: 0, minDamage: 2, maxDamage: 5,
      deathCause: 'Knifed by a cutpurse on the Salt Road',
      loot: "Cutpurse's Knife",
    ),
    'wolf': Enemy(
      id: 'wolf',
      name: 'Starved Wolf',
      intro: 'All ribs and patience. It has followed the smell of you for a mile.',
      hp: 16, defense: 11, attack: 2, minDamage: 3, maxDamage: 7,
      deathCause: 'Pulled down by a starved wolf',
      loot: "Wolf-Pelt Mantle",
    ),
    'bandit': Enemy(
      id: 'bandit',
      name: 'Salt Road Bandit',
      intro: 'A farmer\'s billhook, a soldier\'s stance. Hunger taught him both.',
      hp: 20, defense: 11, attack: 2, minDamage: 3, maxDamage: 8,
      deathCause: 'Cut down by a bandit on the Salt Road',
      loot: "Notched Falchion",
    ),
    'caravan_guard': Enemy(
      id: 'caravan_guard',
      name: 'Caravan Guard',
      intro: 'Paid to stand between you and the wagon. He means to earn it.',
      hp: 24, defense: 12, attack: 3, minDamage: 4, maxDamage: 9,
      deathCause: 'Killed robbing a merchant caravan',
      loot: "Guard's Mail Shirt",
    ),
    'deserter': Enemy(
      id: 'deserter',
      name: 'Northern Deserter',
      intro: 'Good mail, no badge, and nothing left that he is afraid to lose.',
      hp: 26, defense: 12, attack: 3, minDamage: 4, maxDamage: 10,
      deathCause: 'Killed by a deserter from the northern war',
      loot: "Deserter's Brigandine",
    ),
    'blight_hound': Enemy(
      id: 'blight_hound',
      name: 'Blight Hound',
      intro: 'It was a sheepdog once. The grey has got into its eyes.',
      hp: 22, defense: 12, attack: 3, minDamage: 4, maxDamage: 10,
      deathCause: 'Torn apart by a blight hound',
      loot: "Blight-Hound Fang",
    ),
    'sea_raider': Enemy(
      id: 'sea_raider',
      name: 'Salt Sea Raider',
      intro: 'Tarred braids, a boarding axe, and the calm of long practice.',
      hp: 28, defense: 13, attack: 4, minDamage: 4, maxDamage: 10,
      deathCause: 'Killed by a raider from across the Salt Sea',
      loot: "Raider's Sea-Axe",
    ),
    'legion_soldier': Enemy(
      id: 'legion_soldier',
      name: 'Soldier of the Dark Legion',
      intro: 'It does not hurry, and it does not blink.',
      hp: 30, defense: 13, attack: 4, minDamage: 5, maxDamage: 11,
      deathCause: 'Fell in battle against the Dark Legion',
      loot: "Legion Black Blade",
    ),
  };
}
