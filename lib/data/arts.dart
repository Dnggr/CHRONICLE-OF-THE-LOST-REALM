/// What each origin can do that nobody else can, once a fight has given
/// them the focus for it.
enum Art {
  wanderer('Road-Sense',
      'A strike that cannot miss, and you are gone before the answer.'),
  civilian('Too Stubborn to Die',
      'The worse you are hurt, the harder this hits. Gives a little blood back.'),
  royalHeir(
      'Kneel', 'It loses its turn, and stands open for your next strike.'),
  elf('Three Breaths', 'Three blows before it has finished blinking.'),
  dwarf('Under the Mountain',
      'A sure blow, and the next two that find you find stone.'),
  vampire('The Red Tithe', 'A deep wound. What it loses, you keep.'),
  mercenary('Company Manners',
      'Grit in the eyes, a boot, a blade. It loses its turn and bleeds.'),
  orc('Ashbound Roar', 'For three turns you hit far harder and it dares less.'),
  demon('Borrowed Fire', 'It burns. So do you, a little.');

  final String label;
  final String hint;
  const Art(this.label, this.hint);

  static Art of(List<String> origins) {
    for (final tag in origins) {
      if (tag == 'royal_heir') return royalHeir;
      for (final art in values) {
        if (art.name == tag) return art;
      }
    }
    return wanderer;
  }
}
