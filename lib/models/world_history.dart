/// A record of one dead character, permanently stored in WorldHistory.
class DeceasedHero {
  final String heroId;
  final String name;
  final String title;
  final String causeOfDeath;
  final int yearOfDeath;
  final int ageAtDeath;
  final String alignment;
  final String graveLocation;
  final List<String> relicsLeft;
  final List<String> majorCanonEvents;

  /// Reached an ending and died years later, at home.
  final bool outlived;

  /// Ids of what their life taught them (lib/data/lessons.dart).
  final List<String> lessons;

  /// The one cut on their stone, for the next hero to begin with.
  final String? stone;

  const DeceasedHero({
    required this.heroId,
    required this.name,
    required this.title,
    required this.causeOfDeath,
    required this.yearOfDeath,
    required this.ageAtDeath,
    required this.alignment,
    required this.graveLocation,
    required this.relicsLeft,
    required this.majorCanonEvents,
    this.outlived = false,
    this.lessons = const [],
    this.stone,
  });

  Map<String, dynamic> toJson() => {
        'heroId': heroId,
        'name': name,
        'title': title,
        'causeOfDeath': causeOfDeath,
        'yearOfDeath': yearOfDeath,
        'ageAtDeath': ageAtDeath,
        'alignment': alignment,
        'graveLocation': graveLocation,
        'relicsLeft': relicsLeft,
        'majorCanonEvents': majorCanonEvents,
        'outlived': outlived,
        'lessons': lessons,
        'stone': stone,
      };

  factory DeceasedHero.fromJson(Map<String, dynamic> json) {
    return DeceasedHero(
      heroId: json['heroId'] as String,
      name: json['name'] as String,
      title: json['title'] as String,
      causeOfDeath: json['causeOfDeath'] as String,
      yearOfDeath: json['yearOfDeath'] as int,
      ageAtDeath: json['ageAtDeath'] as int,
      alignment: json['alignment'] as String,
      graveLocation: json['graveLocation'] as String,
      relicsLeft: (json['relicsLeft'] as List).cast<String>(),
      majorCanonEvents: (json['majorCanonEvents'] as List).cast<String>(),
      outlived: json['outlived'] as bool? ?? false,
      lessons: (json['lessons'] as List?)?.cast<String>() ?? const [],
      stone: json['stone'] as String?,
    );
  }
}

/// The permanent, cross-playthrough world save. NEVER wiped on death or
/// new game - only ever appended to. This is what makes past runs feel
/// canon in future ones.
class WorldHistory {
  int currentYear;
  String monarchInPower;
  List<DeceasedHero> deceasedHeroes;
  Map<String, dynamic> worldFlags;

  /// Every item any hero has ever held, for the collection.
  Set<String> collected;

  /// What the realm keeps after a hero dies: the outcome of every great
  /// event they lived through (the rebellion, the war, the dragon...),
  /// the King's last words, who they loved. Unlike [worldFlags], which
  /// are one hero's road and are cleared for the next, these stay, and a
  /// later hero's deeds overwrite them. Read in scenes as `legacy.<key>`.
  Map<String, dynamic> legacy;

  /// How people felt about the last hero who knew them, by npc id:
  /// {'hero': name, 'trust': n}. A new hero is met with some of it.
  Map<String, Map<String, dynamic>> regard;

  /// Relics taken from a grave, as '<heroId>|<item>' -> the taker's name.
  Map<String, String> relicsTaken;

  /// Who settled each [legacy] fact, and in what year: flag ->
  /// {'hero': name, 'year': n}. Read in scene text as {hero_of:<flag>}
  /// and {year_of:<flag>}.
  Map<String, Map<String, dynamic>> legacyBy;

  WorldHistory({
    this.currentYear = 1200,
    this.monarchInPower = 'King Aldric III',
    List<DeceasedHero>? deceasedHeroes,
    Map<String, dynamic>? worldFlags,
    Set<String>? collected,
    Map<String, dynamic>? legacy,
    Map<String, Map<String, dynamic>>? regard,
    Map<String, String>? relicsTaken,
    Map<String, Map<String, dynamic>>? legacyBy,
  })  : deceasedHeroes = deceasedHeroes ?? [],
        worldFlags = worldFlags ?? {},
        collected = collected ?? {},
        legacy = legacy ?? {},
        regard = regard ?? {},
        relicsTaken = relicsTaken ?? {},
        legacyBy = legacyBy ?? {};

  /// What a grave still holds: the relics nobody has taken up yet.
  List<String> relicsAt(DeceasedHero hero) => hero.relicsLeft
      .where((r) => !relicsTaken.containsKey('${hero.heroId}|$r'))
      .toList();

  DeceasedHero? get mostRecentHero =>
      deceasedHeroes.isEmpty ? null : deceasedHeroes.last;

  Map<String, dynamic> toJson() => {
        'currentYear': currentYear,
        'monarchInPower': monarchInPower,
        'deceasedHeroes': deceasedHeroes.map((h) => h.toJson()).toList(),
        'worldFlags': worldFlags,
        'collected': collected.toList(),
        'legacy': legacy,
        'regard': regard,
        'relicsTaken': relicsTaken,
        'legacyBy': legacyBy,
      };

  factory WorldHistory.fromJson(Map<String, dynamic> json) {
    return WorldHistory(
      currentYear: json['currentYear'] as int,
      monarchInPower: json['monarchInPower'] as String,
      deceasedHeroes: (json['deceasedHeroes'] as List)
          .map((h) => DeceasedHero.fromJson(h as Map<String, dynamic>))
          .toList(),
      worldFlags: (json['worldFlags'] as Map).cast<String, dynamic>(),
      collected: (json['collected'] as List?)?.cast<String>().toSet(),
      legacy: (json['legacy'] as Map?)?.cast<String, dynamic>(),
      regard: (json['regard'] as Map?)?.map(
          (k, v) => MapEntry(k as String, (v as Map).cast<String, dynamic>())),
      relicsTaken: (json['relicsTaken'] as Map?)?.cast<String, String>(),
      legacyBy: (json['legacyBy'] as Map?)?.map(
          (k, v) => MapEntry(k as String, (v as Map).cast<String, dynamic>())),
    );
  }
}
