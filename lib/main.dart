import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';

import 'data/enemies.dart';
import 'data/scene_repository.dart';
import 'engine/audio.dart';
import 'engine/game_controller.dart';
import 'engine/save_manager.dart';
import 'engine/score.dart';
import 'engine/settings_controller.dart';
import 'ui/screens/character_creation_screen.dart';
import 'ui/screens/main_menu_screen.dart';
import 'ui/pictures.dart';
import 'ui/page_themes.dart';
import 'ui/pixel.dart';
import 'ui/screens/scene_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // The fonts ship in assets/google_fonts (Cinzel and Alegreya for the UI,
  // one face per kind of speaker: lib/ui/voices.dart). Never reach for
  // the network: with no signal that showed fallback fonts.
  GoogleFonts.config.allowRuntimeFetching = false;
  for (final font in [
    'Alegreya',
    'Cinzel',
    'CinzelDecorative',
    'CormorantGaramond',
    'IMFellEnglish',
    'Bitter',
    'Nunito',
    'CourierPrime',
  ]) {
    LicenseRegistry.addLicense(() async* {
      yield LicenseEntryWithLineBreaks(
        [font],
        await rootBundle.loadString('assets/google_fonts/OFL-$font.txt'),
      );
    });
  }
  // A phone on its side is too short for a fight and its buttons. Large
  // screens turn as they like.
  await SystemChrome.setPreferredOrientations(
      [DeviceOrientation.portraitUp, DeviceOrientation.portraitDown]);
  await SaveManager.init();
  final prefs = SaveManager.loadSettings();
  await Audio.init(
    musicVolume: prefs.musicVolume,
    sfxVolume: prefs.sfxVolume,
  );
  await LiveArt.load();
  await Score.load();
  // The letters are ready before the first page is, so it never opens in
  // one font and changes to another.
  await GoogleFonts.pendingFonts([
    for (final w in [FontWeight.w400, FontWeight.w600, FontWeight.w700]) ...[
      GoogleFonts.alegreya(fontWeight: w),
      GoogleFonts.cinzel(fontWeight: w),
    ],
    GoogleFonts.cinzelDecorative(),
  ]);
  runApp(const LostRealmApp());
}

class LostRealmApp extends StatelessWidget {
  const LostRealmApp({super.key});

  @override
  Widget build(BuildContext context) {
    // PROBLEM: adding Settings meant the app needed a second
    // ChangeNotifier (SettingsController) alongside GameController, and
    // both needed to be visible from every screen (MainMenu, History,
    // Settings, and the in-game screens all read at least one of them).
    // SOLUTION: MultiProvider at the root, same pattern as before, just
    // with two providers instead of one - no screen needs to know which
    // provider tree wraps which other provider.
    return MultiProvider(
      providers: [
        ChangeNotifierProvider<GameController>(
          create: (_) => GameController(
            sceneRepository: SceneRepository(),
          )..init(),
        ),
        ChangeNotifierProvider<SettingsController>(
          create: (_) => SettingsController()..load(),
        ),
      ],
      child: const _ThemedApp(),
    );
  }
}

/// Reads SettingsController to decide theme + global text scale, so
/// changing either in SettingsScreen takes effect immediately across
/// the whole app without any screen needing to re-read settings itself.
class _ThemedApp extends StatelessWidget {
  const _ThemedApp();

  @override
  Widget build(BuildContext context) {
    final kept = context.watch<SettingsController>();
    final settings = kept.settings;
    context.read<GameController>().trial = kept.trial;

    return MaterialApp(
      title: 'Chronicle of the Lost Realm',
      debugShowCheckedModeBanner: false,
      theme: Px.theme(PageTheme.byId(settings.pageTheme)),
      // Global text-size setting: scales every Text widget in the app
      // via MediaQuery rather than threading a scale factor through
      // every widget individually.
      builder: (context, child) {
        final mediaQuery = MediaQuery.of(context);
        return MediaQuery(
          data: mediaQuery.copyWith(
            textScaler: TextScaler.linear(settings.textScale),
          ),
          child: _Column(child: child!),
        );
      },
      home: const _AppRoot(),
    );
  }
}

/// On a tablet the game keeps to a column the width of a page: a line of
/// text across a whole tablet cannot be followed back to its start.
class _Column extends StatelessWidget {
  final Widget child;
  const _Column({required this.child});

  static const width = 600.0;

  @override
  Widget build(BuildContext context) {
    final media = MediaQuery.of(context);
    if (media.size.width <= width + 40) return child;
    return ColoredBox(
      color: Color.lerp(Px.of(context).page, Px.ink, 0.88)!,
      child: Center(
        child: SizedBox(
          width: width,
          child: MediaQuery(
            data: media.copyWith(size: Size(width, media.size.height)),
            child: ClipRect(child: child),
          ),
        ),
      ),
    );
  }
}

/// Top-level router.
///
/// CHANGE LOG: this used to branch straight to CharacterCreationScreen
/// or SceneScreen. PROBLEM: there was no home base, and no way to reach
/// History/Settings without already being mid-game. SOLUTION: MainMenu
/// is now the default AppScreen.mainMenu destination, and
/// History/Settings are reached from there (or from SceneScreen's
/// bottom nav) via Navigator.push, layered on top of whichever root
/// screen this switch statement picked.
///
/// PROBLEM (UI pass, this session): switching between MainMenu,
/// CharacterCreation, and Playing used to be a raw `switch` feeding
/// straight into `Consumer`'s builder - the instant `controller.screen`
/// changed, the ENTIRE widget subtree was torn down and replaced in the
/// same frame. Every other change in this pass was about smoothing
/// transitions; this was the one place that still just cut, hard, every
/// time (new game, death, going home mid-run).
/// SOLUTION: wrap the switch's result in an AnimatedSwitcher keyed by
/// `controller.screen`, cross-fading between whichever two screens are
/// involved instead of popping between them.
class _AppRoot extends StatelessWidget {
  const _AppRoot();

  @override
  Widget build(BuildContext context) {
    return Consumer<GameController>(
      builder: (context, controller, _) {
        if (!controller.isLoaded) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }

        final Widget current;
        switch (controller.screen) {
          case AppScreen.mainMenu:
            current = const MainMenuScreen(key: ValueKey('mainMenu'));
            break;
          case AppScreen.characterCreation:
            current = const CharacterCreationScreen(
                key: ValueKey('characterCreation'));
            break;
          case AppScreen.playing:
            // Back leads to the menu, never straight out of the app: not
            // out of a fight either, which has its own way to run.
            current = PopScope(
              key: const ValueKey('playing'),
              canPop: false,
              onPopInvokedWithResult: (left, _) {
                if (left || controller.battle != null) return;
                controller.isDead
                    ? controller.acknowledgeDeath()
                    : controller.goToMainMenu();
              },
              child: const SceneScreen(),
            );
            break;
        }

        Audio.music(_trackFor(controller));
        Audio.ambience(_airFor(controller));

        return AnimatedSwitcher(
          duration: const Duration(milliseconds: 260),
          switchInCurve: Curves.easeOut,
          switchOutCurve: Curves.easeIn,
          transitionBuilder: (child, animation) =>
              FadeTransition(opacity: animation, child: child),
          child: current,
        );
      },
    );
  }
}

/// The music for where the player is: the menu theme before a run, a
/// fight's own theme in a fight, a lament over a death, and in the story
/// whatever suits the scene (lib/engine/score.dart).
Track _trackFor(GameController c) {
  if (c.isDead) {
    return c.world.mostRecentHero?.outlived ?? false
        ? Track.hearth
        : Track.elegy;
  }
  if (c.screen != AppScreen.playing) return Track.menu;
  final battle = c.battle;
  if (battle != null) {
    if (Enemies.bosses.contains(battle.enemy.id)) return Track.boss;
    // Drilled people fight to one tune, and things that stalk to another.
    return switch (battle.enemy.nature) {
      Nature.beast || Nature.coward || Nature.hunter => Track.hunt,
      _ => Track.battle,
    };
  }
  final scene = c.currentScene;
  return trackFor(scene?.sceneId ?? '', scene?.arcId ?? '');
}

/// The menu has only its music; the story has the air of the place, and
/// a fight keeps it.
Air? _airFor(GameController c) {
  if (c.isDead) return Air.wind;
  if (c.screen != AppScreen.playing) return null;
  Weather? weather;
  Air? place = Score.placeOf(c.currentScene?.sceneId ?? '');
  for (final entry in c.sceneLog.reversed) {
    weather ??= Pictures.all[entry.picture];
    place ??= Score.placeOf(entry.picture);
    if (weather != null && place != null) break;
  }
  return airFor(weather ?? Weather.none, place);
}
