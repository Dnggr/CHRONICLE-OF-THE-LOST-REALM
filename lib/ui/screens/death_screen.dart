import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/lessons.dart';
import '../../engine/game_controller.dart';
import '../effects.dart';
import '../pictures.dart';
import '../pixel.dart';
import '../widgets/grave_scene.dart';

/// The end of a run. Ash falls, and what the Chronicle will keep of the
/// hero is set down one line at a time, slowly enough to be read.
class DeathScreen extends StatelessWidget {
  const DeathScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<GameController>();
    final hero = controller.world.mostRecentHero;
    final deeds = hero?.majorCanonEvents ?? const <String>[];
    // Only the last few deeds: a long life would run off the screen.
    final shown = deeds.length > 6 ? deeds.sublist(deeds.length - 6) : deeds;
    final lived = hero?.outlived ?? false;
    var beat = 0;
    Duration next([int ms = 700]) => Duration(milliseconds: 600 + beat++ * ms);

    return Scaffold(
      backgroundColor: Px.ink,
      body: Stack(
        children: [
          Positioned.fill(
            child: AmbientLayer(
                weather: lived ? Weather.snow : Weather.ash,
                strength: lived ? 0.5 : 0.8),
          ),
          SafeArea(
            child: Center(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    PopIn(
                      duration: const Duration(milliseconds: 900),
                      rise: 0,
                      from: 1.15,
                      child: Text(
                        'The Chronicle\nRemembers',
                        textAlign: TextAlign.center,
                        style: Px.title(22, Px.gold),
                      ),
                    ),
                    const SizedBox(height: 18),
                    ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 420),
                      child: GraveScene(lived: lived),
                    ),
                    const SizedBox(height: 18),
                    if (hero != null) ...[
                      PopIn(
                        delay: next(),
                        child: Text(
                          '${hero.name}, ${hero.title}',
                          textAlign: TextAlign.center,
                          style: Px.title(14, Px.vellum),
                        ),
                      ),
                      const SizedBox(height: 8),
                      PopIn(
                        delay: next(),
                        child: Text(
                          'died in the year ${hero.yearOfDeath}, '
                          'aged ${hero.ageAtDeath}.',
                          textAlign: TextAlign.center,
                          style: Px.body(15, Px.vellum.withValues(alpha: 0.75)),
                        ),
                      ),
                      const SizedBox(height: 8),
                      PopIn(
                        delay: next(),
                        child: Text(
                          lived
                              ? 'They lived. When they did die, it was '
                                  '${hero.causeOfDeath[0].toLowerCase()}${hero.causeOfDeath.substring(1)}.'
                              : hero.causeOfDeath,
                          textAlign: TextAlign.center,
                          style: Px.body(
                              16,
                              lived
                                  ? const Color(0xFF8FCBB4)
                                  : const Color(0xFFD9756B),
                              weight: FontWeight.w600),
                        ),
                      ),
                      const SizedBox(height: 16),
                      for (final deed in shown)
                        PopIn(
                          delay: next(380),
                          child: Padding(
                            padding: const EdgeInsets.symmetric(vertical: 2),
                            child: Text(
                              deed,
                              textAlign: TextAlign.center,
                              style:
                                  Px.body(14, Px.vellum.withValues(alpha: 0.7)),
                            ),
                          ),
                        ),
                      if (hero.lessons.isNotEmpty) ...[
                        const SizedBox(height: 18),
                        PopIn(
                          delay: next(),
                          child: Text('WHAT THEIR LIFE TAUGHT THEM',
                              style: Px.title(11, Px.gold)),
                        ),
                        for (final id in hero.lessons)
                          if (Lessons.byId(id) case final lesson?)
                            PopIn(
                              delay: next(480),
                              child: Padding(
                                padding:
                                    const EdgeInsets.symmetric(vertical: 4),
                                child: Text(
                                  lesson.line,
                                  textAlign: TextAlign.center,
                                  style: Px.body(16,
                                      id == hero.stone ? Px.gold : Px.vellum,
                                      weight: FontWeight.w600, height: 1.3),
                                ),
                              ),
                            ),
                        if (hero.stone != null)
                          PopIn(
                            delay: next(),
                            child: Text(
                              'The golden words are cut on their stone. The '
                              'next hero will read them.',
                              textAlign: TextAlign.center,
                              style:
                                  Px.body(13, Px.vellum.withValues(alpha: 0.7)),
                            ),
                          ),
                      ],
                      const SizedBox(height: 14),
                      PopIn(
                        delay: next(),
                        child: Text(
                          'Buried ${hero.graveLocation}.'
                          '${controller.world.relicsAt(hero).isEmpty ? '' : ' What they carried waits there for the next hero.'}',
                          textAlign: TextAlign.center,
                          style: Px.body(14, Px.vellum.withValues(alpha: 0.75)),
                        ),
                      ),
                      if (controller.deathLegacy.isNotEmpty) ...[
                        const SizedBox(height: 14),
                        PopIn(
                          delay: next(),
                          child: Text('WHAT THEY LEAVE THE REALM',
                              style: Px.title(11, Px.gold)),
                        ),
                        for (final line in controller.deathLegacy)
                          PopIn(
                            delay: next(420),
                            child: Padding(
                              padding: const EdgeInsets.symmetric(vertical: 3),
                              child: Glint(
                                child: Text(
                                  line,
                                  textAlign: TextAlign.center,
                                  style: Px.body(15, Px.vellum,
                                      weight: FontWeight.w600),
                                ),
                              ),
                            ),
                          ),
                      ],
                    ],
                    const SizedBox(height: 14),
                    PopIn(
                      delay: next(),
                      child: Text(
                        'Their deeds are now canon. The world will remember.',
                        textAlign: TextAlign.center,
                        style: Px.body(13, Px.vellum.withValues(alpha: 0.65))
                            .copyWith(fontStyle: FontStyle.italic),
                      ),
                    ),
                    const SizedBox(height: 30),
                    PopIn(
                      delay: next(),
                      child: SizedBox(
                        width: 250,
                        child: PxButton(
                          onTap: controller.acknowledgeDeath,
                          fill: Px.gold,
                          border: Px.ink,
                          child: Text(
                            'Begin a New Legend',
                            textAlign: TextAlign.center,
                            style: Px.title(13, Px.ink),
                          ),
                        ),
                      ),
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
}
