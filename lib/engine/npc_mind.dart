import '../data/items.dart';
import '../models/character_state.dart';
import '../models/scene_node.dart';
import '../models/world_history.dart';

/// How someone talks when they notice something. One voice serves
/// several people; the named people in [NpcMind.people] each have one.
enum Temper {
  warm,
  gruff,
  formal,
  sly,
  soldier,
  young,
  scholar,
  healer,
  devout
}

/// The things a person can notice about the hero.
enum Notice {
  legacy,

  /// They were fond of the last hero who knew them, and see it again.
  missed,

  /// They hold something against the last hero, and against you for it.
  blamed,
  wounded,
  worse,
  mended,
  infamous,
  honoured,
  peoples,
  legendary,
  rich,
  poor,
  trusts,
  distrusts,
  longRoad,
}

class Person {
  /// Key in CharacterState.npcTrust, or null if trust is not tracked.
  final String? id;
  final Temper temper;

  /// Old enough, or rooted enough, to have known the heroes before.
  final bool remembersTheDead;
  const Person(this.id, this.temper, {this.remembersTheDead = false});
}

/// People in the story pay attention. When someone the hero is talking
/// to has reason to remark on the state the hero is in (hurt, feared,
/// suddenly rich, carrying a legend, changed since they last met) they
/// say so, once, in their own voice. The remark is added under the
/// scene's own text; it never replaces authored story.
///
/// Each person remembers what they last saw (health, standing, how
/// long ago) in [CharacterState.npcMemory], so "you look worse than at
/// the ford" is only ever said by someone who was at the ford.
class NpcMind {
  /// Speaker name as written in scene files (`@Mira:`) to who they are.
  static const people = <String, Person>{
    'Mira': Person('mira_talbot', Temper.warm),
    'Aldous': Person('ser_aldous_fenn', Temper.soldier, remembersTheDead: true),
    'Iska': Person('iska_vell', Temper.soldier),
    'Wren': Person('wren_calloway', Temper.young),
    'Sorne': Person('sorne', Temper.scholar, remembersTheDead: true),
    'Karr': Person('isolde_karr', Temper.sly),
    'Halvern': Person('halvern_cotte', Temper.formal),
    'Hendrik': Person('old_hendrik', Temper.gruff, remembersTheDead: true),
    'Maren': Person('maren_wick', Temper.gruff, remembersTheDead: true),
    'Ysolde': Person('lady_ysolde_marrow', Temper.formal),
    'Corenna': Person('corenna_marrow', Temper.formal),
    'Petra': Person('petra_voss', Temper.sly),
    'Quill': Person('ansel_quill', Temper.scholar),
    'Yssa': Person('yssa_coombe', Temper.healer),
    'Yeva': Person('yeva_solt', Temper.sly),
    'Marit': Person('marit_kirren', Temper.gruff, remembersTheDead: true),
    'Dagna': Person('dagna_holt', Temper.gruff, remembersTheDead: true),
    'Fen': Person('fen_gravedigger', Temper.gruff, remembersTheDead: true),
    'Torvald': Person('torvald_enge', Temper.gruff),
    'Wenna': Person('mara_dain', Temper.gruff),
    'Pip': Person(null, Temper.young),
    'Joss': Person(null, Temper.young),
    'Tamsin': Person('tamsin_bell_ringer', Temper.young),
    'Nella': Person('nella_vey', Temper.scholar),
    'Orin': Person('orin_vasse', Temper.healer),
    'Threska': Person('threska_cael', Temper.soldier),
    'Saoirse': Person('saoirse_bellwether', Temper.soldier),
    'Reyva': Person('reyva_ashkindle', Temper.soldier),
    'Corwin': Person('corwin_ashe', Temper.gruff),
    'Elowen': Person('dowager_regent_elowen', Temper.formal),
    'Tobias': Person('cousin_tobias', Temper.sly),
    'Farrant': Person('odo_farrant', Temper.formal),
    'Rane': Person('inquisitor_rane', Temper.devout),
    'Ash-Speaker': Person('ash_speaker', Temper.devout),
    'Halla': Person('halla_wend', Temper.sly),
    'Ilse': Person(null, Temper.warm),
    'Nan': Person(null, Temper.warm),
    'Bettina': Person(null, Temper.warm),
    'Ferrick': Person('old_ferrick', Temper.sly),
  };

  /// Most urgent first: a person says the first thing that applies and
  /// that they have not already said.
  static const _order = [
    Notice.wounded,
    Notice.worse,
    Notice.legacy,
    Notice.missed,
    Notice.blamed,
    Notice.legendary,
    Notice.infamous,
    Notice.honoured,
    Notice.peoples,
    Notice.mended,
    Notice.trusts,
    Notice.distrusts,
    Notice.rich,
    Notice.poor,
    Notice.longRoad,
  ];

  /// Scenes that are no place for a passing remark.
  static final _solemn = RegExp(
      r'grave|burial|funeral|passing|death|dying|vigil|mourning|ending|coda|'
      r'epilogue|names|love_|origin_|prologue|birth|pyre|hang|execution');

  /// Scenes between two remarks from anyone.
  static const _gap = 6;

  static final _line = RegExp(r'^@([^:]+):', multiLine: true);

  /// A one-word reading of how someone feels about the hero, for the
  /// name plate. Null when they have no particular feeling yet.
  static String? mood(CharacterState hero, String speaker) {
    final id = people[speaker]?.id;
    if (id == null) return null;
    // Only for someone met in an earlier scene: a choice can move trust
    // before a person has said a word, and "warming" on a first line
    // read as the world remembering another life.
    final met = (hero.npcMemory[speaker]?['met'] as int?) ?? 0;
    if (met < 2) return null;
    final status = hero.npcStatus[id];
    if (status == 'estranged') return 'estranged';
    final trust = hero.npcTrust[id] ?? 0;
    if (trust >= 6) return 'devoted';
    if (trust >= 3) return 'trusting';
    if (trust >= 1) return 'warming';
    if (trust <= -5) return 'hostile';
    if (trust <= -2) return 'wary';
    return null;
  }

  /// Called once each time a scene is entered. Returns a remark to show
  /// under the scene (already in scene markup), or null. Updates what
  /// each speaker in the scene now remembers of the hero.
  static String? observe(
    CharacterState hero,
    WorldHistory world,
    SceneNode scene,
    String narrative,
  ) {
    hero.steps++;
    final counts = <String, int>{};
    for (final match in _line.allMatches(narrative)) {
      final name = match.group(1)!.trim();
      if (people.containsKey(name)) counts[name] = (counts[name] ?? 0) + 1;
    }
    if (counts.isEmpty) return null;

    String? remark;
    final quiet = scene.choices.isEmpty ||
        _solemn.hasMatch(scene.sceneId) ||
        hero.steps - hero.lastRemarkStep < _gap;
    if (!quiet) {
      // Whoever is doing most of the talking is the one looking at you.
      final speakers = counts.keys.toList()
        ..sort((a, b) => counts[b]!.compareTo(counts[a]!));
      for (final name in speakers) {
        if (counts[name]! < 2) break;
        remark = _remarkFrom(name, hero, world);
        if (remark != null) {
          hero.lastRemarkStep = hero.steps;
          break;
        }
      }
    }

    for (final name in counts.keys) {
      final memory = hero.npcMemory.putIfAbsent(name, () => {});
      memory['hp'] = hero.healthCurrent;
      memory['step'] = hero.steps;
      memory['met'] = ((memory['met'] as int?) ?? 0) + 1;
    }
    return remark;
  }

  static String? _remarkFrom(
      String name, CharacterState hero, WorldHistory world) {
    final person = people[name]!;
    if (person.id != null) {
      final status = hero.npcStatus[person.id];
      if (status != null && status != 'alive') return null;
    }
    final memory = hero.npcMemory.putIfAbsent(name, () => {});
    final said = ((memory['said'] as List?) ?? const []).cast<String>();
    final met = (memory['met'] as int?) ?? 0;
    final lastHp = memory['hp'] as int?;
    final lastStep = memory['step'] as int?;
    final trust = person.id == null ? 0 : (hero.npcTrust[person.id] ?? 0);
    final regard = person.id == null
        ? 0
        : (world.regard[person.id]?['trust'] as int?) ?? 0;
    final remembered = world.regard[person.id]?['hero'] as String?;
    final hp = hero.healthCurrent;
    final hurt = hp * 100 <= hero.healthMax * 40;
    int rep(String track) => hero.reputation[track] ?? 0;

    bool applies(Notice notice) => switch (notice) {
          Notice.wounded => hurt,
          Notice.worse => lastHp != null && lastHp - hp >= 30,
          Notice.mended => lastHp != null &&
              lastHp * 100 <= hero.healthMax * 40 &&
              hp * 100 >= hero.healthMax * 80,
          Notice.legacy => person.remembersTheDead &&
              world.deceasedHeroes.isNotEmpty &&
              !hero.saidLegacy &&
              met >= 1,
          Notice.missed => regard >= 3 && met >= 1,
          Notice.blamed => regard <= -3 && met >= 1,
          Notice.legendary => hero.equipped.values
              .any((item) => Items.byName(item).rarity == Rarity.legendary),
          // Talk of your name comes from someone who knew you before it
          // grew; a stranger saying "they cheer you" on first meeting
          // read as the game talking, not the person.
          Notice.infamous => rep('infamy') >= 4 && met >= 1,
          Notice.honoured => rep('honor') >= 5 && rep('infamy') < 4 && met >= 1,
          Notice.peoples => rep('commonfolk') >= 5 && met >= 1,
          Notice.trusts => trust >= 5 && met >= 1,
          Notice.distrusts => trust <= -3 && met >= 1,
          Notice.rich => hero.gold >= 70 && met >= 1,
          Notice.poor => hero.gold <= 1 && met >= 1,
          Notice.longRoad => lastStep != null && hero.steps - lastStep >= 70,
        };

    for (final notice in _order) {
      if (said.contains(notice.name) || !applies(notice)) continue;
      final text = _bespoke[name]?[notice] ??
          _voices[person.temper]?[notice] ??
          _regardLines[person.temper]?[notice];
      if (text == null) continue;
      memory['said'] = [...said, notice.name];
      if (notice == Notice.legacy) hero.saidLegacy = true;
      final dead = remembered ??
          (world.deceasedHeroes.isEmpty ? '' : world.deceasedHeroes.last.name);
      final legend = hero.equipped.values.firstWhere(
        (item) => Items.byName(item).rarity == Rarity.legendary,
        orElse: () => '',
      );
      final parts = text.split('|');
      String fill(String s) => s
          .replaceAll('{name}', name)
          .replaceAll('{hero}', hero.name)
          .replaceAll('{dead}', dead)
          .replaceAll('{last_year}',
              '${world.mostRecentHero?.yearOfDeath ?? world.currentYear}')
          .replaceAll('{legend}', legend);
      return '${fill(parts[0])}\n@$name: ${fill(parts[1])}';
    }
    return null;
  }

  /// What someone says to a new hero about the last one they knew well.
  /// "What they do|what they say", as below.
  static const _regardLines = <Temper, Map<Notice, String>>{
    Temper.warm: {
      Notice.missed:
          '{name} goes quiet in the middle of a sentence and looks at you properly.|You stand like {dead} used to. In the door, as if you might be needed. I miss {dead}. There. I have said it to somebody.',
      Notice.blamed:
          '{name} is pleasant to you, and it costs something to be.|I knew {dead}. I am trying not to hold that against you. Give me time.',
    },
    Temper.gruff: {
      Notice.missed:
          '{name} grunts, and then, unwillingly, keeps talking.|Had one like you through here before. {dead}. Did a decent turn and never stayed for the ale. Don\'t you go dying the same way.',
      Notice.blamed:
          '{name} looks at you a long time, as if checking a face against a memory.|Last one who stood there like that was {dead}. I\'ve not forgiven it. I\'ll see if I need to start on you.',
    },
    Temper.formal: {
      Notice.missed:
          '{name} inclines the head a fraction further than courtesy requires.|You will forgive me. I was in {dead}\'s debt, and it has been a long while since anyone came through that door as {dead} did.',
      Notice.blamed:
          '{name} is correct with you, precisely and coldly.|We have had dealings with your sort. With {dead}, in particular. I have kept the record. I would rather not add to it.',
    },
    Temper.sly: {
      Notice.missed:
          '{name} smiles as at an old joke.|{dead} owed me a drink and died before paying. I am choosing to think of you as the interest.',
      Notice.blamed:
          '{name} counts something off on four fingers and does not say what.|{dead} cost me dear. I am not saying you will pay it. I am saying somebody will.',
    },
    Temper.soldier: {
      Notice.missed:
          '{name} looks at your feet, your hands, your guard.|Fought beside {dead} once. Good in a bad hour. If you are half that, you will do.',
      Notice.blamed:
          '{name} keeps a hand near the hilt while you talk.|{dead} left men of mine in a ditch. You are not {dead}. I will remind myself of that, often.',
    },
    Temper.young: {
      Notice.missed:
          '{name} stares, then goes red for staring.|You look a bit like {dead}. {dead} gave me a whole silver once, for nothing. Are you going to die too? Everyone says they always do.',
      Notice.blamed:
          '{name} edges round you, out of reach.|My mam says {dead} was bad news, and you\'ve got the same look. I\'m not scared. I\'m just standing here.',
    },
    Temper.scholar: {
      Notice.missed:
          '{name} turns back several pages in a notebook and taps one.|{dead}. Year {last_year}. One of the few entries I made in good ink. You are making me want to open a fresh page.',
      Notice.blamed:
          '{name} closes the ledger with you in front of it.|There is an outstanding matter from {dead}. It is not your debt. It is, however, your road.',
    },
    Temper.healer: {
      Notice.missed:
          '{name} looks at you the way one looks at a wound already stitched once.|I sat with {dead} at the end of something. Mind yourself better than that. Please.',
      Notice.blamed:
          '{name}\'s jaw sets.|I cleaned up after {dead}. A good deal of it. Whatever you mean to do, do it somewhere I will not have to.',
    },
    Temper.devout: {
      Notice.missed:
          '{name} makes a small sign over you, almost without meaning to.|I pray for {dead} still. I think I will have to add you. You have the same sort of face for it.',
      Notice.blamed:
          '{name} prays under the breath while you speak.|I have asked forgiveness for {dead} for a long time now. It has not come. I do not want to start asking for you.',
    },
  };

  // Each entry is "what they do|what they say".
  static const _voices = <Temper, Map<Notice, String>>{
    Temper.warm: {
      Notice.wounded:
          '{name} stops in the middle of what she was saying and looks at how you are standing.|You are holding that side like it is somebody else\'s. Sit down before you answer me.',
      Notice.worse:
          '{name} looks you over the way she would look over a child come in late.|You were whole when I saw you last. Do not tell me it is nothing. I can see what it is.',
      Notice.mended:
          'Something in {name}\'s shoulders comes down an inch.|You have your colour back. I did not say anything last time. I thought about it for a week.',
      Notice.infamous:
          '{name} does not quite meet your eye.|They tell stories about you on the road now. I have stopped asking people to finish them.',
      Notice.honoured:
          '{name} smiles before she means to.|A carter told me a story about a stranger who kept a promise. He had your walk exactly.',
      Notice.peoples:
          '{name} presses a heel of bread into your hand, still in its cloth.|Somebody left that for you. They would not say who from. That is how you know it is meant.',
      Notice.legendary:
          '{name}\'s eyes go to the {legend} and stay there.|That is not a thing a person just has. One day you will tell me what it cost.',
      Notice.rich:
          '{name} hears your purse before she sees it.|You have done well, or somebody has done badly. I will not ask which today.',
      Notice.poor:
          '{name} finds something to eat in a pocket and puts it in your hand without being asked.|Eat. You can owe me when the world is kinder. It is not a debt, it is bread.',
      Notice.trusts:
          '{name} is quiet a moment, as if deciding to say it.|I have stopped checking the road after you leave. I thought you should know that I used to.',
      Notice.distrusts:
          '{name} keeps an arm\'s length between you.|I am still speaking to you. Do not mistake that for the way it was.',
      Notice.longRoad:
          '{name} looks at you for longer than is polite.|You have been gone long enough that I started telling it as a thing that happened once.',
    },
    Temper.gruff: {
      Notice.wounded:
          '{name} looks at you the way a farmer looks at a lame horse.|You are bleeding where I can see it. Sit, on anything. I have seen what happens to the ones who stand.',
      Notice.worse:
          '{name} grunts.|You had more blood in you last time. Whatever took it, do not go back for the rest.',
      Notice.mended:
          '{name} looks you up and down and finds less to complain of than expected.|You have healed. Good. I had a hole half planned.',
      Notice.legacy:
          '{name} is looking at you oddly, and has been for a while.|You stand like {dead} did. Same lean. I buried that one in my head a long time ago and here is the lean, come back.',
      Notice.infamous:
          '{name} spits to one side, neatly.|I hear your name with a different sort of quiet after it these days. Mind that. Quiet turns.',
      Notice.honoured:
          '{name} scratches a jaw that has not been shaved for it.|Folk say you do what you said you would. Rare. Do not let it go to your head, it is only the least a person can do.',
      Notice.peoples:
          '{name} jerks a thumb back the way you came.|Three households have asked if you are eating. I told them to mind their pots. They sent food anyway.',
      Notice.legendary:
          '{name} looks at the {legend} and then, hard, at you.|My grandmother had a word for people who carry things like that. It was not a kind word and she was mostly right.',
      Notice.rich:
          '{name} eyes your purse.|Coin like that has a smell. Spend it or bury it. Do not carry it past men who are hungry.',
      Notice.poor:
          '{name} fishes the end of a loaf out of a coat and shoves it at you without looking.|Do not thank me. Thanking takes longer than eating.',
      Notice.trusts:
          '{name} says it to the ground, not to you.|I would leave you alone in my house. I have not said that about many and two of those were dogs.',
      Notice.distrusts:
          '{name} does not stop what they are doing.|I know what you did. I am too old to pretend I do not, and too busy to make a speech of it.',
      Notice.longRoad:
          '{name} squints.|You. I had you down as dead or rich. You do not look like either.',
    },
    Temper.formal: {
      Notice.wounded:
          '{name}\'s gaze rests on you a moment longer than courtesy allows.|You are injured. I will not embarrass you by sending for someone. I will merely mention that sitting down exists.',
      Notice.worse:
          '{name} takes in the change in you without remark, and then remarks.|You have been spent since we last spoke. One hopes it was on something that will be remembered correctly.',
      Notice.infamous:
          '{name} chooses the next words with care.|Your name has begun to arrive before you do. In my experience that is useful for one season and expensive for all the rest.',
      Notice.honoured:
          '{name} inclines their head, a precise and measured inch.|It is said you keep your word. I had it checked. It appears to be true, which is inconvenient for several people I know.',
      Notice.peoples:
          '{name} glances toward the noise of the street.|They cheer you in the lower streets. Do be careful. A crowd is a loan, and the terms are never read aloud.',
      Notice.legendary:
          '{name} has noticed the {legend}, and has decided to let you see that it was noticed.|There are three accounts of how that was lost. I look forward to learning which of them you have made false.',
      Notice.rich:
          '{name} notes the weight at your belt.|You have come into funds. Allow me to be the first to congratulate you and the last to ask how.',
      Notice.trusts:
          '{name} sets down what they were holding.|I find I no longer have you watched. I mention it only because the man I had doing it has asked for other work.',
      Notice.distrusts:
          '{name} is perfectly civil. That is the whole of it.|I shall be exact with you from now on. You will find exactness is what I offer people in place of warmth.',
      Notice.longRoad:
          '{name} takes a moment to place you, or pretends to.|It has been some time. People of your sort either return altered or do not return. You have done the first.',
    },
    Temper.sly: {
      Notice.wounded:
          '{name} counts your injuries the way other people count change.|Somebody has been at you. I hope you got a decent price for all that blood.',
      Notice.worse:
          '{name}\'s head tilts.|You have less of you than the last time. I would ask who is winning but I can see the score.',
      Notice.infamous:
          '{name} is amused, which is not the same as friendly.|There is a figure against your description now. I looked. It is flattering, and it is rising.',
      Notice.honoured:
          '{name} sighs.|An honest reputation. Do you know how hard that makes it to do business with you? Everybody will expect me to behave.',
      Notice.peoples:
          '{name} watches a stranger nod to you in passing.|They like you. Cheap to get, that, and dear to keep. Ask me how I know.',
      Notice.legendary:
          '{name}\'s eyes do a sum on the {legend}.|I will not insult you with an offer. I will only say that if it ever goes missing, I would rather not be asked.',
      Notice.rich:
          '{name} hears the purse and brightens like a lamp.|Well now. You have become a much more interesting person since we last spoke.',
      Notice.poor:
          '{name} looks at your belt and winces on your behalf.|Empty. I have been there. The trick is to walk as if it is full. Nobody checks.',
      Notice.trusts:
          '{name} says it lightly, to make it weigh less.|I told you a true thing last time and did not regret it after. That does not happen to me. Do not make it a habit.',
      Notice.distrusts:
          '{name} smiles with everything but the eyes.|I keep accounts. Yours has a line in it now. We need not discuss it. It will keep.',
      Notice.longRoad:
          '{name} looks up, and for once is honestly surprised.|I had a wager you would not be back. Do not look pleased. I bet against you and I meant it.',
    },
    Temper.soldier: {
      Notice.wounded:
          '{name} reads the way you are carrying yourself, quickly, the way it is done in a line.|You are hurt on that side and guarding it. Anyone who means you harm will see it as fast as I did.',
      Notice.worse:
          '{name}\'s eyes go over you once, top to boots.|You have taken damage since I saw you. Rest is not weakness. It is maintenance.',
      Notice.mended:
          '{name} gives a short nod.|You are moving properly again. Good. I had started planning around you being slow.',
      Notice.legacy:
          '{name} has gone still.|I served with one who held a blade that way. {dead}. I did not think to see that grip again on anyone living.',
      Notice.infamous:
          '{name} does not soften it.|I hear what they call you. Fear is a tool. It is also the first thing that gets a commander killed by his own side.',
      Notice.honoured:
          '{name} looks at you squarely.|Your word is good. I have had that from people who had no reason to flatter you. I will plan on it.',
      Notice.peoples:
          '{name} watches people make room for you.|They would follow you. Understand what that means before you let them.',
      Notice.legendary:
          '{name}\'s attention fixes on the {legend}.|That is no common arm. Carry it like you know what it is, or put it away. Half measures get noticed.',
      Notice.trusts:
          '{name} says it as a report.|I would put you on my blind side. There are four people alive I can say that of.',
      Notice.distrusts:
          '{name} keeps a hand free.|I will work beside you because the work needs it. I will not turn my back. Those are two different things.',
      Notice.longRoad:
          '{name} takes a second to be sure of you.|Long time. You look like someone who has been used. So do I. Sit.',
    },
    Temper.young: {
      Notice.wounded:
          '{name} is staring, and too young to hide it.|You are hurt. You are doing the thing where you pretend you are not. My da did that.',
      Notice.worse:
          '{name} counts something under their breath, looking at you.|You were better before. I am only saying. Somebody ought to say.',
      Notice.mended:
          '{name} grins, quick and gone.|You do not walk crooked any more. I was not worried. I only noticed.',
      Notice.infamous:
          '{name} asks it straight, the way only the young can.|Is it true, what they say you did? No. Do not tell me. I would rather not have to decide.',
      Notice.honoured:
          '{name} says it as if reporting the weather.|People say you do not lie. I said I knew that already. I did not, but I do now.',
      Notice.peoples:
          '{name} looks at you sideways.|The little ones play at being you. One of them does your walk. It is quite good.',
      Notice.legendary:
          '{name} cannot stop looking at the {legend}.|Can I hold it? No. I know. I only wanted to have asked.',
      Notice.poor:
          '{name} holds out half of something, already bitten.|I am not hungry. That is a lie but take it anyway.',
      Notice.trusts:
          '{name} scuffs a boot and does not look up.|If you said to run I would run. I would not ask why first. I wanted you to know that is how it is.',
      Notice.longRoad:
          '{name} has grown, and knows you can tell.|You were gone ages. I am taller. You have to say so, that is the rule.',
    },
    Temper.scholar: {
      Notice.wounded:
          '{name} breaks off mid-sentence, distracted by you.|Forgive me, you are injured, and I have been talking. The second is a habit. The first looks more serious.',
      Notice.worse:
          '{name} peers at you with the interest usually kept for a damaged page.|You have deteriorated since our last meeting. I say it as an observation. I am told I should say it as a concern.',
      Notice.legacy:
          '{name} is turning something over, visibly.|There is a name in the record, {dead}. You resemble the account closely enough that I checked the dates. They do not permit it. And yet.',
      Notice.infamous:
          '{name} speaks slowly, as if dictating.|You are becoming a figure in the stories people tell to frighten one another. Those figures seldom get accurate endings.',
      Notice.honoured:
          '{name} looks faintly pleased, the way one is by a source that holds up.|I have three separate accounts of your conduct and they agree. You have no idea how unusual that is.',
      Notice.legendary:
          '{name}\'s hands have risen toward the {legend} of their own accord, and been called back.|That should be in a box. I say that with love. Everything I love should be in a box.',
      Notice.rich:
          '{name} blinks at the sound your purse makes.|You have a great deal of money. I only mention it because paper is costly and I have a list.',
      Notice.trusts:
          '{name} says it without looking up.|I have begun leaving the real notes out when you visit. It was not a decision. I noticed I was doing it.',
      Notice.distrusts:
          '{name} closes the book in front of them, gently, before you can read it.|I answer questions with questions as a rule. With you I have started to answer them with nothing.',
      Notice.longRoad:
          '{name} looks up as though you had only stepped out.|Ah. You. I kept your place. It is rather a long way back now.',
    },
    Temper.healer: {
      Notice.wounded:
          '{name} is already looking at the wound and not at you.|Sit there. No, there, in the light. You should have come to me a day ago and you know it.',
      Notice.worse:
          '{name} takes your wrist without asking and counts.|You are down a good deal since I saw you. Whatever you are about to say, say it lying flat.',
      Notice.mended:
          '{name} looks you over with a workman\'s eye for a job that held.|That has knitted clean. Somebody did right by you, or you were lucky. I will take either.',
      Notice.infamous:
          '{name} keeps working while speaking.|I hear what you have done. I treat whoever is in front of me. That is a rule and it is all it is.',
      Notice.honoured:
          '{name} glances up, briefly.|People I have stitched speak well of you. The dying do not bother to flatter. I weigh it accordingly.',
      Notice.peoples:
          '{name} nods toward the people waiting.|Half of them asked for you before they asked for me. Try to deserve it. I have to work in this town.',
      Notice.poor:
          '{name} waves off the purse you were not reaching for.|There is no charge. There was not going to be one. Stop looking at the floor.',
      Notice.trusts:
          '{name} wipes both hands, slowly.|I would let you hold the lamp. That is as much as I say of anyone.',
      Notice.distrusts:
          '{name} is exact, and no more than exact.|I will treat you. I will not talk to you while I do it.',
      Notice.longRoad:
          '{name} looks at you as at a patient who walked out half healed.|You. I wondered which ditch. Let me see your hands.',
    },
    Temper.devout: {
      Notice.wounded:
          '{name} regards your wounds without pity, which is a kind of respect.|You are marked. Some would call it a sign. I call it blood, and say you should stop losing it.',
      Notice.infamous:
          '{name}\'s voice is quite gentle.|They fear you now. Good. Fear is the first honest prayer most people ever say.',
      Notice.honoured:
          '{name} studies you.|They say you are just. Be careful. The just are the ones the fire asks the most of.',
      Notice.peoples:
          '{name} looks past you, at the people outside.|They have started to believe in you. I know what that weighs. Put it down sometimes, where nobody can see.',
      Notice.legendary:
          '{name} looks at the {legend} as at an altar in the wrong house.|That was made for a purpose. Things like it are patient about being used for another.',
      Notice.trusts:
          '{name} says it plainly.|I have prayed for you by name. I did not expect to. I do not expect you to thank me.',
      Notice.distrusts:
          '{name} does not raise their voice. They have never needed to.|I have forgiven you. Do not confuse that with forgetting. They are different sacraments.',
    },
  };

  /// Lines only this person would say. They win over the shared voice.
  static const _bespoke = <String, Map<Notice, String>>{
    'Mira': {
      Notice.wounded:
          'Mira has stopped listening. She is looking at your side, where the cloth has gone dark.|That wants washing and you want a chair. I have raised a brother and a harvest. Do not argue with me about either.',
      Notice.infamous:
          'Mira turns something over and over in her hands.|A man came through selling ribbons and told a story about you to the whole yard. Tovin asked me if it was true. I said I would ask you. I am asking.',
    },
    'Hendrik': {
      Notice.legacy:
          'Hendrik has gone quiet over his tools, looking at you and somewhere past you.|I mended a strap once for a traveller called {dead}. Paid me in a story and never came back up this road. You hold your shoulders the same. I am an old man. Let me look a minute.',
      Notice.honoured:
          'Hendrik runs a thumb down an edge, testing it.|They say you keep your word. Good. A word is like a blade. It is only worth carrying if it holds when you lean on it.',
    },
    'Aldous': {
      Notice.wounded:
          'Aldous has not looked away from your left side since you came in.|You drop that shoulder when it hurts. I taught better men than you to hide it and they died anyway. Sit down.',
      Notice.infamous:
          'Aldous sets down his cup with great care.|I broke an oath once and have paid for it every day since. I hear your name said the way they used to say mine. Tell me you chose it with your eyes open.',
    },
    'Wren': {
      Notice.wounded:
          'Wren is counting under her breath, the old shepherds\' count, and it is not sheep she is counting.|Yan, tan, tether. Three places you are hurt that I can see. How many that I cannot?',
      Notice.legendary:
          'Wren looks at the {legend} and then away, up at the ridge.|It is warm, is it not. Even from here. Do not tell me where it came from. I know where.',
    },
    'Karr': {
      Notice.wounded:
          'Karr looks you over like a contract she is deciding whether to sign.|You are worth about half what you were yesterday. I say that fondly. Sit down before the price drops again.',
      Notice.rich:
          'Karr hears your purse and laughs, short and real.|Look at you, solvent. Careful. That is how it starts. Next comes a vineyard and then you are no use to anyone.',
    },
    'Sorne': {
      Notice.legendary:
          'Sorne has seen the {legend}. Sorne sees everything that ought to be in a vault.|Do you carry it, or does it carry you? No, do not answer. You will give me the answer you have practised.',
      Notice.legacy:
          'Sorne asks it of the air between you.|What is it called, when a face comes round again? I knew one {dead}. I have kept things of theirs. Should I be keeping them for you?',
    },
    'Halla': {
      Notice.wounded:
          'Halla Wend takes one look and revises a number in her head.|Hurt, left side, a day old. That changes my arithmetic. I thought you should know that I do arithmetic.',
      Notice.honoured:
          'Halla studies you as she would a forged seal that has turned out genuine.|Everything I read says you keep your word. I hate that. It means I cannot use any of my usual methods.',
    },
  };
}
