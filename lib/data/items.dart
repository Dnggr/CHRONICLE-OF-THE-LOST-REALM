/// Everything a hero can carry. Gear goes in one of three slots and
/// changes a fight; supplies are used up; keepsakes mostly do nothing but
/// mean something. Scene JSON hands items out by name ("inventory_add"),
/// so the name is the id.
enum ItemSlot { weapon, armor, artifact, keepsake, supply }

/// What a piece of gear does besides its numbers. Two coats with the same
/// defence used to be the same coat.
enum Power {
  // Weapons, on top of what every weapon of the kind does.
  drinks('Each hit gives you 2 health back.'),
  breaker('Break does 5 more with it.'),
  names('You read the enemy more often: she wrote down how they all move.'),
  embers('What it cuts goes on burning, even if it has no blood.'),
  duellist('Parry a heavy blow and it cuts back for 4.'),
  // Armour.
  light('Easy to run in: you get away far more often.'),
  leather('You bleed for one turn, not three.'),
  padded('Heavy blows do a quarter less.'),
  pelt('Beasts bite for 3 less. They know what it is.'),
  steady('A feint cannot turn your guard all the way round.'),
  glancing('The first blow to find you in a fight does half.'),
  answering('Whoever hits your guard is hurt for 2.'),
  hands(
      'You start each fight with a point of focus, and salve gives back 10 more.'),
  // Off-hand.
  wall('A guard with it lets through a third less.'),
  mercy('Each blow you turn on your guard gives you 3 health back.'),
  head('You start each fight with a point of focus.'),
  margins('Your arts, great and small, do 3 more.'),
  bearing('Cowards run from you sooner, and more often.'),
  grudge('Under half your health, you hit for 3 more.'),
  sealed('You cannot be made to bleed.'),
  kindling('A clean opening sets them burning.'),
  rot('Break leaves a wound that will not close.'),
  door('Once a fight, the blow that would kill you leaves you at 1 health.'),
  // Keepsakes that do a little.
  luck('The first blow you miss in a fight, you get back at once as focus.'),
  medic('Salve gives back 10 more.'),
  homeward(
      'Once a fight, the blow that would kill you leaves you at 1 health.');

  final String text;
  const Power(this.text);
}

enum Rarity { common, fine, rare, legendary }

class Item {
  final String name;
  final ItemSlot slot;
  final Rarity rarity;

  /// Added to the hero's roll to hit, damage dealt, and the number an
  /// enemy must reach to hit the hero.
  final int hit;
  final int damage;
  final int defense;
  final String lore;
  final Power? power;

  const Item(
    this.name,
    this.slot,
    this.rarity,
    this.lore, {
    this.hit = 0,
    this.damage = 0,
    this.defense = 0,
    this.power,
  });

  /// How much it adds in a fight, to tell an upgrade from a sidegrade.
  int get worth => hit + damage + defense;

  /// Its picture, drawn by tool/item_icons.py under the same rule.
  String get asset =>
      'assets/images/items/${name.toLowerCase().replaceAll(RegExp('[^a-z0-9]+'), '_').replaceAll(RegExp(r'^_|_$'), '')}.png';

  /// Worn, not only carried.
  bool get isGear => slot != ItemSlot.keepsake && slot != ItemSlot.supply;

  /// The same thing with [level] rounds of a smith's work in it.
  Item worked(int level) => level == 0
      ? this
      : Item(name, slot, rarity, lore,
          hit: hit,
          damage: damage + (slot == ItemSlot.weapon ? level : 0),
          defense: defense + (slot == ItemSlot.weapon ? 0 : level),
          power: power);

  String get bonus => [
        if (hit != 0) '+$hit to hit',
        if (damage != 0) '+$damage damage',
        if (defense != 0) '+$defense defence',
      ].join(', ');
}

const _w = ItemSlot.weapon, _a = ItemSlot.armor, _t = ItemSlot.artifact;
const _k = ItemSlot.keepsake, _s = ItemSlot.supply;
const _c = Rarity.common, _f = Rarity.fine, _r = Rarity.rare;
const _l = Rarity.legendary;

class Items {
  /// Health back, in a fight or out.
  static const salve = 'Pot of Comfrey Salve';
  static const salveHeals = 30;

  /// The rest of what gets used up, each good for one moment.
  static const oil = 'Flask of Lamp Oil';
  static const lime = 'Pouch of Quicklime';
  static const smoke = 'Pitch Smoke-Pot';
  static const root = 'Bitterroot Draught';
  static const supplies = [salve, oil, lime, smoke, root];

  /// What it does in a fight, in the few words a button has room for.
  static const inFight = {
    salve: 'Health back, and the bleeding stops',
    oil: 'Burns now and for 3 turns, whatever it is made of',
    lime: 'In the eyes: it loses its turn',
    smoke: 'Gone. You get away for certain',
    root: '2 points of focus',
  };

  /// What the pedlar asks for one, in silver.
  static const prices = {salve: 8, oil: 7, lime: 6, smoke: 5, root: 9};

  /// What anybody gives for something second-hand.
  static int resale(Item item) => switch (item.rarity) {
        Rarity.common => 3,
        Rarity.fine => 8,
        Rarity.rare => 16,
        // Nobody on a road has the money, or the nerve.
        Rarity.legendary => 0,
      };

  /// What a smith asks for the next round of work, and how often it can be
  /// done before there is no more metal to improve.
  static const workMax = 3;
  static int workCost(int level) => 8 + 8 * level;

  static const all = <Item>[
    // Weapons
    Item('Iron Sword', _w, _c, 'Plain, straight, and yours.', damage: 1),
    Item('Twin Daggers', _w, _c, 'One to show, one to use.', hit: 1),
    Item('Hunting Bow', _w, _c,
        'It has fed you more often than it has saved you.',
        hit: 1),
    Item("Traveler's Staff", _w, _c, 'Good for hills, dogs and arguments.',
        defense: 1),
    Item('Wooden Wand', _w, _c, 'It stings more than it should.', damage: 1),
    Item('Notched Longsword', _w, _c,
        'Every notch is somebody who also had a sword.',
        damage: 1),
    Item('Travel-worn Spear', _w, _c,
        'The shaft has been replaced twice. The head never.',
        hit: 1),
    Item("Cutpurse's Knife", _w, _c, 'Short enough to hide in a sleeve.',
        hit: 1),
    Item('Levy Billhook', _w, _c,
        'A farm tool that went to war and came home hungry.',
        damage: 2),
    Item('Iron-Shod Cudgel', _w, _c, 'Persuasion, as tollkeepers practise it.',
        damage: 1, power: Power.breaker),
    Item('Fine Steel Dagger', _w, _f,
        'Court steel. It has opened more letters than men.',
        hit: 1, damage: 1, power: Power.duellist),
    Item('Heirloom Longbow', _w, _f, 'Strung by your grandmother, and hers.',
        hit: 2),
    Item('Dwarven War-Axe', _w, _f, 'Made to be handed down, not put down.',
        damage: 2),
    Item('Steel Longsword', _w, _f,
        'Bought, not inherited. It owes nobody anything.',
        hit: 1, damage: 1, power: Power.duellist),
    Item('Notched Falchion', _w, _f, "A bandit's blade, heavy at the tip.",
        damage: 2),
    Item("Raider's Sea-Axe", _w, _r,
        'Salt has eaten the haft. The edge is perfect.',
        hit: 1, damage: 2, power: Power.breaker),
    Item('Legion Black Blade', _w, _r, 'It takes no shine and gives none back.',
        hit: 2, damage: 1, power: Power.drinks),
    Item("Reckoner's Ledger-Knife", _w, _r,
        'Every notch on the grip is a name she brought in.',
        hit: 2, damage: 2, power: Power.names),
    Item('Scale-Edge of Skell Ridge', _w, _l,
        'A shed scale of the Skell dragon, ground to an edge. It is warm in the hand in any weather.',
        hit: 2, damage: 3, power: Power.embers),
    // Armor
    Item("Traveler's Cloak", _a, _c,
        'Thick enough to turn rain and a bad knife.',
        defense: 1, power: Power.light),
    Item('Boiled Leather Armor', _a, _c, 'It creaks. So do you.',
        defense: 1, power: Power.leather),
    Item('Padded Jack', _a, _c,
        'Twenty layers of linen and a smell of other people.',
        defense: 1, power: Power.padded),
    Item('Wolf-Pelt Mantle', _a, _f,
        'Grey, heavy, and badly cured. It still works.',
        defense: 2, power: Power.pelt),
    Item(
        "Guard's Mail Shirt", _a, _f, 'A hired man wore it. It was not enough.',
        defense: 2, power: Power.steady),
    Item('Riveted Mail Shirt', _a, _f, 'Every ring closed by hand.',
        defense: 2, power: Power.glancing),
    Item("Deserter's Brigandine", _a, _r,
        'Crown plates under the cloth, the badge picked off.',
        defense: 3, power: Power.answering),
    Item("The Carriers' Coat", _a, _l,
        'Stitched by forty hands on the Salt Road, a bell-felt lining and a name sewn inside that is yours.',
        hit: 1, defense: 4, power: Power.hands),
    // Off-hand: a shield, or whatever else the free hand holds.
    Item('Wooden Shield', _t, _c, 'Limewood. It has stopped one thing well.',
        defense: 2, power: Power.wall),
    Item('Holy Symbol', _t, _c, 'Worn smooth where a thumb goes.',
        defense: 1, power: Power.mercy),
    Item('Family Heirloom Ring', _t, _c, 'Too big for you. It always was.',
        hit: 1, power: Power.head),
    Item("Apprentice's Spellbook", _t, _c, 'Half theory, half margin notes.',
        damage: 1, power: Power.margins),
    Item('Signet Ring of House Aldric', _t, _f,
        'People stand differently when they see it.',
        hit: 1, defense: 1, power: Power.bearing),
    Item('Ashbound Clan Token', _t, _f,
        'Bone, burned at one end. The clan knows its own.',
        damage: 1, defense: 1, power: Power.grudge),
    Item('Cold Iron Ring (sealed)', _t, _r,
        'It keeps something in. That turns out to keep things out.',
        defense: 3, power: Power.sealed),
    Item('Sealed Ember Pendant', _t, _r, 'Still hot. It has never been lit.',
        damage: 3, power: Power.kindling),
    Item('Blight-Hound Fang', _t, _r, 'It does not rot. Nothing near it does.',
        hit: 2, defense: 1, power: Power.rot),
    Item('The Temple Hinge', _t, _l,
        'The last working thing from the Sun Temple door. What it closes stays closed.',
        damage: 2, defense: 3, power: Power.door),
    // Keepsakes
    // Supplies
    Item(salve, _s, _c,
        'It smells of ditches and works like a prayer. Gives back 30 health and stops bleeding, in a fight or out of one. One pot, one use.'),
    Item(oil, _s, _c,
        'Meant for a lamp. It is not fussy. Throw it: it burns now and goes on burning for three turns.'),
    Item(lime, _s, _c,
        'For mortar, and for graves. Thrown in the eyes, it buys you a whole turn.'),
    Item(smoke, _s, _c,
        'Pitch, wet straw and a short fuse. Nobody follows you out of it.'),
    Item(root, _s, _c,
        'It tastes like a slap. In a fight it clears the head: two points of focus. Out of one it takes the edge off: 8 health.'),
    // Keepsakes again
    Item("Orin's Hemmed White Band", _k, _r,
        'A medic\'s armband, hemmed by hand. It means: this one is to be told.',
        power: Power.medic),
    Item('Worn Waterskin', _k, _c,
        'It leaks at the seam you keep meaning to wax.'),
    Item('Pressed Silverleaf', _k, _c, 'From a tree older than the kingdom.'),
    Item('Lockpicks', _k, _c, 'A set of nine. You have names for them.'),
    Item('Quiver of Arrows', _k, _c, 'Goose-fletched, counted every night.'),
    Item('Token of a Borrowed Name', _k, _f,
        'The name on it is not yours. You answer to it.'),
    Item("Traveler's Whetstone", _k, _c,
        'Any edge, given time. While you carry a whetstone, your blows do 1 more damage.'),
    Item("Hendrik's Old Whetstone", _k, _f,
        'Hollowed by forty years of the same hand. While you carry a whetstone, your blows do 1 more damage.'),
    Item("Mira's Bark Splinter", _k, _f,
        'From her own door-post. Friend of this house: supper when you pass.'),
    Item("Corenna's Twelfth Clause", _k, _r,
        'One table long enough for everybody. Witnessed by a lamplighter and, by the hoof-print, a horse.'),
    Item("Hendrik's Iron Nail", _k, _f,
        'Hand-forged, square-headed, older than the fence it came out of. For luck, he said. Or for mending.',
        power: Power.luck),
    Item("Hendrik's Worn Toolkit", _k, _f,
        'He gave it to you himself. That is the difference.'),
    Item("Tibb's Horn Spoon", _k, _f, 'Carved for a child, kept by an adult.'),
    Item('Strip of Bell-Felt', _k, _f,
        'Cut from the muffle of the Salt Road bell.'),
    Item("Ilse's Grey Scarf", _k, _f,
        'It still smells of woodsmoke and vinegar.'),
    Item("Letter from a Glover's Apprentice", _k, _f,
        'Addressed to a man who was hanged before it came.'),
    Item("Quill's List of Things to Look For", _k, _f,
        'Most of it is crossed out. Not by you.'),
    Item("Wren's Twist of Wool", _k, _r,
        'Red, knotted three times. She said it was for getting home.',
        power: Power.homeward),
    Item('Half a Drawing of a Vineyard', _k, _r,
        'A house, rows, and in one corner, very small, a dog.'),
    Item("The King's Last Page", _k, _l,
        'The last thing King Aldric wrote, and he wrote it to nobody in particular.'),
    // The Reckoner's road (crossroads_reputation.json).
    Item('A Notice With Your Own Description', _k, _c,
        'The likeness is poor. The reward is not.'),
    Item('A Forged Note, for Practice', _k, _c,
        'The paper is tilted wrong. She said so herself.'),
    Item("Halla Wend's Receipt", _k, _c,
        'For one life, paid in full, in a careful hand.'),
    Item("Your Page, in Halla Wend's Hand", _k, _f,
        'Everything she knows about you fits on one side.'),
    Item("A Sealed Page in Halla Wend's Hand", _k, _f,
        'The wax is whole. Whatever it says is still waiting.'),
    Item("An Opened Page in Halla Wend's Hand", _k, _f,
        'You read it. You cannot unread it.'),
    Item("Forty Pages in Halla Wend's Hand", _k, _r,
        'Forty names, each with a price, none of them crossed out.'),
    Item("Halla Wend's Ledger", _k, _r,
        'Somebody ought to know what was in it. Now somebody does.'),
    Item("The Reckoner's List of the East", _k, _r,
        'Towns you have not seen yet, already counted.'),
    Item("Reckoner's Countersign", _k, _r,
        'A seal on a cord. Doors open for it that should not.'),
    // The heroines' routes (harem_routes.json).
    Item('Ember of the Vale Barn', _k, _r,
        "Rhosyn's coal in a lidded pot. Blow on it and it remembers."),
    Item("The Corsair's Captive Heart, Part the Sixth", _k, _f,
        'A penny romance, much read, with one page folded down.'),
    Item('Articles of Household, Signed', _k, _l,
        'Four copies, every clause initialled. It means: stay.'),
  ];

  static final _byName = {for (final item in all) item.name: item};

  /// Anything a scene hands out that is not listed is a plain keepsake.
  static Item byName(String name) =>
      _byName[name] ??
      Item(name, ItemSlot.keepsake, Rarity.common,
          'You could not say why you kept it.');
}
