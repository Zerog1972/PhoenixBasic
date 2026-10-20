#!/usr/bin/env python3
"""Sonde de couverture reelle des fonctions GFA Basic 3.5.

Un mini-programme .bas par fonction, execute avec gfabasic, puis classification :

  OK        : s'est execute sans erreur ET (si attendu fourni) la sortie contient
              la valeur attendue.  <- seul statut qui autorise un ✅ dans PLAN.md
  VALUE     : execute mais valeur de sortie inattendue (semantic bug)
  PARSE     : rejeté par le parser (fonction non cablée ou syntaxe differente)
  RUNTIME   : erreur runtime GFA
  CRASH     : code retour anormal de l'hote (0xC0000005, etc.)
  TIMEOUT   : ne rendrait pas la main
  EXIT<n>   : code retour non nul « normal » (FATAL, QUIT n)

Outil de revue de documentation : il produit les tableaux de PLAN.md.
Ce n'est PAS la suite de tests (celle-la est `make test-all`).

Regles d'ecriture des sondes (contraintes de l'interprete) :
  - pas de lignes numerotees : etiquettes nommees uniquement (`deb:` / `GOTO deb`)
  - pas de `:` separateur d'instructions
  - un gestionnaire `ON ERROR GOTO lbl` doit etre echappe par un `GOTO`
  - une sonde par instruction : une erreur arrete le programme

Usage :
  python tools/probe_features.py [chemin/gfabasic[.exe]]
  python tools/probe_features.py --markdown   # tableau Markdown pour PLAN.md
"""

import os
import re
import subprocess
import sys
import tempfile

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

# (nom, groupe, lignes, attendu_dans_la_sortie_ou_None, statut_documente)
# statut_documente = ce que PLAN.md/README pretendent : OK / PARTIEL / STUB / MANquant
PROBES = [
    # ---------------- Priorite B : graphismes restants ----------------
    ("BITBLT", "B", ["BITBLT 0,0,10,10 TO 20,20", "END"], None, "MANquant"),
    ("VSETCOLOR", "B", ["VSETCOLOR 1, 4158", "END"], None, "MANquant"),
    ("ARECT", "B", ["ARECT 5,5,20,20", "END"], None, "MANquant"),
    ("BOUNDARY", "B", ["BOUNDARY 0,0,50,50", "END"], None, "MANquant"),
    ("DRAW(q)", "B", ["PRINT DRAW(0)", "END"], None, "MANquant"),
    # ---------------- Priorite B : deja fait (non regression) ---------
    ("PLOT", "B-ok", ["PLOT 10,10", "END"], None, "OK"),
    ("POINT/PTST", "B-ok", ["PRINT POINT(10,10)", "END"], None, "OK"),
    ("DRAW tortue", "B-ok", ['DRAW "UR10"', "END"], None, "OK"),
    ("ALINE(4)", "B-ok", ["ALINE 1,1,40,40", "END"], None, "OK"),
    ("HLINE", "B-ok", ["HLINE 10,50,30", "END"], None, "OK"),
    ("RBOX(4)", "B-ok", ["RBOX 2,2,10,10", "END"], None, "OK"),
    ("PRBOX(4)", "B-ok", ["PRBOX 1,1,8,8", "END"], None, "OK"),
    ("PELLIPSE(6)", "B-ok", ["PELLIPSE 5,5,20,15,2,2", "END"], None, "OK"),
    ("SETDRAW", "B-ok", ["SETDRAW 1,1,255,3", "END"], None, "OK"),
    ("FILL", "B-ok", ["BOX 0,0,30,30", "FILL 5,5,1", "END"], None, "OK"),
    ("CLIP", "B-ok", ["CLIP 1,1,40,40", "END"], None, "OK"),
    ("ACLIP(4)", "B-ok", ["DIM c(3)", "ACLIP 1,1,40,40", "END"], None, "OK"),
    ("TEXT", "B-ok", ['TEXT 2,2,"bonjour"', "END"], None, "OK"),
    ("ATEXT", "B-ok", ["DIM f(2)", "ATEXT f(),3,3", "END"], None, "OK"),
    ("ACHAR", "B-ok", ["DIM f(2)", "ACHAR f()", "END"], None, "OK"),
    # Forme `n, pts&()` : CORRIGEE le 2026-10-19 (defaut D7).
    # Le mode de OP_POLY_GFX est desormais dans operand2 ; il ecrasait le pointeur de
    # variable tableau dans l'union operand -> AV systematique.
    # Regression suivie par tests/test_poly.bas.
    ("POLYLINE n,pts", "B-ok", ["DIM p(7)", "POLYLINE 4, p()",
                                'PRINT "PL-OK"', "END"], "PL-OK", "OK"),
    ("POLYFILL n,pts", "B-ok", ["DIM p(7)", "POLYFILL 4, p()",
                                'PRINT "PF-OK"', "END"], "PF-OK", "OK"),
    ("POLYMARK n,pts", "B-ok", ["DIM p(7)", "POLYMARK 4, p()",
                                'PRINT "PM-OK"', "END"], "PM-OK", "OK"),
    ("APOLY n,pts", "B-ok", ["DIM p(7)", "APOLY 4, p()",
                             'PRINT "AP-OK"', "END"], "AP-OK", "OK"),
    ("CURVE n,pts", "B-ok", ["DIM p(7)", "CURVE 4, p()",
                             'PRINT "CV-OK"', "END"], "CV-OK", "OK"),
    # Erreurs GFA du cahier 11.2 posees par ces instructions.
    ("POLYLINE > 128 pts (err 27)", "D7",
     ["DIM big(260)", "POLYLINE 129, big()", 'PRINT "PAS VU"', "END"], None,
     "DOIT-ECHOUER"),
    ("POLYLINE tab 2D (err 28)", "D7",
     ["DIM two(2,2)", "POLYLINE 2, two()", 'PRINT "PAS VU"', "END"], None,
     "DOIT-ECHOUER"),
    ("POLYLINE tab trop petit (err 29)", "D7",
     ["DIM s(5)", "POLYLINE 4, s()", 'PRINT "PAS VU"', "END"], None,
     "DOIT-ECHOUER"),
    ("POLYLINE sur scalaire (err 15)", "D7",
     ["s = 1", "POLYLINE 2, s", 'PRINT "PAS VU"', "END"], None, "DOIT-ECHOUER"),
    ("POLYLINE pts sur pile", "D7",
     ["POLYLINE 2, 10,10,20,20", 'PRINT "OK"', "END"], None, "MANquant"),
    ("SETCOLOR(2)", "B-ok", ["SETCOLOR 1, 4158", "END"], None, "OK"),
    ("MODE", "B-ok", ["MODE 2", "END"], None, "OK"),
    ("HARDCOPY", "B-ok", ['HARDCOPY', 'PRINT "HC"', "END"], "HC", "PARTIEL"),
    ("GET/PUT bitmap", "B-ok", ['DIM g(200)', "GET 0,0,10,10,g$", "PUT 5,5,g$",
                                'PRINT "GP"', "END"], "GP", "OK"),
    # ---------------- Instructions diverses B5 ------------------------
    ("SETTIME", "B5", ['SETTIME "12:00:00", "01/01/2025"', 'PRINT "T="; TIME$',
                       "END"], "T=12:00:00", "OK"),
    # Le tri correct exige DIM q(5) pour 5 valeurs : DIM a(n) alloue n elements
    # et le tri est borne a total_elements (PLAN.md D8/D9).
    ("QSORT (DIM n+1)", "B5", ["DIM q(5)", "q(0)=5", "q(1)=2", "q(2)=9",
                               "q(3)=1", "q(4)=7", "QSORT q(), 0, 4",
                               'PRINT "Q=";q(0);q(1);q(2);q(3);q(4)', "END"],
     "Q=12579", "OK"),
    # DIM a(n) couvre 0..n depuis la correction D8 : DIM q(4) contient bien
    # les 5 valeurs et QSORT trie toute la plage demandee.
    ("QSORT (DIM n)", "B5", ["DIM q(4)", "q(0)=5", "q(1)=2", "q(2)=9",
                             "q(3)=1", "q(4)=7", "QSORT q(), 0, 4",
                             'PRINT "Q=";q(0);q(1);q(2);q(3);q(4)', "END"],
     "Q=12579", "OK"),
    ("SSORT (bornes hautes)", "B5", ["DIM e(3)", "e(0)=4", "e(1)=1",
                                     "e(2)=3", "e(3)=2", "SSORT e(), 0, 3",
                                     'PRINT "S=";e(0);e(1);e(2);e(3)', "END"],
     "S=1234", "OK"),
    ("DELETE", "B5", ["DIM d(3)", "d(0)=1", "d(1)=2", "d(2)=3", "DELETE d(1)",
                      'PRINT "D=";d(0);d(1);d(2)', "END"], "D=130", "OK"),
    ("INSERT", "B5", ["DIM e(3)", "e(0)=1", "e(1)=2", "e(2)=3", "INSERT e(1), 9",
                      'PRINT "I=";e(0);e(1);e(2)', "END"], "I=192", "OK"),
    ("SWAP", "B5", ["a=1", "b=2", "SWAP a, b", 'PRINT "SW=";a;b', "END"],
     "SW=21", "OK"),
    ("FATAL", "B5", ['PRINT "AVANT"', 'FATAL "stop"', 'PRINT "JAMAIS"', "END"],
     "AVANT", "OK"),
    # ---------------- C4 MAT ------------------------------------------
    # Quatre formes seulement sont justes : SET (constante), CPY, TRANS et
    # PRINT. Les formes « expression » (ADD/SUB/MUL/ABS) s'executent mais rendent
    # une valeur fausse : une sonde sans valeur attendue ne voit donc RIEN, et
    # c'est exactement ainsi que l'ancien PLAN.md a pu annoncer MAT « fait ».
    # D'ou une valeur attendue par sonde, et le mode VAUX-FAUX pour les faux.
    #
    # Racine mesuree le 2026-10-19 : dans une expression de type
    # « b() + a() », l'operande cote variable DIM est lu dans un buffer non
    # relie au tableau (toujours 0) — ADD rend b(), MUL rend 0, ABS rend 0,
    # SUB rend -b(). Et mat_create_array() force base = 0, ce qui rend toute
    # forme recreee incoherente des qu'on est en OPTION BASE 1.
    ("MAT SET valeur", "C4", ["DIM a(1,1)", "MAT a = 2",
                              'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=2222", "OK"),
    ("MAT CPY valeur", "C4", ["DIM a(1,1)", "DIM b(1,1)", "MAT a = 3",
                              "MAT b() = a()",
                              'PRINT "V=";b(0,0);b(0,1);b(1,0);b(1,1)', "END"],
     "V=3333", "OK"),
    ("MAT TRANS valeur", "C4", ["DIM a(1,1)", "DIM b(1,1)", "a(0,0)=1",
                                "a(0,1)=2", "a(1,0)=3", "a(1,1)=4",
                                "MAT b() = TRANS(a())",
                                'PRINT "V=";b(0,0);b(0,1);b(1,0);b(1,1)', "END"],
     "V=1324", "OK"),
    ("MAT PRINT", "C4", ["DIM a(1,1)", "MAT a = 7", "MAT PRINT a()",
                         'PRINT "FIN"', "END"], "FIN", "OK"),
    ("MAT ADD (valeur)", "D8'", ["DIM a(1,1)", "DIM b(1,1)", "MAT a = 2",
                                 "MAT b = 5", "MAT a = b() + a()",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=7777", "VAUX-FAUX"),
    ("MAT SUB (valeur)", "D8'", ["DIM a(1,1)", "DIM b(1,1)", "MAT a = 5",
                                 "MAT b = 2", "MAT a = a() - b()",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=3333", "VAUX-FAUX"),
    ("MAT MUL (valeur)", "D8'", ["DIM a(1,1)", "DIM b(1,1)", "MAT a = 2",
                                 "MAT b = 3", "MAT a = b() * a()",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=6666", "VAUX-FAUX"),
    ("MAT ABS (valeur)", "D8'", ["DIM a(1,1)", "MAT a = -3", "MAT a = ABS(a())",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=3333", "VAUX-FAUX"),
    ("MAT DET (valeur)", "D8'", ["DIM a(1,1)", "a(0,0)=1", "a(0,1)=2",
                                 "a(1,0)=3", "a(1,1)=4",
                                 'PRINT "D="; DET(a())', "END"], "D=-2",
     "VAUX-FAUX"),
    ("MAT a = CLR", "D8'", ["DIM a(1,1)", "MAT a = CLR", "END"], None,
     "DOIT-ECHOUER"),
    ("MAT a = ONE", "D8'", ["DIM a(1,1)", "MAT a = ONE", "END"], None,
     "DOIT-ECHOUER"),
    ("MAT a = CON", "D8'", ["DIM a(1,1)", "MAT a = CON", "END"], None,
     "DOIT-ECHOUER"),
    ("MAT a = IDENTITY(2)", "D8'", ["DIM a(1,1)", "MAT a = IDENTITY(2)", "END"],
     None, "DOIT-ECHOUER"),
    ("MAT a = NEG(a())", "D8'", ["DIM a(1,1)", "MAT a = 3", "MAT a = NEG(a())",
                                 "END"], None, "DOIT-ECHOUER"),
    ("MAT a = 3 * a()", "D8'", ["DIM a(1,1)", "MAT a = 2", "MAT a = 3 * a()",
                                "END"], None, "DOIT-ECHOUER"),
    ("MAT READ a()", "D8'", ["DIM a(1,1)", "MAT READ a()", "DATA 1,2,3,4",
                             "END"], None, "DOIT-ECHOUER"),
    # Sous OPTION BASE 1, une forme recreee (CPY) devient lisible en erreur 16 :
    # mat_create_array() a remis base = 0 dans une variable declaree base 1.
    ("MAT sous OPTION BASE 1", "D8'", ['OPTION BASE 1', "DIM a(2,2)",
                                       "DIM b(2,2)", "MAT a = 2",
                                       "MAT b() = a()",
                                       'PRINT "V=";b(2,2)', "END"], None,
     "DOIT-ECHOUER"),
    ("MAT XCPY", "D4", ["DIM a(1,1)", "MAT a = 2", "MAT XCPY(a(), 1, 1, 2)",
                        "END"], None, "MANquant"),
    # ---------------- C5 fichiers random ------------------------------
    ("FIELD 1 champ", "C5", ['OPEN "W" AS #1', "FIELD #1, 4 AS A$", "CLOSE #1",
                             "END"], None, "PARTIEL"),
    ("FIELD multi-champs", "C5", ['OPEN "W" AS #1',
                                  "FIELD #1, 4 AS A$, 4 AS B$", "CLOSE #1",
                                  "END"], None, "MANquant"),
    ("FIELD/PUT#/GET# round-trip", "C5",
     ['OPEN "W" AS #1', "FIELD #1, 4 AS A$", 'A$ = "ABCD"', "PUT #1", "CLOSE #1",
      'A$ = ""', 'OPEN "I" AS #1', "GET #1", 'PRINT "F=[";A$;"]"', "CLOSE #1",
      "END"], "F=[ABCD]", "MANquant"),
    ("LSET", "C5", ['OPEN "W" AS #1', "FIELD #1, 4 AS A$", 'LSET A$ = "ab"',
                    "CLOSE #1", "END"], None, "PARTIEL"),
    # ---------------- BGET / BPUT -------------------------------------
    ("BLOAD/BSAVE", "IO", ["POKE 1000, 65", 'BSAVE "bb.bin", 1000, 1010',
                           "POKE 1000, 0", 'BLOAD "bb.bin", 1000',
                           'PRINT "BL="; PEEK(1000)', "END"], "BL=65", "OK"),
    ("BPUT/BGET vmem", "IO", ["POKE 2000, 65", "POKE 2001, 66",
                              'OPEN "W" AS #1', "BPUT #1, 2000, 2", "CLOSE #1",
                              "POKE 2000, 0", "POKE 2001, 0",
                              'OPEN "I" AS #1', "BGET #1, 2000, 2", "CLOSE #1",
                              'PRINT "BG="; PEEK(2000); PEEK(2001)', "END"],
     "BG=6566", "PARTIEL"),
    ("BGET #n, var (GFA)", "IO", ['OPEN "I" AS #1', "BGET #1, v", "CLOSE #1",
                                  "END"], None, "MANquant"),
    # ---------------- C6 shell ----------------------------------------
    ("SHEL_ENVRN", "C6", ['PRINT SHEL_ENVRN("PATH")', "END"], None, "OK"),
    ("SHEL_READ", "C6", ['PRINT SHEL_READ("a$", "b$")', "END"], None, "STUB"),
    ("SHEL_WRITE", "C6", ['PRINT SHEL_WRITE(0,0,0,"c$","t$")', "END"], None,
     "STUB"),
    ("SHEL_FIND", "C6", ["PRINT SHEL_FIND(0)", "END"], None, "STUB"),
    ("MERGE", "C6", ['MERGE "zz_absent.bas"', 'PRINT "MERGE-DONE"', "END"], None,
     "STUB"),
    ("SYSTEM", "C6", ['SYSTEM "echo SYS-OK"', "END"], None, "OK"),
    # ---------------- C7 W: / L: --------------------------------------
    ("W: par reference", "C7", ["PROCEDURE incw(v)", "v = v + 1", "RETURN",
                                "x = 5", "W:incw(x)", 'PRINT "W=";x', "END"],
     "W=6", "MANquant"),
    ("L: par reference", "C7", ["PROCEDURE incl(v)", "v = v + 1", "RETURN",
                                "x = 5", "L:incl(x)", 'PRINT "L=";x', "END"],
     "L=6", "MANquant"),
    # ---------------- C1 AES / C3 VDI ---------------------------------
    ("APPL_INIT", "C1", ['PRINT "AI="; APPL_INIT()', "END"], None, "STUB"),
    ("WIND_OPEN", "C1", ['PRINT "WO="; WIND_OPEN(7,1,1,1,1,1,1,1)', "END"], None,
     "STUB"),
    ("FORM_ALERT", "C1", ['PRINT "FA="; FORM_ALERT(1)', "END"], None, "STUB"),
    ("MENU_BAR", "C1", ['MENU_BAR 1, 0, "Fichier"', "END"], None, "STUB"),
    ("ON MENU", "C1", ["ON MENU GOSUB 100", "STOP", "END"], None, "STUB"),
    ("INTIN", "C3", ['PRINT "II="; INTIN(0)', "END"], None, "STUB"),
    ("PTSIN", "C3", ['PRINT "PI="; PTSIN(0)', "END"], None, "STUB"),
    ("CONTRL stmt", "C3", ["DIM ct(255)", "CONTRL ct(), 0", "END"], None,
     "MANquant"),
    # ---------------- Non regression basics ---------------------------
    ("bare call", "BASE", ["PROCEDURE somme(a, b)", "r = a + b", "RETURN",
                           "somme 3, 7", 'PRINT "BC="; r', "END"], "BC=10", "OK"),
    ("RESUME NEXT", "BASE", ["ON ERROR GOTO h", "z = 100 / 0", "w = 42",
                             'IF w = 42 THEN PRINT "RN-OK"', "GOTO after", "h:",
                             "RESUME NEXT", "after:", "END"], "RN-OK", "OK"),
    ("ON ERROR / ERR", "BASE", ["ON ERROR GOTO h", "ERROR 7",
                                'PRINT "AUCUN"', "GOTO after", "h:",
                                'IF ERR = 7 THEN PRINT "OE-OK"', "after:",
                                "END"], "OE-OK", "OK"),
    ("etiquettes (pas de numeros)", "BASE", ["GOTO fin", 'PRINT "PASSE"',
                                             "fin:", 'PRINT "FIN"', "END"],
     "FIN", "OK"),
    # ---------------- Bornes de tableaux (D8) -------------------------
    # Ecrire hors du bloc alloue ne leve AUCUNE erreur : corruption du tas.
    ("ecriture hors bornes", "D8", ["DIM z(2)", "z(0)=1", "z(5)=99",
                                    'PRINT "HORS="; z(5)', "END"], None,
     "DOIT-ECHOUER"),
    ("lecture hors bornes", "D8", ["DIM z(2)", 'PRINT "LB="; z(9)', "END"],
     None, "DOIT-ECHOUER"),
    # Forme GFA reelle : DIM?(a) rend une CHAINE de les bornes declarees.
    # (La sonde initiale ecrivait n = DIM?("z"), syntaxe qui n'existe pas en
    # GFA : le PARSE_ERR constate n'etait pas un defaut de l'interpréteur.)
    ("DIM? forme GFA", "D8", ['DIM z(4)', 'd$ = DIM?(z)', 'PRINT "D="; d$',
                              "END"], "D=4", "OK"),
    ("ETENDUE DIM z(2)", "D8", ["DIM z(2)", "z(0)=10", "z(1)=20", "z(2)=30",
                                'PRINT "V="; z(0);"/";z(1);"/";z(2)', "END"],
     "V=10/20/30", "OK"),
    ("OPTION BASE 1 : 1..n", "D8", ['OPTION BASE 1', 'DIM w(3)', 'w(1)=11',
                                    'w(2)=22', 'w(3)=33',
                                    'PRINT "W="; w(1);"/";w(3)', "END"],
     "W=11/33", "OK"),
    ("OPTION BASE 1 : indice 0", "D8", ['OPTION BASE 1', 'DIM v(3)', 'v(0)=1',
                                        'PRINT "PAS VU"', "END"], None,
     "DOIT-ECHOUER"),
    ("ON ERROR sans echappement (D5)", "D5", ["ON ERROR GOTO h", "ERROR 7",
                                              "h:", "RESUME", "END"], None,
     "CRASH"),
]

# Codes retour de l'hote qui signalent un accident, pas une erreur GFA.
CRASH_CODES = {0xC0000005, 0xC0000017, 0xC00000FD, 0xFFFFFFFF}
# FATAL / QUIT n rendent la main avec un code non nul : normal par construction.
EXPECTED_NONZERO = {"FATAL"}


def classify(name, out, code):
    text = out.replace("\r", "")
    if code in CRASH_CODES or code > 0x80000000:
        return "CRASH"
    # FATAL / QUIT n rendent la main avec un code non nul ET un message
    # « Runtime error » : c'est le comportement attendu, pas un echec.
    if name in EXPECTED_NONZERO:
        return "OK"
    if "Parse error" in text or "PARSE_ERR" in text:
        return "PARSE"
    if "Runtime error" in text:
        return "RUNTIME"
    if code != 0:
        return "EXIT%d" % code if name not in EXPECTED_NONZERO else "OK"
    return "OK"


def coherent(claim, status):
    """La documentation pretend `claim` : la sonde `status` est-elle cohérente ?"""
    if claim == "OK":
        return status == "OK"
    if claim == "MANquant":
        return status in ("PARSE", "RUNTIME", "CRASH", "VALUE", "TIMEOUT")
    if claim == "STUB":
        # Un stub s'execute et retourne une valeur factice : OK est normal.
        # VALUE signale qu'il a ete IMPLEMENTE pour de vrai -> doc a changer.
        return status in ("OK", "PARSE")
    if claim == "VAUX-FAUX":
        # Documente comme « s'execute mais ne rend pas la valeur attendue » :
        # la sonde est coherente justement parce que la valeur N'est PAS rendue.
        return status != "OK"
    if claim == "PARTIEL":
        return True                     # lecture humaine assumee
    if claim == "CRASH":
        return status in ("CRASH", "TIMEOUT")
    if claim == "DOIT-ECHOUER":
        # Un programme illéegal (ici : écriture hors bornes) doit être refusé.
        # status == OK => défaut réel : exécution silencieuse.
        return status != "OK"
    return False


def run(exe, probe, workdir):
    name, _group, lines, expect, _claim = probe
    path = os.path.join(workdir, "probe.bas")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    try:
        proc = subprocess.run([exe, path], capture_output=True, text=True,
                              timeout=15, errors="replace", cwd=workdir)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", ""
    out = ANSI_RE.sub("", (proc.stdout or "") + (proc.stderr or ""))
    status = classify(name, out, proc.returncode & 0xFFFFFFFF)
    if status == "OK" and expect is not None and expect not in out:
        status = "VALUE"
    clean = " ".join(x.strip() for x in out.split("\n")
                     if x.strip() and "GFA Basic" not in x and "Loading" not in x)
    return status, re.sub(r"\s{2,}", " ", clean).strip()


def main():
    args = [a for a in sys.argv[1:]]
    markdown = "--markdown" in args
    if markdown:
        args.remove("--markdown")
    exe = args[0] if args else os.path.join(
        "build", "gfabasic.exe" if os.name == "nt" else "gfabasic")
    if not os.path.exists(exe):
        sys.exit("Interprete introuvable : %s (construire d'abord `make app`)" % exe)

    workdir = tempfile.mkdtemp(prefix="probe_")
    results = []
    for probe in PROBES:
        status, detail = run(exe, probe, workdir)
        claim = probe[4]
        results.append((probe[0], probe[1], status, claim, detail))

    if markdown:
        print("| Instruction | Sonde | Prétendu | Écart |")
        print("|---|---|---|---|")
        for name, _g, status, claim, _d in results:
            print("| `%s` | %s | %s | %s |"
                  % (name, status, claim,
                     "" if coherent(claim, status) else "⚠️ à revoir"))
    else:
        cur = None
        for name, group, status, claim, detail in results:
            if group != cur:
                cur = group
                print("\n--- %s ---" % group)
            print("  %-32s %-8s (doc: %-8s) %s"
                  % (name, status, claim, detail[:60]))

    bad = [r for r in results if not coherent(r[3], r[2])]
    print("\nSondes : %d   coherentes avec la doc : %d   ecarts : %d"
          % (len(results), len(results) - len(bad), len(bad)))
    for name, _g, status, claim, _d in bad:
        print("  ECART : %-32s sonde=%s doc=%s" % (name, status, claim))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
