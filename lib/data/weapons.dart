/// What a weapon is, from its name, and what that changes in a fight.
enum Hold {
  fist('Bare hands', 'Nothing between you and it.'),
  sword('Sword', 'Answers a blow: a strike made after a guard does 3 more.'),
  falchion(
      'Falchion', 'Answers a blow: a strike made after a guard does 3 more.'),
  dagger('Knife',
      'Finds gaps: strikes true on 18, 19 or 20, and leaves them bleeding.'),
  axe('Axe', 'Bites through a set guard as if it were not there.'),
  billhook('Billhook', 'Hooks a set guard aside.'),
  club('Club', 'Rattles bones: one hit in four leaves them off balance.'),
  spear('Spear',
      'Keeps them at length: strike into a heavy blow and it lands at half.'),
  halberd('Halberd',
      'Keeps them at length: strike into a heavy blow and it lands at half.'),
  bow('Bow',
      'The first arrow of a fight does not miss. Shooting at a set guard is safe.'),
  staff('Staff', 'Long and patient: your guard lets less through.'),
  wand('Wand', 'Light goes round a set guard, and is safe to throw at one.'),
  chain('Chain', 'Wide, slow, and hard to like.');

  final String label;

  /// Said in the pack and in the fight.
  final String trait;
  const Hold(this.label, this.trait);

  /// Kills from where the hero stands.
  bool get ranged => this == bow || this == wand || this == staff;

  static Hold of(String? weapon) {
    final w = (weapon ?? '').toLowerCase();
    bool has(String s) => w.contains(s);
    if (w.isEmpty) return fist;
    if (has('bow')) return bow;
    if (has('wand')) return wand;
    if (has('staff')) return staff;
    if (has('dagger') || has('knife')) return dagger;
    if (has('halberd')) return halberd;
    if (has('spear') || has('pike')) return spear;
    if (has('billhook')) return billhook;
    if (has('axe')) return axe;
    if (has('cudgel') || has('club') || has('mace')) return club;
    if (has('falchion')) return falchion;
    return sword;
  }
}
