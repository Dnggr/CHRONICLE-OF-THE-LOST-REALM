/// Everything a hero can carry. Gear goes in one of three slots and
/// changes a fight; keepsakes do nothing but mean something. Scene JSON
/// hands items out by name ("inventory_add"), so the name is the id.
enum ItemSlot { weapon, armor, artifact, keepsake }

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

  const Item(
    this.name,
    this.slot,
    this.rarity,
    this.lore, {
    this.hit = 0,
    this.damage = 0,
    this.defense = 0,
  });

  /// How much it adds in a fight, to tell an upgrade from a sidegrade.
  int get worth => hit + damage + defense;

  String get bonus => [
        if (hit != 0) '+$hit to hit',
        if (damage != 0) '+$damage damage',
        if (defense != 0) '+$defense defence',
      ].join(', ');
}

const _w = ItemSlot.weapon, _a = ItemSlot.armor, _t = ItemSlot.artifact;
const _k = ItemSlot.keepsake;
const _c = Rarity.common, _f = Rarity.fine, _r = Rarity.rare;
const _l = Rarity.legendary;

class Items {
  /// The one thing that gets used up: health back, in a fight or out.
  static const salve = 'Pot of Comfrey Salve';
  static const salveHeals = 30;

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
        damage: 1),
    Item('Fine Steel Dagger', _w, _f,
        'Court steel. It has opened more letters than men.',
        hit: 1, damage: 1),
    Item('Heirloom Longbow', _w, _f, 'Strung by your grandmother, and hers.',
        hit: 2),
    Item('Dwarven War-Axe', _w, _f, 'Made to be handed down, not put down.',
        damage: 2),
    Item('Steel Longsword', _w, _f,
        'Bought, not inherited. It owes nobody anything.',
        hit: 1, damage: 1),
    Item('Notched Falchion', _w, _f, "A bandit's blade, heavy at the tip.",
        damage: 2),
    Item("Raider's Sea-Axe", _w, _r,
        'Salt has eaten the haft. The edge is perfect.',
        hit: 1, damage: 2),
    Item('Legion Black Blade', _w, _r, 'It takes no shine and gives none back.',
        hit: 2, damage: 1),
    Item("Reckoner's Ledger-Knife", _w, _r,
        'Every notch on the grip is a name she brought in.',
        hit: 2, damage: 2),
    Item('Scale-Edge of Skell Ridge', _w, _l,
        'A shed scale of the Skell dragon, ground to an edge. It is warm in the hand in any weather.',
        hit: 2, damage: 3),
    // Armor
    Item("Traveler's Cloak", _a, _c,
        'Thick enough to turn rain and a bad knife.',
        defense: 1),
    Item('Boiled Leather Armor', _a, _c, 'It creaks. So do you.', defense: 1),
    Item('Padded Jack', _a, _c,
        'Twenty layers of linen and a smell of other people.',
        defense: 1),
    Item('Wolf-Pelt Mantle', _a, _f,
        'Grey, heavy, and badly cured. It still works.',
        defense: 2),
    Item(
        "Guard's Mail Shirt", _a, _f, 'A hired man wore it. It was not enough.',
        defense: 2),
    Item('Riveted Mail Shirt', _a, _f, 'Every ring closed by hand.',
        defense: 2),
    Item("Deserter's Brigandine", _a, _r,
        'Crown plates under the cloth, the badge picked off.',
        defense: 3),
    Item("The Carriers' Coat", _a, _l,
        'Stitched by forty hands on the Salt Road, a bell-felt lining and a name sewn inside that is yours.',
        hit: 1, defense: 4),
    // Off-hand: a shield, or whatever else the free hand holds.
    Item('Wooden Shield', _t, _c, 'Limewood. It has stopped one thing well.',
        defense: 2),
    Item('Holy Symbol', _t, _c, 'Worn smooth where a thumb goes.', defense: 1),
    Item('Family Heirloom Ring', _t, _c, 'Too big for you. It always was.',
        hit: 1),
    Item("Apprentice's Spellbook", _t, _c, 'Half theory, half margin notes.',
        damage: 1),
    Item('Signet Ring of House Aldric', _t, _f,
        'People stand differently when they see it.',
        hit: 1, defense: 1),
    Item('Ashbound Clan Token', _t, _f,
        'Bone, burned at one end. The clan knows its own.',
        damage: 1, defense: 1),
    Item('Cold Iron Ring (sealed)', _t, _r,
        'It keeps something in. That turns out to keep things out.',
        defense: 3),
    Item('Sealed Ember Pendant', _t, _r, 'Still hot. It has never been lit.',
        damage: 3),
    Item('Blight-Hound Fang', _t, _r, 'It does not rot. Nothing near it does.',
        hit: 2, defense: 1),
    Item('The Temple Hinge', _t, _l,
        'The last working thing from the Sun Temple door. What it closes stays closed.',
        damage: 2, defense: 3),
    // Keepsakes
    Item(salve, _k, _c,
        'It smells of ditches and works like a prayer. Gives back 30 health and stops bleeding, in a fight or out of one. One pot, one use.'),
    Item("Orin's Hemmed White Band", _k, _r,
        'A medic\'s armband, hemmed by hand. It means: this one is to be told.'),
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
        'Hand-forged, square-headed, older than the fence it came out of. For luck, he said. Or for mending.'),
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
        'Red, knotted three times. She said it was for getting home.'),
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
