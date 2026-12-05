/// The faces a player can pick for their hero. Each id is a file in
/// assets/images/portraits/, rendered by tool/make_art.py.
class PortraitOption {
  final String id;
  const PortraitOption(this.id);
}

class Portraits {
  static const List<PortraitOption> all = [
    PortraitOption('p_swordsman'),
    PortraitOption('p_archer'),
    PortraitOption('p_mage'),
    PortraitOption('p_rogue'),
    PortraitOption('p_noble'),
    PortraitOption('p_beast'),
    PortraitOption('p_mystic'),
    PortraitOption('p_wanderer'),
    PortraitOption('p_orc'),
    PortraitOption('p_demon'),
  ];
}
