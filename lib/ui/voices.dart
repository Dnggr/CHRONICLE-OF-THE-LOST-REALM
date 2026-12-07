import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'pixel.dart';

/// How a person's spoken lines look: every voice is a pixel face chosen
/// for who they are. Narration and anyone unlisted speak in [Voice.common].
enum Voice {
  /// Court and crown: pixel blackletter.
  noble,

  /// Temple, sea-priests and seers: pixel calligraphy.
  sacred,

  /// Soldiers, raiders and hard women and men: blunt capitals.
  rough,

  /// Children and the very young: round and friendly.
  young,

  /// Clerks, record-keepers, the precise: a typewriter hand.
  scholar,

  /// The dead and what speaks through them: a cold scanline face.
  eerie,

  /// Everyone else.
  common,
}

class Voices {
  static const _bySpeaker = <String, Voice>{
    'King Aldric': Voice.noble,
    'Ysolde': Voice.noble,
    'Elowen': Voice.noble,
    'Petra': Voice.noble,
    'Tobias': Voice.noble,
    'Halvern': Voice.noble,
    'Vesper': Voice.sacred,
    'Quill': Voice.sacred,
    'Yssa': Voice.sacred,
    'Sorne': Voice.sacred,
    'Maren': Voice.sacred,
    'Karr': Voice.rough,
    'Ruddock': Voice.rough,
    'Torvald': Voice.rough,
    'Reyva': Voice.rough,
    'Threska': Voice.rough,
    'Aldous': Voice.rough,
    'Iska': Voice.rough,
    'Dagna': Voice.rough,
    'Tollkeeper': Voice.rough,
    'Wren': Voice.young,
    'Pip': Voice.young,
    'Tovin': Voice.young,
    'Tamsin': Voice.young,
    'Tilde': Voice.young,
    'Corenna': Voice.scholar,
    'Wexler': Voice.scholar,
    'Yeva': Voice.scholar,
    'Herald Unbound': Voice.eerie,
    'Once-Ser Aldous': Voice.eerie,
    'Standard-Bearer': Voice.eerie,
  };

  static Voice of(String speaker) => _bySpeaker[speaker] ?? Voice.common;

  /// A spoken line at roughly the visual size [size] gives in the
  /// common voice; each face is scaled so they read alike.
  static TextStyle line(Voice voice, double size, Color color) {
    switch (voice) {
      case Voice.noble:
        return GoogleFonts.jacquard12(
            fontSize: size * 1.3, color: color, height: 1.3);
      case Voice.sacred:
        return GoogleFonts.jacquardaBastarda9(
            fontSize: size * 1.1, color: color, height: 1.45);
      case Voice.rough:
        return GoogleFonts.silkscreen(
            fontSize: size * 0.82, color: color, height: 1.5);
      case Voice.young:
        return GoogleFonts.pixelifySans(
            fontSize: size * 1.02, color: color, height: 1.45);
      case Voice.scholar:
        return GoogleFonts.vt323(
            fontSize: size * 1.3, color: color, height: 1.2);
      case Voice.eerie:
        return GoogleFonts.sixtyfour(
            fontSize: size * 0.68, color: color, height: 1.7);
      case Voice.common:
        return Px.body(size, color, height: 1.45);
    }
  }
}
