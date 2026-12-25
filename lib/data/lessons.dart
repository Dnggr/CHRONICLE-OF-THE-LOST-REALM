/// What a life teaches. After each great event the hero sees it through
/// somebody else's eyes and then says what they take from it. No answer
/// is the right one: each is true, and each makes a different person.
///
/// A lesson raises one attribute by one, can be passed on to a frightened
/// boy at a fire (`taught_lesson`), and is cut on the hero's stone for the
/// next hero to begin with. Scenes read them as `lesson.<id> == true`.
class Lesson {
  final String id;

  /// Two to six words, for tags and lists.
  final String title;

  /// The lesson itself, as one person would say it to another.
  final String line;

  /// The attribute it raises by one.
  final String attribute;

  const Lesson(this.id, this.title, this.line, this.attribute);
}

class Lessons {
  static const all = <Lesson>[
    // The harvest.
    Lesson('share', 'Share while it is small',
        'A little, shared, goes further than a lot, hidden.', 'charisma'),
    Lesson(
        'ask',
        'Ask before you are desperate',
        'Ask for help early. Most people are only waiting to be asked.',
        'wisdom'),
    Lesson(
        'small',
        'Do the part in front of you',
        'You cannot fix it all. Do the part in front of you, and do it well.',
        'constitution'),
    // The Salt Road.
    Lesson(
        'other_side',
        'The other side has a mother too',
        'The person across from you is somebody\'s child, and is frightened '
            'too.',
        'wisdom'),
    Lesson(
        'speak_early',
        'Speak while it is small',
        'Say the unfair thing out loud while it is small. Silence only lets '
            'it grow.',
        'charisma'),
    Lesson(
        'anger',
        'Anger is a match, not a map',
        'Anger can light the fire. It cannot tell you where to go.',
        'intelligence'),
    // The war.
    Lesson(
        'say_it',
        'Say it while they can hear',
        'Tell people you love them today. Tomorrow is not promised.',
        'charisma'),
    Lesson('cost', 'Count the cost first',
        'Before you fight for a thing, ask who will pay for it.', 'wisdom'),
    Lesson(
        'grief',
        'Grief is love, still working',
        'It hurts because you loved. Give that love somewhere to go.',
        'constitution'),
    // The Sun Temple.
    Lesson('doubt', 'Go slowly when you are sure',
        'The surer you are, the more gently you should walk.', 'intelligence'),
    Lesson(
        'forgive',
        'Put it down',
        'To forgive is not to say it was fine. It is to stop carrying it.',
        'wisdom'),
    Lesson(
        'differ',
        'Love someone who disagrees',
        'You can sit at one table with a person and still not agree.',
        'charisma'),
    // The dragon.
    Lesson('ask_why', 'Ask why before you strike',
        'What looks like rage is very often pain. Ask first.', 'intelligence'),
    Lesson(
        'guard',
        'Everything fierce is guarding something',
        'Find out what a person is guarding, and you will know them.',
        'wisdom'),
    Lesson(
        'taken',
        'Somebody is missing it',
        'Before you keep what you found, ask who is looking for it.',
        'dexterity'),
    // The plague.
    Lesson(
        'stay_close',
        'Being there is enough',
        'You do not have to fix it. Sit down. Stay. That is the help.',
        'constitution'),
    Lesson('rest', 'Rest is part of the work',
        'Put it down before you drop it. Tired hands help nobody.', 'strength'),
    Lesson('limits', 'You can do it right and still lose',
        'If you did your best and it failed, you did not fail.', 'wisdom'),
    // The crown.
    Lesson(
        'mask',
        'Everybody is a little afraid',
        'Even the great ones are guessing. You are allowed to guess too.',
        'charisma'),
    Lesson(
        'chair',
        'A title is a job',
        'Being in charge is not a prize. It is a job, and it is for other '
            'people.',
        'intelligence'),
    Lesson('quiet', 'Listen to the quiet ones',
        'The quietest person in the room has often seen the most.', 'wisdom'),
    // The red ships.
    Lesson(
        'stranger',
        'Nobody leaves home for fun',
        'Before you hate where a stranger has arrived, ask what they left.',
        'wisdom'),
    Lesson(
        'home',
        'Home is who counts you',
        'Home is not a place. It is whoever notices you are missing.',
        'charisma'),
    Lesson(
        'boundary',
        'Kind can still say no',
        'You can understand a person with all your heart, and still say no.',
        'strength'),
    // The Legion.
    Lesson(
        'now',
        'Notice the good part',
        'Bread, a fire, a hand on your head. This is the good part. Notice it.',
        'wisdom'),
    Lesson(
        'loyal',
        'When it is dark, do not leave',
        'You will not always know what to do. You can always stay.',
        'constitution'),
    Lesson(
        'attention',
        'Love is paying attention',
        'Know what your people had for breakfast. Love is made of small '
            'things.',
        'intelligence'),
  ];

  static final _byId = {for (final l in all) l.id: l};
  static Lesson? byId(Object? id) => _byId[id];
}
