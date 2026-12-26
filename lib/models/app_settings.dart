/// Player-facing preferences, persisted separately from story/save data
/// (see SaveManager - this lives in its own Hive box) so that wiping
/// your Chronicle in Settings never resets your text size or theme.
class AppSettings {
  /// Global text scale multiplier applied via MediaQuery in main.dart.
  /// 1.0 = default. Kept to a sane 0.85-1.3 range by the settings UI.
  double textScale;

  /// Which page the game is read on: an id from ui/page_themes.dart.
  String pageTheme;

  /// Whether SceneScreen shows the "Roll: 14 + 2 = 16 vs DC 12" banner
  /// after a stat check, or just silently applies the outcome.
  bool showRollBanner;

  /// 0..1. Zero turns the music or the effects off entirely.
  double musicVolume;
  double sfxVolume;

  /// The first fight explains itself, once.
  bool knowsFighting;

  /// How hard fights are: a name from Trial in lib/data/edges.dart.
  String trial;

  AppSettings({
    this.trial = 'fair',
    this.textScale = 1.0,
    this.pageTheme = 'parchment',
    this.showRollBanner = true,
    this.musicVolume = 0.55,
    this.sfxVolume = 0.8,
    this.knowsFighting = false,
  });

  Map<String, dynamic> toJson() => {
        'trial': trial,
        'textScale': textScale,
        'pageTheme': pageTheme,
        'showRollBanner': showRollBanner,
        'musicVolume': musicVolume,
        'sfxVolume': sfxVolume,
        'knowsFighting': knowsFighting,
      };

  factory AppSettings.fromJson(Map<String, dynamic> json) {
    return AppSettings(
      trial: json['trial'] as String? ?? 'fair',
      textScale: (json['textScale'] as num?)?.toDouble() ?? 1.0,
      // Before there were eight pages there was a dark switch.
      pageTheme: json['pageTheme'] as String? ??
          (json['darkMode'] == true ? 'night' : 'parchment'),
      showRollBanner: json['showRollBanner'] as bool? ?? true,
      musicVolume: (json['musicVolume'] as num?)?.toDouble() ?? 0.55,
      sfxVolume: (json['sfxVolume'] as num?)?.toDouble() ?? 0.8,
      knowsFighting: json['knowsFighting'] as bool? ?? false,
    );
  }
}
