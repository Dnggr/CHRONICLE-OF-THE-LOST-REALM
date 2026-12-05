import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../engine/game_controller.dart';
import '../effects.dart';
import '../pictures.dart';
import '../pixel.dart';
import 'history_screen.dart';
import 'settings_screen.dart';

/// PROBLEM: the app used to route straight from "loaded" into either
/// CharacterCreationScreen or SceneScreen - there was no home base to
/// return to, and no way to reach Settings or a legacy/statistics
/// overview without already being mid-game. SOLUTION: this screen is
/// now the actual `home:` destination (see main.dart's _AppRoot) - every
/// other top-level screen is reached FROM here, and death now routes
/// back HERE (see GameController.acknowledgeDeath) instead of straight
/// into character creation, so a Chronicle update is always visible
/// before the player commits to their next life.
class MainMenuScreen extends StatelessWidget {
  const MainMenuScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<GameController>();
    final deceasedCount = controller.world.deceasedHeroes.length;

    return Scaffold(
      backgroundColor: Px.ink,
      body: Stack(
        children: [
          // A fire somewhere below the edge of the screen.
          const Positioned.fill(
            child: DecoratedBox(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [Px.ink, Px.ink, Color(0xFF3A1F26)],
                  stops: [0, 0.55, 1],
                ),
              ),
            ),
          ),
          const Positioned.fill(
            child: AmbientLayer(weather: Weather.embers, strength: 0.9),
          ),
          SafeArea(
            child: Center(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(32),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    PopIn(
                      duration: const Duration(milliseconds: 700),
                      rise: 18,
                      child: Glint(
                        child: FittedBox(
                          child: Text(
                            'Chronicle of\nthe Lost Realm',
                            textAlign: TextAlign.center,
                            style: Px.title(26, Px.gold).copyWith(
                              shadows: const [
                                Shadow(
                                    color: Color(0xFF5A3A12),
                                    offset: Offset(3, 3)),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 10),
                    PopIn(
                      delay: const Duration(milliseconds: 350),
                      child: Text(
                        deceasedCount == 0
                            ? 'No hero has yet fallen. The realm awaits its first.'
                            : 'The realm remembers $deceasedCount who came before.',
                        textAlign: TextAlign.center,
                        style: Px.body(14, Px.vellum.withOpacity(0.6)),
                      ),
                    ),
                    if (controller.world.mostRecentHero case final last?)
                      PopIn(
                        delay: const Duration(milliseconds: 500),
                        child: Padding(
                          padding: const EdgeInsets.only(top: 6),
                          child: Text(
                            'Last: ${last.name}. ${last.causeOfDeath}.',
                            textAlign: TextAlign.center,
                            style: Px.body(13, Px.vellum.withOpacity(0.4)),
                          ),
                        ),
                      ),
                    const SizedBox(height: 44),
                    for (final (i, button) in [
                      if (controller.hasActiveRun)
                        _MenuButton(
                          label: 'Continue',
                          filled: true,
                          onTap: controller.resumeGame,
                        ),
                      _MenuButton(
                        label: 'New Game',
                        filled: !controller.hasActiveRun,
                        onTap: () => _confirmNewGame(context, controller),
                      ),
                      _MenuButton(
                        label: 'History',
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(
                              builder: (_) => const HistoryScreen()),
                        ),
                      ),
                      _MenuButton(
                        label: 'Settings',
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(
                              builder: (_) => const SettingsScreen()),
                        ),
                      ),
                    ].indexed)
                      PopIn(
                        key: ValueKey(button.label),
                        delay: Duration(milliseconds: 600 + i * 110),
                        rise: 16,
                        child: button,
                      ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  /// PROBLEM: tapping "New Game" while a run is already in progress used
  /// to silently overwrite it - beginRun() replaces `character` and
  /// SaveManager.saveRun() writes over the same save slot, so the
  /// abandoned run would vanish without ever being recorded as a death
  /// in the Chronicle (recordDeath is only called by _handleDeath).
  /// SOLUTION: warn before overwriting, so an in-progress run is never
  /// lost by an accidental tap.
  Future<void> _confirmNewGame(
    BuildContext context,
    GameController controller,
  ) async {
    if (!controller.hasActiveRun) {
      controller.goToCharacterCreation();
      return;
    }

    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Abandon current run?'),
        content: const Text(
          'Starting a new game will abandon your current adventurer '
          'without recording them in the Chronicle. This cannot be '
          'undone. Continue?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Abandon and start new'),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      controller.goToCharacterCreation();
    }
  }
}

class _MenuButton extends StatelessWidget {
  final String label;
  final VoidCallback onTap;
  final bool filled;

  const _MenuButton({
    required this.label,
    required this.onTap,
    this.filled = false,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: SizedBox(
        width: 240,
        child: PxButton(
          onTap: onTap,
          fill: filled ? Px.gold : Px.inkPanel,
          border: filled ? Px.ink : Px.gold,
          child: Text(
            label,
            textAlign: TextAlign.center,
            style: Px.title(14, filled ? Px.ink : Px.vellum),
          ),
        ),
      ),
    );
  }
}
