"""Me 262 cockpit rebuild (2026-12-24 user review): the placard / label / screw sheet, pure Python (no bpy).

One 2048 sheet (assets/textures_me262/me262_ck_decals.png, painted by textures/make_cockpit_art_ck2.py with our own alphabet me262_ck_font.py).
DECALS: name -> dict(w, h (metres, pre-scale), style, lines [(text, cap height m)]). rect(name) packs them (shelves, fixed order) and uv()
gives the texture coordinates. German period wording, our own layout and lettering.
"""
SHEET = 2048
PX = 7000.0                    # texels per metre
PAD = 5
_T = 0.0036


def _tag(text, h=_T, w=None, style='tag'):
    import me262_ck_font as F
    return dict(w=w or round(F.width(text) * h + 0.007, 4), h=round(h * 1.95, 4), style=style, lines=[(text, h)])


FUSES_A = ['Heizung', 'Staurohr', 'Kennlicht', 'Geräte', 'Sender', 'Umformer', 'Pumpe vorn', 'Pumpe hint.', 'Trimmung', 'Funk']
FUSES_B = ['Empfänger', 'Anlasser L', 'Anlasser R', 'Zündung', 'Waffen', 'Revi', 'Bordnetz', 'Fahrwerk', 'Klappen', 'Leuchten']

DECALS = {
    'gasdruck': _tag('Gasdruck'), 'gastemp': _tag('Gas-Temp'), 'schmier': _tag('Schmierstoffdruck', 0.0034), 'einspritz': _tag('Einspritzdruck', 0.0034),
    'vorn': _tag('Vorratsanzeige vorn', 0.0033), 'hinten': _tag('Vorratsanzeige hinten', 0.0033),
    'zu': _tag('Zu', 0.0050), 'auf': _tag('Auf', 0.0050), 'ein': _tag('Ein', 0.0044), 'aus': _tag('Aus', 0.0044),
    'scharf': _tag('Scharf', 0.0055, style='bare'), 'dauer': _tag('Dauerfeuer', 0.0055, style='bare'),
    'fahrt_ab': _tag('Klappen', 0.0044), 'kabine': _tag('Kabinenheizung', 0.0038), 'trimm': _tag('Seitenruder-Trimmung', 0.0040),
    'landekl': _tag('Landeklappen', 0.0036, style='red'), 'fahrwerk': _tag('Fahrwerk', 0.0036), 'frequenz': _tag('Frequenzabgleich', 0.0040),
    'm8': _tag('M8', 0.0042), 'm9': _tag('M9', 0.0042), 'm10': _tag('M10', 0.0042), 'm11': _tag('M11', 0.0042), 'm12': _tag('M12', 0.0042),
    'bugrad': dict(w=0.012, h=0.056, style='tag_v', lines=[('Bugradbremse', 0.0052)]),
    'drehzahl': dict(w=0.026, h=0.014, style='tag', lines=[('Drehzahl-', 0.0036), ('schalter', 0.0036)]),
    'knopf': dict(w=0.050, h=0.050, style='bluebox', lines=[('Knopf', 0.0038), ('ziehen', 0.0038)]),
    'redbox': dict(w=0.044, h=0.036, style='redbox', lines=[('Bei Fahrwerks-', 0.0036), ('störung:', 0.0036), ('Erst: Aus', 0.0052), ('Dann: Ein', 0.0052)]),
    'achtung': dict(w=0.040, h=0.044, style='tag', lines=[('ACHTUNG!', 0.0050), ('Beim Anlassen', 0.0032), ('beachten, daß', 0.0032), ('Knöpfe nicht', 0.0032), ('gedrückt sind', 0.0032)]),
    'starter': dict(w=0.020, h=0.036, style='tag2', lines=[('STARTER', 0.0030), ('Betätigung', 0.0021), ('nur wenn', 0.0021), ('Maschine', 0.0021), ('FREI', 0.0046)]),
    'tippen': dict(w=0.034, h=0.015, style='tag', lines=[('Tupfer: drücken', 0.0030), ('Anlasser: ziehen', 0.0030)]),
    'hebel': dict(w=0.062, h=0.011, style='tag', lines=[('ACHTUNG! Hebel nur langsam bewegen', 0.0026)]),
    'haube': dict(w=0.050, h=0.013, style='red', lines=[('Haubennotabwurf', 0.0044)]),
    'swa_red': dict(w=0.052, h=0.0085, style='red', lines=[('Vor dem Öffnen entladen!', 0.0032)]),
    'swa': dict(w=0.056, h=0.050, style='table', lines=[('SWA 10 B', 0.0050), ('Vor dem Start', 0.0026)]),
    'stickplate': dict(w=0.018, h=0.026, style='white', lines=[('KG 14', 0.0026), ('A B1', 0.0026), ('B2 C', 0.0026), ('Bord', 0.0026)]),
    'o2plate': dict(w=0.034, h=0.018, style='tag', lines=[('Atemgerät', 0.0030), ('Druck prüfen', 0.0026), ('Öffnen links', 0.0026)]),
    'fuses_a': dict(w=0.250, h=0.0115, style='fuse', lines=[(t, 0.0026) for t in FUSES_A]),
    'fuses_b': dict(w=0.250, h=0.0115, style='fuse', lines=[(t, 0.0026) for t in FUSES_B]),
    'counter': dict(w=0.066, h=0.090, style='counter', lines=[]),
    'trimscale': dict(w=0.038, h=0.030, style='trimscale', lines=[]),
    'lampplate': dict(w=0.066, h=0.050, style='lampplate', lines=[('L', 0.0040), ('B', 0.0040), ('R', 0.0040)]),
    'freqdial': dict(w=0.050, h=0.050, style='freqdial', lines=[]), 'selector': dict(w=0.044, h=0.044, style='selector', lines=[]),
    'kompass_l': dict(w=0.030, h=0.040, style='table', lines=[('Deviation', 0.0034)]),
    'screw': dict(w=0.024, h=0.024, style='screw', lines=[]), 'hex': dict(w=0.024, h=0.024, style='hex', lines=[]),
    'sector': dict(w=0.036, h=0.036, style='sector', lines=[]), 'los': _tag('Los', 0.0050, style='bare'), 'fest': _tag('Fest', 0.0050, style='bare'),
    'strip_term': dict(w=0.090, h=0.024, style='terminal', lines=[]),
}


def _pack():
    out, x, y, row = {}, PAD, PAD, 0
    for n in sorted(DECALS, key=lambda k: (-DECALS[k]['h'], -DECALS[k]['w'], k)):
        d = DECALS[n]
        w, h = int(round(d['w'] * PX)), int(round(d['h'] * PX))
        if x + w + PAD > SHEET:
            x, y, row = PAD, y + row + 2 * PAD, 0
        out[n] = (x, y, w, h)               # from the TOP left of the sheet, texels
        x += w + 2 * PAD; row = max(row, h)
        assert y + h + PAD <= SHEET, 'decal sheet full'
    return out


RECT = _pack()


def uv(name, u, v):
    """texture coordinates of (u right, v up) in 0..1 on a decal."""
    x, y, w, h = RECT[name]
    return (x + 0.5 + u * (w - 1)) / SHEET, 1.0 - (y + 0.5 + (1 - v) * (h - 1)) / SHEET
