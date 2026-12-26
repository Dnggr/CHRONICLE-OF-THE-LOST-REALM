import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../engine/game_controller.dart';
import '../../data/edges.dart';
import '../../engine/settings_controller.dart';
import '../page_themes.dart';
import '../pixel.dart';
import '../pixel_icons.dart';

/// Preferences, in the game's own look: eight pages shown as swatches,
/// text size with a live sample of story text, sound, and a reset that
/// has to be typed out, because it erases the Chronicle of every hero.
class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<SettingsController>();
    final settings = controller.settings;
    final c = Px.of(context);

    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
        children: [
          _Section(
            title: 'Reading',
            children: [
              Text('Page', style: Px.body(15, c.text, weight: FontWeight.w600)),
              const SizedBox(height: 8),
              // Two by two; one column when the text is very large.
              LayoutBuilder(builder: (context, box) {
                final wide = box.maxWidth >= 280 && settings.textScale < 1.25;
                final width = wide ? (box.maxWidth - 10) / 2 : box.maxWidth;
                return Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  children: [
                    for (final look in PageTheme.all)
                      SizedBox(
                        width: width,
                        child: _Swatch(
                          look: look,
                          selected: settings.pageTheme == look.id,
                          onTap: () => controller.setPageTheme(look.id),
                        ),
                      ),
                  ],
                );
              }),
              const SizedBox(height: 18),
              _SliderRow(
                label: 'Text size',
                value: settings.textScale,
                min: 0.85,
                max: 1.3,
                divisions: 9,
                shown: '${(settings.textScale * 100).round()}%',
                onChanged: controller.setTextScale,
              ),
              const SizedBox(height: 8),
              // The sample is drawn at the chosen size, whatever the app's
              // current scale, so the slider shows what it will do.
              MediaQuery(
                data: MediaQuery.of(context).copyWith(
                    textScaler: TextScaler.linear(settings.textScale)),
                child: PxBox(
                  fill: c.page,
                  border: c.text.withValues(alpha: 0.4),
                  child: Text(
                    'The rain has gone through, and the Salt Road steams. '
                    'A mile on, it splits at an old stone marker.',
                    style: Px.body(17, c.text, height: 1.45),
                  ),
                ),
              ),
            ],
          ),
          _Section(
            title: 'Sound',
            children: [
              _SliderRow(
                label: 'Music',
                icon: PxGlyph.note,
                value: settings.musicVolume,
                divisions: 10,
                shown: _volume(settings.musicVolume),
                onChanged: controller.setMusicVolume,
              ),
              const SizedBox(height: 10),
              _SliderRow(
                label: 'Effects',
                icon: PxGlyph.speaker,
                value: settings.sfxVolume,
                divisions: 10,
                shown: _volume(settings.sfxVolume),
                onChanged: controller.setSfxVolume,
              ),
            ],
          ),
          _Section(
            title: 'Play',
            children: [
              Text('Fights',
                  style: Px.body(15, c.text, weight: FontWeight.w600)),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final trial in Trial.values)
                    PxButton(
                      key: ValueKey('trial_${trial.name}'),
                      onTap: () => controller.setTrial(trial),
                      fill: controller.trial == trial ? Px.gold : c.panel,
                      border: c.text,
                      child: Text(trial.label,
                          style: Px.body(
                              14, controller.trial == trial ? Px.ink : c.text,
                              weight: FontWeight.w600)),
                    ),
                ],
              ),
              const SizedBox(height: 8),
              Text(controller.trial.line,
                  style: Px.body(14, c.muted, height: 1.35)),
              const SizedBox(height: 14),
              _Toggle(
                label: 'Show the dice',
                line: 'After a check, show the roll: "14 + 2 = 16 against 12".',
                value: settings.showRollBanner,
                onChanged: controller.setShowRollBanner,
              ),
            ],
          ),
          _Section(
            title: 'About',
            children: [
              Text(
                'Chronicle of the Lost Realm. Music, sound and pictures were '
                'made for this game. Fonts are used under the SIL Open Font '
                'Licence.',
                style: Px.body(14, c.muted, height: 1.4),
              ),
              const SizedBox(height: 10),
              Align(
                alignment: Alignment.centerLeft,
                child: PxButton(
                  onTap: () => showLicensePage(
                      context: context,
                      applicationName: 'Chronicle of the Lost Realm'),
                  fill: c.page,
                  border: c.text,
                  padding:
                      const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                  child: Text('LICENCES', style: Px.title(12, c.text)),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          PxBox(
            fill: c.panel,
            border: c.bad,
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('FORGET EVERYTHING', style: Px.title(13, c.bad)),
                const SizedBox(height: 6),
                Text(
                  'Erases the hero on the road now and every fallen hero in '
                  'the Chronicle. It cannot be undone.',
                  style: Px.body(14, c.text, height: 1.4),
                ),
                const SizedBox(height: 10),
                PxButton(
                  onTap: () => _confirmReset(context),
                  fill: Px.oxblood,
                  border: c.text,
                  padding:
                      const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                  child:
                      Text('RESET THE WORLD', style: Px.title(12, Px.vellum)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  static String _volume(double v) => v == 0 ? 'Off' : '${(v * 100).round()}%';

  Future<void> _confirmReset(BuildContext context) async {
    final game = context.read<GameController>();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => const _ResetDialog(),
    );
    if (confirmed == true) {
      await game.resetWorld();
      if (context.mounted) {
        Navigator.of(context).popUntil((route) => route.isFirst);
      }
    }
  }
}

/// Asks the player to type FORGET before the world is wiped.
class _ResetDialog extends StatefulWidget {
  const _ResetDialog();

  @override
  State<_ResetDialog> createState() => _ResetDialogState();
}

class _ResetDialogState extends State<_ResetDialog> {
  final _typed = TextEditingController();

  @override
  void dispose() {
    _typed.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final ready = _typed.text.trim().toUpperCase() == 'FORGET';
    return AlertDialog(
      title: Text('Reset the world?', style: Px.title(17, c.text)),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Your current hero and the whole Chronicle of the fallen will '
            'be gone. Type FORGET to confirm.',
            style: Px.body(15, c.text, height: 1.4),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _typed,
            autofocus: true,
            onChanged: (_) => setState(() {}),
            textCapitalization: TextCapitalization.characters,
            style: Px.body(17, c.text),
            decoration: const InputDecoration(hintText: 'FORGET'),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(false),
          child: Text('Keep it', style: Px.body(15, c.text)),
        ),
        TextButton(
          onPressed: ready ? () => Navigator.of(context).pop(true) : null,
          child: Text('Erase everything',
              style: Px.body(15, ready ? c.bad : c.muted,
                  weight: FontWeight.w700)),
        ),
      ],
    );
  }
}

class _Section extends StatelessWidget {
  final String title;
  final List<Widget> children;
  const _Section({required this.title, required this.children});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title.toUpperCase(), style: Px.title(12, c.muted)),
          const SizedBox(height: 8),
          PxBox(
            fill: c.panel,
            border: c.text,
            shadow: Px.unit,
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: children,
            ),
          ),
        ],
      ),
    );
  }
}

/// One page to choose: its own paper, ink and accent, so it is seen
/// before it is picked.
class _Swatch extends StatelessWidget {
  final PageTheme look;
  final bool selected;
  final VoidCallback onTap;

  const _Swatch({
    required this.look,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Semantics(
      selected: selected,
      label: '${look.name} page. ${look.line}',
      child: PxButton(
        onTap: onTap,
        pressed: selected,
        fill: look.page,
        border: selected ? look.accent : Px.of(context).text,
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 10),
        child: ExcludeSemantics(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Text('Aa', style: Px.title(19, look.text)),
                  const Spacer(),
                  for (final colour in [look.panel, look.muted, look.accent])
                    Container(
                      width: 9,
                      height: 9,
                      margin: const EdgeInsets.only(left: 3),
                      color: colour,
                    ),
                  if (selected) ...[
                    const SizedBox(width: 6),
                    PxIcon(PxGlyph.check, size: 14, color: look.accent),
                  ],
                ],
              ),
              const SizedBox(height: 4),
              Text(look.name,
                  style: Px.body(15, look.text,
                      weight: FontWeight.w600, height: 1.15)),
              Text(look.line, style: Px.body(12, look.muted, height: 1.2)),
            ],
          ),
        ),
      ),
    );
  }
}

class _SliderRow extends StatelessWidget {
  final String label;
  final PxGlyph? icon;
  final double value;
  final double min;
  final double max;
  final int divisions;
  final String shown;
  final ValueChanged<double> onChanged;

  const _SliderRow({
    required this.label,
    required this.value,
    required this.divisions,
    required this.shown,
    required this.onChanged,
    this.icon,
    this.min = 0,
    this.max = 1,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            if (icon != null) ...[
              PxIcon(icon!, size: 16, color: c.text),
              const SizedBox(width: 6),
            ],
            Text(label, style: Px.body(15, c.text, weight: FontWeight.w600)),
            const Spacer(),
            Text(shown, style: Px.title(13, c.muted)),
          ],
        ),
        SliderTheme(
          data: SliderTheme.of(context).copyWith(
            trackHeight: Px.unit * 2,
            activeTrackColor: Px.gold,
            inactiveTrackColor: c.text.withValues(alpha: 0.2),
            thumbColor: c.text,
            overlayColor: Px.gold.withValues(alpha: 0.2),
            thumbShape: const _SquareThumb(),
            trackShape: const RectangularSliderTrackShape(),
            tickMarkShape: SliderTickMarkShape.noTickMark,
            showValueIndicator: ShowValueIndicator.never,
          ),
          child: Semantics(
            label: label,
            child: Slider(
              value: value,
              min: min,
              max: max,
              divisions: divisions,
              semanticFormatterCallback: (_) => shown,
              onChanged: onChanged,
            ),
          ),
        ),
      ],
    );
  }
}

class _SquareThumb extends SliderComponentShape {
  const _SquareThumb();

  @override
  Size getPreferredSize(bool isEnabled, bool isDiscrete) => const Size(18, 18);

  @override
  void paint(PaintingContext context, Offset center,
      {required Animation<double> activationAnimation,
      required Animation<double> enableAnimation,
      required bool isDiscrete,
      required TextPainter labelPainter,
      required RenderBox parentBox,
      required SliderThemeData sliderTheme,
      required TextDirection textDirection,
      required double value,
      required double textScaleFactor,
      required Size sizeWithOverflow}) {
    final canvas = context.canvas;
    final r = Rect.fromCenter(center: center, width: 18, height: 18);
    canvas.drawRect(r, Paint()..color = sliderTheme.thumbColor!);
    canvas.drawRect(r.deflate(Px.unit), Paint()..color = Px.gold);
  }
}

class _Toggle extends StatelessWidget {
  final String label;
  final String line;
  final bool value;
  final ValueChanged<bool> onChanged;

  const _Toggle({
    required this.label,
    required this.line,
    required this.value,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Semantics(
      toggled: value,
      label: label,
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: () => onChanged(!value),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(label,
                      style: Px.body(15, c.text, weight: FontWeight.w600)),
                  const SizedBox(height: 2),
                  Text(line, style: Px.body(13, c.muted, height: 1.3)),
                ],
              ),
            ),
            const SizedBox(width: 12),
            // A pixel switch: a box with the knob at one end.
            Container(
              width: 48,
              height: 26,
              decoration: BoxDecoration(
                color: value ? Px.verdigris : c.page,
                border: Border.all(color: c.text, width: Px.unit - 1),
              ),
              alignment: value ? Alignment.centerRight : Alignment.centerLeft,
              padding: const EdgeInsets.all(3),
              child: Container(
                width: 16,
                color: value ? Px.vellum : c.text,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
