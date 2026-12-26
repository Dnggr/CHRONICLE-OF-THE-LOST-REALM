import 'package:flutter/material.dart';

/// A page the whole game can be read on: paper, panels, ink and one
/// accent. Every pair here is checked for contrast in
/// test/reading_test.dart, so a pretty page is never a hard one.
class PageTheme extends ThemeExtension<PageTheme> {
  final String id;
  final String name;

  /// What it is like, in a few words, under its name in Settings.
  final String line;
  final bool dark;
  final Color page;
  final Color panel;
  final Color text;
  final Color muted;

  /// Markers, icons and chosen things.
  final Color accent;

  /// For words that say a thing went well or badly. One green and one red
  /// were used on every page, and sank into the dark ones.
  Color get good => dark ? const Color(0xFF8FCBB4) : const Color(0xFF23594B);
  Color get bad => dark ? const Color(0xFFF08A7E) : const Color(0xFF8A2631);

  const PageTheme(
    this.id,
    this.name,
    this.line, {
    required this.dark,
    required this.page,
    required this.panel,
    required this.text,
    required this.muted,
    required this.accent,
  });

  static const all = <PageTheme>[
    PageTheme('parchment', 'Parchment', 'Old paper, brown ink',
        dark: false,
        page: Color(0xFFE8DCB8),
        panel: Color(0xFFD3C59B),
        text: Color(0xFF1F1A24),
        muted: Color(0xFF574C46),
        accent: Color(0xFF8C2F39)),
    PageTheme('night', 'Night', 'Easy in the dark',
        dark: true,
        page: Color(0xFF1F1A24),
        panel: Color(0xFF2E2733),
        text: Color(0xFFE8DCB8),
        muted: Color(0xFFB3AA95),
        accent: Color(0xFFD9B23A)),
    PageTheme('ember', 'Ember', 'By the last of the fire',
        dark: true,
        page: Color(0xFF241210),
        panel: Color(0xFF3A1D17),
        text: Color(0xFFF6DFC4),
        muted: Color(0xFFCBA58C),
        accent: Color(0xFFF08A3C)),
    PageTheme('frost', 'Frost', 'Morning on the ridge',
        dark: false,
        page: Color(0xFFE6EEF2),
        panel: Color(0xFFCBDAE2),
        text: Color(0xFF14232E),
        muted: Color(0xFF42586A),
        accent: Color(0xFF1F5F86)),
    PageTheme('greenwood', 'Greenwood', 'Under the old trees',
        dark: true,
        page: Color(0xFF13201A),
        panel: Color(0xFF1F3329),
        text: Color(0xFFE4EBD3),
        muted: Color(0xFFA3B599),
        accent: Color(0xFFA8CC5C)),
    PageTheme('rose', 'Rose', 'The winter garden',
        dark: false,
        page: Color(0xFFF7E6E4),
        panel: Color(0xFFEACCCB),
        text: Color(0xFF331A26),
        muted: Color(0xFF6E4656),
        accent: Color(0xFFA22F57)),
    PageTheme('deep', 'Deep Sea', 'Lamplight on the water',
        dark: true,
        page: Color(0xFF0F1C2C),
        panel: Color(0xFF1A2E45),
        text: Color(0xFFDCEAF2),
        muted: Color(0xFF98B2C6),
        accent: Color(0xFF5CC6C0)),
    PageTheme('clear', 'Clear', 'Black on white',
        dark: false,
        page: Color(0xFFFFFFFF),
        panel: Color(0xFFEDEDED),
        text: Color(0xFF000000),
        muted: Color(0xFF444444),
        accent: Color(0xFF8A0F1E)),
  ];

  static PageTheme byId(String? id) =>
      all.firstWhere((t) => t.id == id, orElse: () => all.first);

  @override
  PageTheme copyWith() => this;

  /// Pages change by a cut at the half-way point, not through mud.
  @override
  PageTheme lerp(PageTheme? other, double t) =>
      other == null || t < 0.5 ? this : other;
}
