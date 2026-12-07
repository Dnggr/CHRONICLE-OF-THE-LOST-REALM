import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'pixel.dart';

/// How a person's spoken lines look: every voice is a readable face chosen
/// for who they are. Narration and anyone unlisted speak in [Voice.common].
enum Voice {
  /// Court and crown: an elegant court hand.
  noble,

  /// Temple, sea-priests and seers: old printed scripture.
  sacred,

  /// Soldiers, raiders and hard women and men: a blunt slab.
  rough,

  /// Children and the very young: round and friendly.
  young,

  /// Clerks, record-keepers, the precise: a typewriter hand.
  scholar,

  /// The dead and what speaks through them: cold carved capitals.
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
  /// common voice; each face is scaled so they read alike. Every voice is
  /// set in italics, so speech leans away from the narration around it.
  static TextStyle line(Voice voice, double size, Color color) {
    const tilt = FontStyle.italic;
    switch (voice) {
      case Voice.noble: // a court hand: Cormorant Garamond
        return GoogleFonts.cormorantGaramond(
            fontSize: size * 1.18,
            color: color,
            height: 1.35,
            fontWeight: FontWeight.w600,
            fontStyle: tilt);
      case Voice.sacred: // old print, like a psalter: IM Fell English
        return GoogleFonts.imFellEnglish(
            fontSize: size * 1.08, color: color, height: 1.45, fontStyle: tilt);
      case Voice.rough: // a sturdy slab: Bitter
        return GoogleFonts.bitter(
            fontSize: size * 0.95,
            color: color,
            height: 1.5,
            fontWeight: FontWeight.w500,
            fontStyle: tilt);
      case Voice.young: // round and quick: Nunito
        return GoogleFonts.nunito(
            fontSize: size * 1.0,
            color: color,
            height: 1.5,
            fontWeight: FontWeight.w500,
            fontStyle: tilt);
      case Voice.scholar: // the clerk's typewriter: Courier Prime
        return GoogleFonts.courierPrime(
            fontSize: size * 0.95, color: color, height: 1.5, fontStyle: tilt);
      case Voice.eerie: // an inscription that talks: Cinzel Decorative
        return GoogleFonts.cinzelDecorative(
            fontSize: size * 0.92, color: color, height: 1.55, fontStyle: tilt);
      case Voice.common:
        return Px.body(size, color, height: 1.45).copyWith(fontStyle: tilt);
    }
  }
}
