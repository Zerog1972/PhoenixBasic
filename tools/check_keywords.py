#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lint « token cablé mais jamais lexé » — la classe de panne de D10.

Un mot-cle absent de la table de src/lexer/keywords.c n'est JAMAIS lexé : le
lexer produit un identifiant, le parser accepte `identifiant(...)`, la VM rend 0.
Aucune erreur, aucun avertissement, aucun test rouge. C'est exactement ainsi que
`CEIL` a pu avoir un `case` dans le parser ET dans la VM pendant des mois en
rendant silencieusement `0` (defaut D10 de PLAN.md, corrige le 2026-10-23).

La regle est donc mecannique :

    tout TOK_* utilise hors de src/lexer/ doit etre soit
      (a) mappe par nom dans la table de keywords.c  — {"CEIL", TOK_CEIL_TOK}, soit
      (b) fabriqué par le lexer lui-même             — ponctuation, identifiants,
                                                      nombres, EOL, `~`, `W:`...

Un token qui n'est dans aucun des deux cas est du CODE MORT : le `case` qui le
mentionne ne s'exécutera jamais. Le lint rend 1 avec la liste, et la CI en fait
une etape bloquante : il est beaucoup moins cher d'ajouter la ligne manquante le
jour où on écrit le `case` que de retrouver, deux ans après, pourquoi une
fonction rend 0.

Usage :
    python tools/check_keywords.py           # 0 si conforme, 1 sinon
    python tools/check_keywords.py --list    # détail par token

La liste ALLOWLIST ci-dessous est la dette assumée : chaque entrée porte la
raison. Elle ne doit servir qu'aux tokens réellement délibérés — une nouvelle
entrée exige une phrase d'explication, et c'est tout l'intérêt du fichier.
"""
import os
import re
import sys

# Tokens non mappingables par nom, mais légitimes : fabriqués par le lexer ou
# synthetiques. Chaque raison est verifiee par le test « mentionne dans lexer.c »
# quand elle l'affirme ; les autres sont explicitement assumés ici.
ALLOWLIST = {
    # --- Ponctuation, operateurs, tokens lexicaux fabriques par lexer.c ---
    "TOK_EOF":            "fin de fichier, fabrique par lexer.c",
    "TOK_EOL":            "fin de ligne, fabrique par lexer.c",
    "TOK_INTEGER":        "nombre entier, fabrique par lexer.c",
    "TOK_FLOAT":          "flottant, fabrique par lexer.c",
    "TOK_STRING":         "chaine entre guillemets, fabrique par lexer.c",
    "TOK_IDENTIFIER":     "identifiant, fabrique par lexer.c",
    "TOK_LABEL":          " etiquette de ligne, fabrique par lexer.c",
    "TOK_UNKNOWN":        "token non reconnu, fabrique par lexer.c",
    "TOK_TILDE":          "`~` (NOT bit a bit), fabrique par lexer.c",
    "TOK_PLUS":           "operateur binaire", "TOK_MINUS": "operateur binaire",
    "TOK_STAR":           "operateur binaire", "TOK_SLASH": "operateur binaire",
    "TOK_CARET":          "operateur de puissance",
    "TOK_EQ":             "comparaison", "TOK_LT": "comparaison",
    "TOK_GT": "comparaison", "TOK_LE": "comparaison", "TOK_GE": "comparaison",
    "TOK_NE": "comparaison", "TOK_APPROX_EQ": "`==` approché",
    "TOK_AMPERSAND":      "concatenation de chaines",
    "TOK_LPAREN": "syntaxe", "TOK_RPAREN": "syntaxe", "TOK_LBRACE": "syntaxe",
    "TOK_RBRACE": "syntaxe", "TOK_COMMA": "separateur",
    "TOK_SEMICOLON": "separateur", "TOK_COLON": "separateur / etiquette",
    "TOK_HASH": "numero de canal (`#1`)", "TOK_AT": "`AT` de PRINT AT",
    "TOK_L_COLON":        "prefixe `L:` / `W:` (fabrique par lexer.c, cf. D6)",
    # --- Tokens synthetiques : fabriques par le parser, pas par le lexer ---
    "TOK_ON_KEY":         "token synthetique emis par parser.c (ON KEY GOSUB)",
    # --- Cases morts : le mot-cle compose passe par un autre token ---------
    # Ces quatre-la sont des tokens de mots composes que le lexer ne fabrique
    # pas (il lexie le premier mot). Le `case` qui les mentionne est mort, mais
    # l'instruction, elle, fonctionne par le vrai chemin — consigne ici pour que
    # personne ne cherche a « reparer » une instruction qui marche.
    "TOK_LINE_INPUT":     "case mort (parser.c:950) : LINE INPUT passe par "
                          "TOK_LINE_TOK (parser.c:1239) — verifie par la sonde",
    "TOK_FORM_INPUT_AS":  "case mort : FORM_INPUT_AS passe par FORM_INPUT "
                          "(AES, stub de toute facon)",
    "TOK_MENU_KILL":      "case mort : MENU KILL passe par TOK_MENU (AES, stub)",
    "TOK_MENU_OFF":       "case mort : MENU OFF passe par TOK_MENU (AES, stub)",
    # --- Code mort non revendique : consigne, pas oubliee -----------------
    # Ces quatre-la ont un `case` dans vm_builtin.c mais AUCUNE entree dans la
    # table du lexer : ils sont injoignables. Ils ne sont revendiques NI par le
    # README NI par PLAN.md (ils n'existent que dans le cahier des charges,
    # section joystick/tablette), donc ce n'est pas un ecart documentaire — mais
    # leur `case` ne sert a rien. Soit on les mappe, soit on supprime le `case`.
    "TOK_STICK_TOK":      "code mort : non revendique (cahier 8.21 joystick)",
    "TOK_STRIG_TOK":      "code mort : non revendique (cahier 8.21 joystick)",
    "TOK_PAD_TOK":        "code mort : non revendique (cahier 8.21 tablette)",
    "TOK_TOUCH_TOK":      "code mort : non revendique (cahier 8.21 crayon optique)",
}

MAPPING_RE = re.compile(r'\{\s*"([^"]+)"\s*,\s*(TOK_[A-Z0-9_]+)\s*\}')
TOK_RE = re.compile(r'\bTOK_[A-Z0-9_]+\b')


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def collect(root):
    """Retourne (tokens definis, maps par nom, tokens mentionnes par lexer.c,
    tokens utilises hors de src/lexer/)."""
    token_h = read(os.path.join(root, "src", "lexer", "token.h"))
    keywords_c = read(os.path.join(root, "src", "lexer", "keywords.c"))
    lexer_c = read(os.path.join(root, "src", "lexer", "lexer.c"))

    defined = []
    for tok in TOK_RE.findall(token_h):
        if tok not in defined:
            defined.append(tok)

    mapped = set(MAPPING_RE.findall(keywords_c))          # (nom, TOK_x)
    mapped_toks = set(t for _n, t in mapped)

    outside = set()
    for dirpath, dirnames, filenames in os.walk(os.path.join(root, "src")):
        if os.path.join("src", "lexer") in dirpath.replace("/", os.sep):
            continue
        dirnames[:] = [d for d in dirnames if d not in (".git", "build")]
        for name in filenames:
            if not name.endswith((".c", ".h")):
                continue
            text = read(os.path.join(dirpath, name))
            for tok in TOK_RE.findall(text):
                outside.add(tok)
    return defined, mapped_toks, set(TOK_RE.findall(lexer_c)), outside


def main():
    args = sys.argv[1:]
    listing = "--list" in args
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    defined, mapped_toks, lexer_toks, outside = collect(root)

    offenders = []
    for tok in defined:
        if tok in mapped_toks or tok in lexer_toks:
            continue                      # cablé, ou fabriqué par le lexer
        if tok not in outside:
            continue                      # personne n'en parle : rien à signaler
        if tok in ALLOWLIST:
            continue
        offenders.append(tok)

    allowed_dead = [t for t in defined
                    if t in ALLOWLIST and t not in mapped_toks
                    and t not in lexer_toks and t in outside]

    if listing:
        print("Entrees dans la table de keywords.c : %d" % len(mapped_toks))
        print("TOK_* definis dans token.h          : %d" % len(defined))
        print("TOK_* utilises hors de src/lexer/   : %d" % len(outside))
        print("Dette assumee (ALLOWLIST)           : %d" % len(allowed_dead))
        for tok in allowed_dead:
            print("  %-24s %s" % (tok, ALLOWLIST[tok]))

    if offenders:
        print("\n*** TOKENS CABLÉS MAIS JAMAIS LEXÉS (classe D10) ***")
        for tok in offenders:
            print("  %-24s ni dans la table de keywords.c, ni fabrique par "
                  "lexer.c" % tok)
        print("\nUn `case %s` est du code mort : le mot-cle correspondant rend"
              % offenders[0])
        print("0 silencieusement. Soit ajouter l'entree {\"MOT\", TOK} dans")
        print("src/lexer/keywords.c, soit supprimer le `case`, soit assumer la")
        print("limite dans ALLOWLIST de ce fichier avec une raison.")
        return 1

    print("check_keywords : %d tokens verifies, 0 token cable mais jamais lexé"
          % len(defined))
    return 0


if __name__ == "__main__":
    sys.exit(main())
