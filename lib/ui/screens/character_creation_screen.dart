import 'dart:math';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/archetypes.dart';
import '../../data/backgrounds.dart';
import '../../data/equipment_kits.dart';
import '../../data/portraits.dart';
import '../../data/traits.dart';
import '../../engine/game_controller.dart';
import '../pictures.dart';
import '../pixel.dart';
import '../pixel_icons.dart';

/// Making a hero, in four short steps: where you come from, who you are,
/// what shaped you, and what you are good at. It was one long form of
/// dropdowns with the most important choice (origin) halfway down, a
/// 12-point pool to spend by hand, and a Wizard's kit picked for every
/// hero; now each step is one screen of cards, the origin comes first,
/// and the stats and kit start on a sensible suggestion for that origin.
class CharacterCreationScreen extends StatefulWidget {
  const CharacterCreationScreen({super.key});

  @override
  State<CharacterCreationScreen> createState() =>
      _CharacterCreationScreenState();
}

const _statOrder = [
  'strength',
  'dexterity',
  'constitution',
  'intelligence',
  'wisdom',
  'charisma',
];
const _short = {
  'strength': 'STR',
  'dexterity': 'DEX',
  'constitution': 'CON',
  'intelligence': 'INT',
  'wisdom': 'WIS',
  'charisma': 'CHA',
};
const _what = {
  'strength': 'Lifting, breaking, hitting hard',
  'dexterity': 'Quick hands and feet, dodging',
  'constitution': 'Enduring wounds, cold and hunger',
  'intelligence': 'Reading, reckoning, remembering',
  'wisdom': 'Noticing, judging people and danger',
  'charisma': 'Persuading, leading, lying well',
};
const _base = 8, _max = 15, _pool = 12;

/// Ways to spend the 12 points, all of them in full.
const _presets = <String, Map<String, int>>{
  'Balanced': {
    'strength': 2,
    'dexterity': 2,
    'constitution': 2,
    'intelligence': 2,
    'wisdom': 2,
    'charisma': 2,
  },
  'Mighty': {'strength': 6, 'constitution': 4, 'dexterity': 2},
  'Nimble': {'dexterity': 6, 'wisdom': 2, 'constitution': 2, 'charisma': 2},
  'Clever': {'intelligence': 6, 'wisdom': 4, 'charisma': 2},
  'Silver-tongued': {'charisma': 6, 'wisdom': 3, 'intelligence': 3},
};

/// What suits each origin: stats, kit and face, used until the player
/// chooses otherwise.
const _suggested = <String, (String, String, String)>{
  'wanderer': ('Nimble', 'ranger', 'p_wanderer'),
  'civilian': ('Silver-tongued', 'pilgrim', 'p_archer'),
  'royal_heir': ('Silver-tongued', 'warrior', 'p_noble'),
  'elf': ('Clever', 'ranger', 'p_mage'),
  'dwarf': ('Mighty', 'warrior', 'p_beast'),
  'vampire': ('Nimble', 'rogue', 'p_rogue'),
  'mercenary': ('Mighty', 'warrior', 'p_swordsman'),
  'orc': ('Mighty', 'warrior', 'p_orc'),
  'demon': ('Silver-tongued', 'wizard', 'p_demon'),
};

/// Names for a hero left unnamed. None of them belongs to anyone in the
/// story, so the hero is never mistaken for an NPC on the page.
const _names = [
  'Kestrel',
  'Rowan',
  'Wynn',
  'Sabine',
  'Ysolt',
  'Linnet',
  'Briony',
  'Tobin',
  'Mareth',
  'Lark',
  'Doran',
  'Elspeth',
  'Wilmot',
  'Gideon',
  'Hester',
  'Rook',
  'Cressida',
  'Alder',
  'Juniper',
  'Ottilie',
  'Ambrose',
  'Merrit',
  'Ivo',
  'Rosamund',
  'Bastian',
  'Oriel',
];

const _steps = ['Origin', 'Who', 'Past', 'Strengths'];

class _CharacterCreationScreenState extends State<CharacterCreationScreen> {
  final _nameController = TextEditingController();
  final _scroll = ScrollController();
  int _step = 0;

  Archetype? _archetype;
  String _gender = 'Female';
  String? _portraitId;
  Background _background = Backgrounds.all.first;
  Trait _trait = Traits.all.first;
  EquipmentKit? _kit;
  String? _preset;
  Map<String, int>? _points; // spent on top of the base, per stat

  // What the player has chosen by hand; the suggestions stop there.
  bool _pickedFace = false, _pickedKit = false, _pickedStats = false;

  @override
  void dispose() {
    _nameController.dispose();
    _scroll.dispose();
    super.dispose();
  }

  (String, String, String) get _hint =>
      _suggested[_archetype?.id] ?? ('Balanced', 'warrior', 'p_wanderer');

  String get _face => _portraitId ?? _hint.$3;
  EquipmentKit get _equipment =>
      _kit ??
      EquipmentKits.all.firstWhere((k) => k.id == _hint.$2,
          orElse: () => EquipmentKits.all.first);
  Map<String, int> get _spent => _points ?? _presets[_hint.$1]!;
  int get _left => _pool - _spent.values.fold(0, (a, b) => a + b);

  int _bonus(String stat) =>
      (_archetype?.attributeBonuses[stat] ?? 0) +
      (_background.attributeKey == stat ? _background.attributeBonus : 0) +
      (_trait.attributeBonuses[stat] ?? 0);

  void _chooseOrigin(Archetype a) => setState(() {
        _archetype = a;
        if (!_pickedFace) _portraitId = null;
        if (!_pickedKit) _kit = null;
        if (!_pickedStats) {
          _points = null;
          _preset = null;
        }
      });

  void _usePreset(String name) => setState(() {
        _preset = name;
        _points = Map.of(_presets[name]!);
        _pickedStats = true;
      });

  void _nudge(String stat, int by) {
    final now = Map.of(_spent);
    final v = (now[stat] ?? 0) + by;
    if (v < 0 || _base + v > _max || (by > 0 && _left <= 0)) return;
    setState(() {
      now[stat] = v;
      _points = now;
      _preset = null;
      _pickedStats = true;
    });
  }

  void _go(int step) {
    setState(() => _step = step);
    if (_scroll.hasClients) _scroll.jumpTo(0);
  }

  void _begin(GameController controller) {
    final name = _nameController.text.trim();
    controller.beginRun(
      name: name.isEmpty ? _names[Random().nextInt(_names.length)] : name,
      gender: _gender,
      portraitId: _face,
      archetype: _archetype!,
      background: _background,
      trait: _trait,
      equipmentKit: _equipment,
      baseAttributes: {
        for (final s in _statOrder) s: _base + (_spent[s] ?? 0),
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final controller = context.read<GameController>();
    final c = Px.of(context);
    final last = _step == _steps.length - 1;
    final canGo = _step > 0 || _archetype != null;

    return Scaffold(
      backgroundColor: c.page,
      body: SafeArea(
        child: Column(
          children: [
            _Header(
              step: _step,
              onBack:
                  _step == 0 ? controller.goToMainMenu : () => _go(_step - 1),
              onJump: (i) {
                if (i < _step || _archetype != null) _go(i);
              },
            ),
            Expanded(
              child: ListView(
                controller: _scroll,
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                children: switch (_step) {
                  0 => _originStep(c),
                  1 => _whoStep(c),
                  2 => _pastStep(c),
                  _ => _strengthStep(c),
                },
              ),
            ),
            Container(
              decoration: BoxDecoration(
                color: c.panel,
                border: Border(top: BorderSide(color: c.text, width: Px.unit)),
              ),
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      _archetype == null
                          ? 'Choose where you come from.'
                          : _summary(),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Px.body(13, c.muted, height: 1.3),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Opacity(
                    opacity: canGo ? 1 : 0.4,
                    child: PxButton(
                      onTap: !canGo
                          ? null
                          : last
                              ? () => _begin(controller)
                              : () => _go(_step + 1),
                      fill: last ? Px.gold : c.page,
                      border: c.text,
                      padding: const EdgeInsets.symmetric(
                          horizontal: 18, vertical: 12),
                      child: Text(
                        last ? 'BEGIN' : 'NEXT',
                        style: Px.title(14, last ? Px.ink : c.text),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  String _summary() {
    final name = _nameController.text.trim();
    return [
      if (name.isNotEmpty) name,
      _archetype!.displayName,
      if (_step >= 2) _background.displayName,
      if (_step >= 3) _equipment.displayName,
    ].join(' · ');
  }

  // ---------------------------------------------------------------- steps

  List<Widget> _originStep(
          ({Color page, Color panel, Color text, Color muted}) c) =>
      [
        const _Lead('Where do you come from?',
            'Your origin decides how the world greets you, and which story you begin in.'),
        for (final a in Archetypes.all)
          _Pick(
            selected: _archetype?.id == a.id,
            onTap: () => _chooseOrigin(a),
            leading: Portrait(_suggested[a.id]?.$3 ?? 'p_wanderer', size: 52),
            title: a.displayName,
            subtitle: a.tagline,
            detail: [
              if (a.perkSummary.isNotEmpty) a.perkSummary,
              if (a.startingInventory.isNotEmpty)
                'Carries: ${a.startingInventory.join(', ')}',
            ].join('\n'),
            more: _archetype?.id == a.id ? a.description : null,
          ),
      ];

  List<Widget> _whoStep(
          ({Color page, Color panel, Color text, Color muted}) c) =>
      [
        const _Lead('Who are you?',
            'A name for the Chronicle, and a face to go with it.'),
        const _Label('Name'),
        Row(
          children: [
            Expanded(
              child: PxBox(
                fill: c.panel,
                border: c.text,
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 2),
                child: TextField(
                  controller: _nameController,
                  onChanged: (_) => setState(() {}),
                  textCapitalization: TextCapitalization.words,
                  style: Px.body(18, c.text),
                  decoration: InputDecoration(
                    border: InputBorder.none,
                    hintText: 'Leave blank for a name from the road',
                    hintStyle: Px.body(15, c.muted),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 8),
            Semantics(
              label: 'Random name',
              child: PxButton(
                onTap: () => setState(() => _nameController.text =
                    _names[Random().nextInt(_names.length)]),
                fill: c.page,
                border: c.text,
                padding: const EdgeInsets.all(12),
                child: PxIcon(PxGlyph.die, color: c.text, size: 20),
              ),
            ),
          ],
        ),
        const _Label('You are'),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final g in const ['Female', 'Male', 'Nonbinary'])
              _Chip(g,
                  selected: _gender == g,
                  onTap: () => setState(() => _gender = g)),
          ],
        ),
        const _Label('Face'),
        Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            for (final p in Portraits.all)
              Semantics(
                button: true,
                selected: _face == p.id,
                label: 'Portrait ${p.id.substring(2)}',
                child: GestureDetector(
                  onTap: () => setState(() {
                    _portraitId = p.id;
                    _pickedFace = true;
                  }),
                  child: Container(
                    padding: const EdgeInsets.all(Px.unit),
                    color: _face == p.id ? Px.gold : Colors.transparent,
                    child: Opacity(
                      opacity: _face == p.id ? 1 : 0.75,
                      child: Portrait(p.id, size: 64),
                    ),
                  ),
                ),
              ),
          ],
        ),
      ];

  List<Widget> _pastStep(
          ({Color page, Color panel, Color text, Color muted}) c) =>
      [
        const _Lead('What shaped you?',
            'Where you grew up, and the one thing you were always good at.'),
        const _Label('Upbringing'),
        for (final b in Backgrounds.all)
          _Pick(
            selected: _background.id == b.id,
            onTap: () => setState(() => _background = b),
            title: b.displayName,
            subtitle: b.description,
            detail: b.perkSummary,
          ),
        const _Label('Gift'),
        for (final t in Traits.all)
          _Pick(
            selected: _trait.id == t.id,
            onTap: () => setState(() => _trait = t),
            title: t.displayName,
            subtitle: t.description,
            detail: t.perkSummary,
          ),
      ];

  List<Widget> _strengthStep(
          ({Color page, Color panel, Color text, Color muted}) c) =>
      [
        const _Lead('What are you good at?',
            'Pick a shape, then adjust. Checks in the story roll a d20 plus these.'),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final name in _presets.keys)
              _Chip(
                name,
                selected: (_preset ?? (_pickedStats ? null : _hint.$1)) == name,
                onTap: () => _usePreset(name),
              ),
          ],
        ),
        const SizedBox(height: 6),
        Text(
            'Suits a ${_archetype?.displayName ?? 'hero'}: '
            '${_hint.$1}, with the ${_equipment.id == _hint.$2 ? '' : 'suggested '}'
            '${EquipmentKits.all.firstWhere((k) => k.id == _hint.$2).displayName} kit.',
            style: Px.body(12, c.muted)),
        const SizedBox(height: 12),
        PxBox(
          fill: c.panel,
          border: c.text,
          padding: const EdgeInsets.fromLTRB(12, 8, 8, 8),
          child: Column(
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                        'Points left. Green numbers include your origin, '
                        'upbringing and gift.',
                        style: Px.body(13, c.muted, height: 1.3)),
                  ),
                  const SizedBox(width: 12),
                  Text('$_left',
                      style:
                          Px.title(16, _left == 0 ? Px.verdigris : Px.oxblood)),
                  const SizedBox(width: 8),
                ],
              ),
              for (final s in _statOrder) _statRow(s, c),
            ],
          ),
        ),
        const _Label('Starting kit'),
        for (final k in EquipmentKits.all)
          _Pick(
            selected: _equipment.id == k.id,
            onTap: () => setState(() {
              _kit = k;
              _pickedKit = true;
            }),
            title: k.displayName,
            subtitle: k.description,
            detail: k.items.join(', '),
          ),
      ];

  Widget _statRow(
      String s, ({Color page, Color panel, Color text, Color muted}) c) {
    final raw = _base + (_spent[s] ?? 0);
    final bonus = _bonus(s);
    final total = raw + bonus;
    final mod = ((total - 10) / 2).floor();
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          SizedBox(
            width: 44,
            child: Text(_short[s]!, style: Px.title(14, c.text)),
          ),
          Expanded(
            child: Text(_what[s]!,
                style: Px.body(12, c.muted, height: 1.2), maxLines: 2),
          ),
          _Step(icon: PxGlyph.minus, onTap: () => _nudge(s, -1)),
          SizedBox(
            width: 58,
            child: Column(
              children: [
                Text('$total',
                    style: Px.title(
                        17,
                        bonus > 0
                            ? Px.verdigris
                            : bonus < 0
                                ? Px.oxblood
                                : c.text)),
                Text(
                  'roll ${mod >= 0 ? '+' : ''}$mod',
                  style: Px.body(10, c.muted, height: 1.1),
                ),
              ],
            ),
          ),
          _Step(icon: PxGlyph.plus, onTap: () => _nudge(s, 1)),
        ],
      ),
    );
  }
}

// ------------------------------------------------------------- widgets

class _Header extends StatelessWidget {
  final int step;
  final VoidCallback onBack;
  final ValueChanged<int> onJump;

  const _Header(
      {required this.step, required this.onBack, required this.onJump});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Container(
      decoration: BoxDecoration(
        color: c.panel,
        border: Border(bottom: BorderSide(color: c.text, width: Px.unit)),
      ),
      padding: const EdgeInsets.fromLTRB(4, 4, 16, 10),
      child: Column(
        children: [
          Row(
            children: [
              IconButton(
                icon: PxIcon(PxGlyph.back, size: 18, color: c.text),
                tooltip: step == 0 ? 'Back to menu' : 'Back',
                onPressed: onBack,
              ),
              Expanded(
                child: Text('A New Hero',
                    style: Px.title(17, c.text), textAlign: TextAlign.center),
              ),
              const SizedBox(width: 48),
            ],
          ),
          Padding(
            padding: const EdgeInsets.only(left: 12),
            child: Row(
              children: [
                for (var i = 0; i < _steps.length; i++)
                  Expanded(
                    child: Semantics(
                      button: true,
                      selected: i == step,
                      label: 'Step ${i + 1}: ${_steps[i]}',
                      child: GestureDetector(
                        onTap: () => onJump(i),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 2),
                          child: Column(
                            children: [
                              Container(
                                height: Px.unit * 2,
                                color: i <= step
                                    ? Px.gold
                                    : c.text.withValues(alpha: 0.2),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                _steps[i].toUpperCase(),
                                style:
                                    Px.title(10, i == step ? c.text : c.muted),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Lead extends StatelessWidget {
  final String title;
  final String line;
  const _Lead(this.title, this.line);

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: 8, bottom: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: Px.title(20, c.text)),
          const SizedBox(height: 4),
          Text(line, style: Px.body(15, c.muted, height: 1.35)),
        ],
      ),
    );
  }
}

class _Label extends StatelessWidget {
  final String text;
  const _Label(this.text);

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 18, bottom: 8),
        child:
            Text(text.toUpperCase(), style: Px.title(12, Px.of(context).muted)),
      );
}

/// A selectable card: one of several choices, the chosen one gilded.
class _Pick extends StatelessWidget {
  final bool selected;
  final VoidCallback onTap;
  final Widget? leading;
  final String title;
  final String subtitle;
  final String detail;
  final String? more;

  const _Pick({
    required this.selected,
    required this.onTap,
    required this.title,
    required this.subtitle,
    this.detail = '',
    this.leading,
    this.more,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Semantics(
        selected: selected,
        child: PxButton(
          onTap: onTap,
          pressed: selected,
          fill: selected
              ? Color.alphaBlend(Px.gold.withValues(alpha: 0.45), c.page)
              : c.panel,
          border: selected ? Px.gold : c.text,
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (leading != null) ...[leading!, const SizedBox(width: 12)],
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                            child: Text(title, style: Px.title(15, c.text))),
                        if (selected)
                          PxIcon(PxGlyph.check, size: 16, color: c.text),
                      ],
                    ),
                    const SizedBox(height: 2),
                    Text(subtitle,
                        style: Px.body(14, c.text, height: 1.3)
                            .copyWith(fontStyle: FontStyle.italic)),
                    if (detail.isNotEmpty) ...[
                      const SizedBox(height: 4),
                      Text(detail,
                          style: Px.body(13, Px.verdigris,
                              weight: FontWeight.w600, height: 1.3)),
                    ],
                    if (more != null) ...[
                      const SizedBox(height: 6),
                      Text(more!, style: Px.body(14, c.text, height: 1.35)),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Chip extends StatelessWidget {
  final String text;
  final bool selected;
  final VoidCallback onTap;
  const _Chip(this.text, {required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Semantics(
      selected: selected,
      child: PxButton(
        onTap: onTap,
        pressed: selected,
        fill: selected ? Px.gold : c.panel,
        border: c.text,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
        child: Text(text,
            style: Px.body(15, selected ? Px.ink : c.text,
                weight: FontWeight.w600, height: 1.1)),
      ),
    );
  }
}

class _Step extends StatelessWidget {
  final PxGlyph icon;
  final VoidCallback onTap;
  const _Step({required this.icon, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Semantics(
      label: icon == PxGlyph.plus ? 'Raise' : 'Lower',
      child: PxButton(
        onTap: onTap,
        fill: c.page,
        border: c.text,
        padding: const EdgeInsets.all(6),
        child: PxIcon(icon, size: 14, color: c.text),
      ),
    );
  }
}
