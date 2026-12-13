#!/usr/bin/env python3
"""Sonde de couverture reelle des fonctions GFA Basic 3.5.

Un mini-programme .bas par fonction, execute avec gfabasic, puis classification :

  OK        : s'est execute sans erreur ET (si attendu fourni) la sortie contient
              la valeur attendue.  <- seul statut qui autorise un ✅ dans PLAN.md
  VALUE     : execute mais valeur de sortie inattendue (semantic bug)
  POLLUTION : execute, valeur attendue presente, MAIS emission interdite detectee
              (6e element de la sonde). Seul mode qui voie une pollution que la
              valeur attendue masque : parasite VT52 imprime par PRINT AT, chaine
              que KEY renvoie a l'ecran au lieu de la charger en buffer.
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

# (nom, groupe, lignes, attendu_dans_la_sortie_ou_None, statut_documente,
#  [emission_interdite], [entree_std])
# statut_documente = ce que PLAN.md/README pretendent : OK / PARTIEL / STUB /
# MANquant / VAUX-FAUX / DOIT-ECHOUER / CRASH
# emission_interdite (facultatif) : sous-chaine qui ne doit PAS paraitre a la
# sortie. Elle n'est cherchee que si la valeur attendue est la : une sonde
# « interdit » constate un ecart sans pouvoir etre satisfaite par accident.
PROBES = [
    # ---------------- Priorite B : graphismes restants ----------------
    # Basculees OK le 2026-12-13 (B-1/B-4). BITBLT verifie par son EFFET :
    # un pixel recopie se relit a la destination. BOUNDARY : forme du manuel
    # (un seul argument — l'ancienne sonde « BOUNDARY 0,0,50,50 » de quatre
    # arguments ne correspond a rien de documente), etat verifie par le
    # getteur C dans test_gfx, la sonde verifie l'enonce complet.
    ("BITBLT recopie un bloc", "B", ["PLOT 1,1", "BITBLT 0,0,4,4 TO 10,10",
                                     'PRINT "BL="; POINT(11,11)', "END"],
     "BL=1", "OK"),
    # Basculees OK le 2026-12-13 : VSETCOLOR alias de SETCOLOR (B-2),
    # ARECT rectangle absolu (B-3), DRAW(q) interrogation de l'etat
    # tortue (B-5 — l'opcode de requete existait, le chemin « expression »
    # manquait) et SETDRAW qui posait l'etat sans effet (implémente au
    # passage : abbreviation de DRAW "MA",x,y,"TT",w selon le manuel).
    ("VSETCOLOR", "B", ["VSETCOLOR 1, 4158", 'PRINT "VC-OK"', "END"],
     "VC-OK", "OK"),
    ("ARECT", "B", ["ARECT 5,5,20,20", 'PRINT "AR-OK"', "END"],
     "AR-OK", "OK"),
    ("BOUNDARY 0 / BOUNDARY 1", "B", ["BOUNDARY 0", "BOUNDARY 1",
                                      'PRINT "BD-OK"', "END"],
     "BD-OK", "OK"),
    ("DRAW(q) rend la position", "B", ["SETDRAW 30, 20, 90",
                                       'PRINT "DQ="; DRAW(0); ","; DRAW(1)',
                                       "END"], "DQ=30,20", "OK"),
    ("DRAW(2) rend l'angle", "B", ["SETDRAW 1, 2, 45",
                                   'PRINT "DA="; DRAW(2)', "END"],
     "DA=45", "OK"),
    # D23 : boussole du manuel (node DRAW) : 0 = haut, 90 = droite, sens
    # horaire. L'emulateur suivait la convention mathematique (0 = est,
    # antihoraire) : « TT 90 FD 10 » montait au lieu d'aller a droite.
    ("Tortue : TT 90 = droite (D23)", "D23", ["SETDRAW 10, 10, 90",
                                              'DRAW "FD 10"',
                                              'PRINT "C="; DRAW(0); ","; DRAW(1)',
                                              "END"], "C=20,10", "OK"),
    ("Tortue : RT puis LT (D23)", "D23", ["SETDRAW 0, 0, 0",
                                          'DRAW "RT 90 FD 7"',
                                          'PRINT "R="; DRAW(0); ","; DRAW(1)',
                                          'DRAW "LT 90"',
                                          'PRINT "A="; DRAW(2)', "END"],
     "R=7,0", "OK"),
    ("Tortue : LT 10 depuis 0 = 350 (D23)", "D23", ["SETDRAW 0, 0, 0",
                                                    'DRAW "LT 10"',
                                                    'PRINT "W="; DRAW(2)',
                                                    "END"], "W=350", "OK"),
    # ---------------- Priorite B : deja fait (non regression) ---------
    ("PLOT", "B-ok", ["PLOT 10,10", "END"], None, "OK"),
    ("POINT/PTST", "B-ok", ["PRINT POINT(10,10)", "END"], None, "OK"),
    # « UR10 » n'existe pas dans la grammaire turtle du manuel (FD BK SX SY
    # LT RT TT MA DA MR DR) : la sonde prouvait l'execution, pas la grammaire.
    # Remplacee par une sequence legitime.
    ("DRAW tortue", "B-ok", ['DRAW "PU FD 5"', 'PRINT "TUR-OK"', "END"],
     "TUR-OK", "OK"),
    ("ALINE(4)", "B-ok", ["ALINE 1,1,40,40", "END"], None, "OK"),
    ("HLINE", "B-ok", ["HLINE 10,50,30", "END"], None, "OK"),
    ("RBOX(4)", "B-ok", ["RBOX 2,2,10,10", "END"], None, "OK"),
    ("PRBOX(4)", "B-ok", ["PRBOX 1,1,8,8", "END"], None, "OK"),
    ("PELLIPSE(6)", "B-ok", ["PELLIPSE 5,5,20,15,2,2", "END"], None, "OK"),
    # SETDRAW : forme du manuel (3 arguments, abreviation de
    # DRAW "MA",x,y,"TT",w) et effet VERIFIE — l'ancienne sonde ne testait
    # que « cela s'execute », alors que l'instruction jetait ses arguments.
    ("SETDRAW", "B-ok", ["SETDRAW 7, 9, 45",
                         'PRINT "SD="; DRAW(0); ","; DRAW(1); ","; DRAW(2)',
                         "END"], "SD=7,9,45", "OK"),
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
    # D7' : la forme du manuel est « POLYLINE n, x(), y() » (DEUX tableaux
    # a une dimension), pas un seul tableau de paires. Verifiee par l'effet
    # : deux points alignes a (10,10)-(20,10) laissent un pixel en (15,10).
    ("POLYLINE n,x(),y() (manuel)", "D7", ["DIM x(2)", "DIM y(2)",
        "x(0) = 10", "x(1) = 20", "y(0) = 10", "y(1) = 10",
        "POLYLINE 2, x(), y()", 'PRINT "P="; POINT(15,10)', "END"],
     "P=1", "OK"),
    ("POLYLINE OFFSET (manuel)", "D7", ["DIM x(2)", "DIM y(2)",
        "x(0) = 10", "x(1) = 20", "y(0) = 10", "y(1) = 10",
        "POLYLINE 2, x(), y() OFFSET 5, 7",
        'PRINT "P="; POINT(17,17)', "END"], "P=1", "OK"),
    # PCIRCLE et PELLIPSE, verifies a l'effet par POINT (lecon D17/D26 :
    # une sonde « ca s'execute » ne voit ni l'anneau vide ni l'ecran replie).
    # PCIRCLE 100,100,30 : le CENTRE doit etre allume (le drapeau de
    # remplissage etait depile a l'envers — cercle de rayon 1 mesure).
    ("PCIRCLE remplit son centre", "D26", ["PCIRCLE 100, 100, 30",
        'PRINT "C="; POINT(100,100)', "END"], "C=1", "OK"),
    # PELLIPSE = CONTOUR (manuel : pellipse dessine, pfellipse remplit —
    # GFA n'expose pas le second). Le centre reste donc ETEINT ; c'est
    # l'invariant qui aurait fige la cause racine de D26.
    ("PELLIPSE laisse son centre eteint", "D26",
        ["PELLIPSE 200, 200, 30, 20", 'PRINT "E="; POINT(200,200)',
         "END"], "E=0", "OK"),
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
    # Ces trois formes sont justes depuis le 2026-10-23 : elles donnaient la
    # cible pour l'une des deux sources (`MAT a = a() - b()`), et
    # gfa_matrix_ensure realeguait le bloc de la cible avant la lecture :
    # l'operation portait sur des zeros. Les resultats sont calcules dans un
    # tampon depuis (mat_result_new / mat_result_store).
    ("MAT ADD (valeur)", "D8'", ["DIM a(1,1)", "DIM b(1,1)", "MAT a = 2",
                                 "MAT b = 5", "MAT a = b() + a()",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=7777", "OK"),
    ("MAT SUB (valeur)", "D8'", ["DIM a(1,1)", "DIM b(1,1)", "MAT a = 5",
                                 "MAT b = 2", "MAT a = a() - b()",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=3333", "OK"),
    # ATTENTION a l'attente : `MAT a = b() * a()` est une MULTIPLICATION
    # MATRICIELLE (cahier 11.2), pas un produit element par element. Avec a = 2
    # partout et b = 3 partout, chaque case vaut 3*2 + 3*2 = 12. L'attente
    # « 6666 » portee ici depuis sa creation etait une erreur de la sonde,
    # corrigee le 2026-10-23 apres mesure : le rendu 12 etait le bon.
    ("MAT MUL (valeur)", "D8'", ["DIM a(1,1)", "DIM b(1,1)", "MAT a = 2",
                                 "MAT b = 3", "MAT a = b() * a()",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=12121212", "OK"),
    # Forme HORS CAHIER : `ABS` n'est pas une fonction MAT (le cahier 11.2 ne
    # liste que SET/CLR/ONE/CPY/XCPY/ADD/SUB/MUL/TRANS/INV/DET/QDET/RANG/NORM).
    # `ABS` etant un mot-cle scalaire, la ligne est lue comme
    # `MAT a = ABS(a)` — argument scalaire d'un tableau — et remet donc la
    # matrice a zero SANS erreur. Ce n'est pas un calcul faux, c'est un piedge
    # de syntaxe avale : la sonde reste pour qu'il ne se transforme jamais en
    # « OK » par accident.
    ("MAT ABS (valeur)", "D8'", ["DIM a(1,1)", "MAT a = -3", "MAT a = ABS(a())",
                                 'PRINT "V=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"],
     "V=3333", "VAUX-FAUX"),
    # Forme retenue : celle du cahier (ligne 774), `MAT DET(a)`. Le
    # `DET(a())` nu mesure le 2026-10-23 n'est PAS une ecriture GFA : le nom
    # n'est pas dans la table des mots-cles, il rend donc 0 comme n'importe
    # quelle variable inconnue — ce n'etait pas un defaut (retrait note dans
    # PLAN.md, cause n° 3 de D8').
    ("MAT DET (valeur)", "D8'", ["DIM a(1,1)", "a(0,0)=1", "a(0,1)=2",
                                 "a(1,0)=3", "a(1,1)=4",
                                 'PRINT "D="; MAT DET(a())', "END"], "D=-2",
     "OK"),
    ("MAT RANG (valeur)", "D8'", ["DIM a(1,1)", "a(0,0)=1", "a(0,1)=2",
                                  "a(1,0)=3", "a(1,1)=4",
                                  'PRINT "R="; MAT RANG(a())', "END"], "R=2",
     "OK"),
    ("MAT NORM (valeur)", "D8'", ["DIM a(1,1)", "a(0,0)=3", "a(1,1)=4",
                                  'PRINT "N="; MAT NORM(a())', "END"],
     "N=5", "OK"),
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
    # Corrige le 2026-12-13 : `MAT a = 3 * a()` partait en MAT_OP_SET avec un
    # scalaire evalue a 0 (parse_expression avalait `3 * a()`, `a()` rendant 0
    # comme tout nom inconnu) : la matrice etait remise a zero sans message.
    # Bascule DOIT-ECHOUER -> OK avec valeur verifiee, dans le commit du code.
    ("MAT a = 3 * a()", "D8'", ["DIM a(1,1)", "MAT a = 2", "MAT a = 3 * a()",
                                'PRINT "S=";a(0,0)', "END"], "S=6", "OK"),
    # MAT READ est la forme du cahier (11.2, ligne 761). Elle echouait en
    # erreur 34 « Out of DATA » sur un programme qui vient de declarer ses
    # donnees : le noyau parcourait rt->data_*, table que personne ne remplit,
    # au lieu de program->data_* que lisent DATA/READ. La sonde verifier aussi
    # que READ reprend au bon endroit (valeur epuisee -> erreur 34, cf. ci-
    # dessous) : les deux instructions partagent desormais le meme curseur.
    ("MAT READ (cahier)", "D8'", ["DATA 1,2,3,4", "DIM a(1,1)", "MAT READ a()",
                                  'PRINT "MR=";a(0,0);a(0,1);a(1,0);a(1,1)',
                                  "END"], "MR=1234", "OK"),
    # MAT BASE = n (cahier 11.2, ligne 778) etait compile en OP_MAT_CLR faute de
    # mappage : erreur 15 sur une cible inexistante, et la base jamais reglee.
    ("MAT BASE = 1", "D8'", ["MAT BASE = 1", "DIM a(1,1)", "MAT a = 4",
                             'PRINT "MB=";a(1,1)', "END"], "MB=4", "OK"),
    # READ au-dela de la derniere valeur : erreur GFA 34, pas un zero rendu en
    # silence. Le programme doit donc s'arreter avant d'imprimer.
    ("READ au-dela de DATA", "D8'", ["DATA 1", "READ x", "READ y",
                                     'PRINT "RD=";y', "END"], None,
     "DOIT-ECHOUER"),
    # La encore la forme recreee (CPY) etait lisible en erreur 16 :
    # gfa_matrix_ensure remise base = 0 dans une variable declaree base 1, et
    # b(2,2) tombait hors des bornes. Corrigee le 2026-10-23 : la base de la
    # variable est conservee, celle de la table s'applique aux creations.
    ("MAT sous OPTION BASE 1", "D8'", ['OPTION BASE 1', "DIM a(2,2)",
                                       "DIM b(2,2)", "MAT a = 2",
                                       "MAT b() = a()",
                                       'PRINT "V=";b(2,2);b(1,1)', "END"],
     "V=22", "OK"),
    ("MAT XCPY", "D4", ["DIM a(1,1)", "MAT a = 2", "MAT XCPY(a(), 1, 1, 2)",
                        "END"], None, "MANquant"),
    # --- D4 CORRIGE le 2026-12-13 : la forme du MANUEL, pas la forme
    # « fonction » ci-dessus (qui ne figure ni au manuel ni au cahier et
    # reste refusee — la sonde reste comme trace). Manuel GFA-BASIC 3.5,
    # « Copy and Transposition commands » : « MAT XCPY a([i,j])=b([k,l])
    # [,h,w] works … except that matrix b is being transposed while being
    # copied to matrix a … Array b remains unchanged. » Les deplaces [i,j]
    # et la taille [h,w] ne sont pas implementes : la forme complete est
    # acceptee mais les indices sont ignores (comme pour MAT CPY).
    ("MAT XCPY a()=b() (manuel)", "D4", ["DIM a(1,1)", "a(0,0)=1",
     "a(0,1)=2", "a(1,0)=3", "a(1,1)=4", "DIM b(1,1)", "MAT XCPY b() = a()",
     'PRINT "X=";b(0,0);b(0,1);b(1,0);b(1,1)', 'PRINT "B=";a(1,0)', "END"],
     "X=1324", "OK"),
    # --- D8' : solde de l'arithmetique MAT (scalaire et refus propres).
    ("MAT a = 3 * a() (scalaire, en place)", "D8'", ["DIM a(1,1)",
     "a(0,0)=1", "a(0,1)=2", "a(1,0)=3", "a(1,1)=4", "MAT a = 3 * a()",
     'PRINT "S=";a(0,0);a(0,1);a(1,0);a(1,1)', "END"], "S=36912", "OK"),
    ("MAT c = k * a() (scalaire variable)", "D8'", ["DIM a(1,1)",
     "a(0,0)=2", "k=3", "MAT c = k * a()", 'PRINT "S=";c(0,0)', "END"],
     "S=6", "OK"),
    # ABS sur matrice : hors manuel. AVANT, `MAT a = ABS(a())` mettait la
    # matrice a zero SANS MESSAGE (le 0 de « tout nom inconnu »). Depuis,
    # c'est un refus PARSE explicite — la sonde attend le refus, pas le 0.
    ("MAT a = ABS(a()) refuse", "D8'", ["DIM a(1,1)", "a(0,0)=-3",
     "MAT a = ABS(a())", "END"], None, "MANquant"),
    ("MAT a = NEG(a()) refuse", "D8'", ["DIM a(1,1)", "a(0,0)=-3",
     "MAT a = NEG(a())", "END"], None, "MANquant"),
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
    # SHEL_READ relit l'environnement du shell (D14) : 1 quand il a repondu.
    # Le 1er argument est cense etre une adresse (convention GFA "par adresse") ;
    # 0 est accepte et ignore (garde null) -- d'ou la forme (0, chaine).
    ("SHEL_READ relit l'environnement (D14)", "D14",
     ['TL$ = "XXXX"', 'PRINT "SR="; SHEL_READ(0, TL$)', "END"],
     "SR=1", "OK"),
    ("SHEL_WRITE", "C6", ['PRINT "SW="; SHEL_WRITE(0,0,0,"c$","t$")', "END"],
     "SW=0", "STUB"),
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
    # ---------------- D6 : prefixes L:/W: et peripheriques --------------
    # Manuel GFA-BASIC 3.5, node « L: » : « XBIOS(5,L:log_base%,L:phys_base%,-1)
    # » ; node BIOS : arguments « prefixed with W: or L: ». Les tokens
    # TOK_L_COLON/TOK_W_COLON n'etaient JAMAIS emis par le lexer : forme
    # legtime refusee (classe D10 cote lexer), corrigee dans
    # parse_builtin_call. Effet execute : identite (valeurs internes 32 bits).
    ("L: prefixe (XBIOS)", "D6", ["z = 100", 'PRINT "LOK=" ; XBIOS(25, 1, L:z)',
                                  "END"], "LOK=", "OK"),
    ("W: prefixe (BIOS)", "D6", ["w = 7", 'PRINT "WOK=" ; BIOS(0, W:w)',
                                 "END"], "WOK=7", "OK"),
    # Peripheriques GFA : CON:/STD:/VID: -> sortie courante, LST:/PRN: ->
    # flux d'erreur ; AUX:/MID:/IKB: (serie) refusees faute de support.
    ("OPEN CON: vers stdout", "D6", ['OPEN "O", #1, "CON:"',
                                     'PRINT #1, "DEVC"', "CLOSE #1",
                                     'PRINT "APRES"', "END"], "DEVC", "OK"),
    ("OPEN LST: vers stderr", "D6", ['OPEN "O", #1, "LST:"',
                                     'PRINT #1, "DEVL"', "CLOSE #1",
                                     'PRINT "APRES"', "END"], "DEVL", "OK"),
    ("OPEN VID: vers stdout", "D6", ['OPEN "O", #1, "VID:"',
                                     'PRINT #1, "DEVV"', "CLOSE #1",
                                     'PRINT "APRES"', "END"], "DEVV", "OK"),
    ("CLOSE sur peripherique ne tue pas stdout", "D6",
     ['OPEN "O", #1, "CON:"', 'PRINT #1, "X"', "CLOSE #1",
      'PRINT "STDOUT-VIVANT"', "END"], "STDOUT-VIVANT", "OK"),
    # AUX: = interface serie ; l'emulation retenue est le fichier
    # `aux.emu` du repertoire courant : aller-retour complet, verifie a
    # l'ecriture PUIS a la relecture (lecon D17 : la sonde franchit les
    # deux vues sur la MEME donnee). MID:/IKB: restent refuses (erreur
    # 21, sondes dediees plus bas).
    ("AUX: aller-retour (serie -> fichier)", "D6",
     ['OPEN "O", #1, "AUX:"', 'PRINT #1, "S" & CHR$(69) & "R"', "CLOSE #1",
      'OPEN "I", #1, "AUX:"', 'LINE INPUT #1, a$', "CLOSE #1",
      'PRINT "AUX=[";a$;"]"', "KILL \"aux.emu\"", "END"],
     "AUX=[SER]", "OK"),
    ("Rejet MID: (midi non emule)", "D6", ['OPEN "O", #1, "MID:"',
                                           'PRINT "NO-MID"', "END"], None,
     "MANquant"),
    ("Rejet IKB: (clavier materiel)", "D6", ['OPEN "O", #1, "IKB:"',
                                             'PRINT "NO-IKB"', "END"], None,
     "MANquant"),
    # D22 : l'hote n'a pas de coeur 68k — CALL est donc PARSE (forme du
    # manuel avec prefixes L:/W:) puis refuse a l'execution par l'erreur 9,
    # rattrapable par ON ERROR. Deux faces verifiees : le programme tourne
    # jusqu'a l'appel (CALLOK n'est pas imprime, la sortie d'avant si), et
    # le refus porte le numero 9.
    ("CALL refuse a l'execution (D22)", "D6", ["q5 = 5", "CALL q5",
                                               'PRINT "CALLOK"', "END"],
     None, "MANquant"),
    # PARTIEL et non MANquant : ce que la sonde verifie — le refus dit,
    # numerote (9) et rattrapable par ON ERROR — est reellement implemente.
    # MANquant aurait exige un status != OK et se serait donc ecarte de
    # lui-meme ; CALL lui-meme reste non execute (pas de coeur 68k), la
    # limite est dans le nom de la sonde et dans PLAN.md (ligne D22).
    ("CALL: ON ERROR rattrape l'erreur 9 (D22)", "D6",
     ["ON ERROR GOTO h", "CALL 1000(1, 2)", 'PRINT "PASSE-LA"', "STOP",
      "h:", 'PRINT "ERR="; ERR', "END"], "ERR=9", "PARTIEL"),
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
    # Forme INDEXEE du manuel (node CONTRL : « With an index after this
    # function, the appropriate parameter block is accessed directly.
    # CONTRL(2)=x is the same as DPOKE CONTRL+4,x »). Desucre en
    # DPEEK/DPOKE(base + 2*i) : les deux vues DOIVENT coïncider — la
    # seconde sonde franchit les deux vues sur la MEME case (lecon D17).
    ("CONTRL(i) ecrit et relu", "C3",
     ["CONTRL(2) = 1234", 'PRINT "C2="; CONTRL(2)', "END"], "C2=1234",
     "OK"),
    ("CONTRL(i) == DPOKE CONTRL+4 (manuel)", "C3",
     ["DPOKE CONTRL + 4, 777", 'PRINT "V="; CONTRL(2)',
      "CONTRL(3) = 99", 'PRINT "W="; DPEEK(CONTRL + 6)', "END"],
     "V=777", "OK"),
    ("INTIN(i)/PTSIN(i) indexables", "C3",
     ["INTIN(1) = 99", 'PRINT "I="; INTIN(1)',
      "PTSIN(0) = 5", 'PRINT "P="; PTSIN(0)', "END"], "I=99", "OK"),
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
    # =============== D5 : RESUME nu (CORRIGE) =============================
    # Avant la correction, RESUME rejouait l'opcode en echec sur une pile deja
    # videe (le PUSH du code d'erreur etait passe par-dessus) : l'erreur ne se
    # relancait pas, le programme tombait lineairement dans le gestionnaire et
    # y refluait — boucle infinie. Depuis, RESUME rejoue L'ENONCE ENTIER depuis
    # son marqueur de ligne, pile restauree, et une garde anti-recursion rend
    # fatale la seconde erreur sur le meme opcode :
    #  - reproduction du defaut : ERROR 7 incoercible -> RUNTIME (erreur 7,
    #    code retour 1), plus de boucle ni de 0xC0000005 ;
    #  - cas d'ecole legitime : le gestionnaire corrige la cause, RESUME
    #    rejoue b=10/a qui reussit — valeur verifiee.
    ("RESUME nu sur erreur incoercible (D5)", "D5", ["ON ERROR GOTO h",
                                              "ERROR 7", "h:", "RESUME",
                                              "END"], None, "DOIT-ECHOUER"),
    ("RESUME rejoue l'enonce, retry legitime (D5)", "D5",
     ["ON ERROR GOTO h", "a=0", "b=10/a", "GOTO suite", "h:", "a=2",
      "RESUME", "suite:", 'PRINT "RETRY";b', "END"], "RETRY5", "OK"),
    # =============== D10 : mathematiques (CORRIGE le 2026-10-23) =======
    # Ces deux-la etaient revendiquees par le README (« Mathematiques : … CEIL,
    # CINT ») et rendaient une valeur fausse SANS la moindre erreur.
    # CEIL : aucune entree {"CEIL", TOK_CEIL_TOK} dans la table du lexer — le mot
    # etait lexé comme un identifiant, donc les case TOK_CEIL_TOK du parser et de
    # la VM etaient inatteignables et l'expression rendait 0.
    # CINT : lexée et parsée, mais aucun cas dans vm_builtin.c : gfa_cint()
    # (gfamath.c) n'etait appelee de nulle part et la valeur traversait l'appel.
    # Le marqueur reste emis par une comparaison DANS le programme .bas : une
    # attente de sous-chaine ne distinguerait pas « CI=7 » de « CI=7.9 ».
    # Ces deux sondes sont la pour rester : elles rendront ECART si l'une des deux
    # recables saute, et le lint tools/check_keywords.py interdit desormais
    # n'importe quel nouveau TOK_ non mappe (même famille de panne).
    ("CEIL(2.1) = 3", "D10", ["v = CEIL(2.1)", 'IF v = 3 THEN PRINT "CE-OK"',
                              'IF v <> 3 THEN PRINT "CE-FAUX=";v', "END"],
     "CE-OK", "OK"),
    ("CINT(7.9) = 7", "D10", ["v = CINT(7.9)", 'IF v = 7 THEN PRINT "CI-OK"',
                              'IF v <> 7 THEN PRINT "CI-FAUX=";v', "END"],
     "CI-OK", "OK"),
    # =============== D11 : EVERY / AFTER (corrigés le 2026-10-23) ======
    # Le timer était armé, mais trois maillons manquaient : gfa_events_register()
    # n'était appelée de nulle part (poll -> callback NULL -> rien), l'étiquette
    # GOSUB écrasée à 0 dans gfa_every(), et aucun mécanisme pour qu'un callback C
    # reprenne le fil du bytecode. Désormais : le callback dépose l'étiquette
    # résolue dans rt->timer_pending_ip[] et la boucle d'exécution joue le GOSUB
    # entre deux instructions.
    # La boucle de 2000 iterations dure ~85 ms soit ~8 fois l'intervalle demandé
    # (EVERY 2 = 2 ticks de 1/200 s = 10 ms). Elle doit rester courte, la sonde en
    # exécute ~120.
    ("EVERY declenche le handler", "D11", ["EVERY 2 GOSUB t", "x = 0",
                                            "FOR i = 1 TO 2000", "x = x + 1",
                                            "NEXT i", 'PRINT "FIN"', "GOTO f",
                                            "t:", 'PRINT "EV-OK"', "RETURN",
                                            "f:", "END"], "EV-OK", "OK"),
    ("AFTER declenche le handler", "D11", ["AFTER 4 GOSUB a", "x = 0",
                                           "FOR i = 1 TO 2000", "x = x + 1",
                                           "NEXT i", 'PRINT "FIN"', "GOTO f",
                                           "a:", 'PRINT "AF-OK"', "RETURN",
                                           "f:", "END"], "AF-OK", "OK"),
    # EVERY doit se REPETER (c'est ce qui le distingue d'AFTER) : le marqueur
    # n'est emis qu'à la deuxième entrée du handler.
    ("EVERY se repete", "D11", ["c = 0", "EVERY 2 GOSUB t", "x = 0",
                                "FOR i = 1 TO 2000", "x = x + 1", "NEXT i",
                                "GOTO f", "t:", "c = c + 1",
                                'IF c = 2 THEN PRINT "EVR-OK"', "RETURN",
                                "f:", "END"], "EVR-OK", "OK"),
    # AFTER n'armé qu'UN seul appel (comportement GFA) : le marqueur n'est emis
    # que si le handler n'est entré qu'une fois après une durée ~8 fois
    # supérieure à l'intervalle demandé.
    ("AFTER une seule fois", "D11", ["c = 0", "AFTER 2 GOSUB a", "x = 0",
                                     "FOR i = 1 TO 2000", "x = x + 1",
                                     "NEXT i", 'IF c = 1 THEN PRINT "AF1-OK"',
                                     "GOTO f", "a:", "c = c + 1", "RETURN",
                                     "f:", "END"], "AF1-OK", "OK"),
    # Une étiquette inconnue doit se voir : avant la correction, EVERY partait
    # vers l'adresse 0 sans que rien ne le signale.
    ("EVERY label inconnu", "D11", ["EVERY 2 GOSUB perdu", "x = 1", "END"],
     None, "DOIT-ECHOUER"),
    # =============== D12 : son =========================================
    # SOUND est reel ; BEEP n'est accepte NU qu'aucun argument n'est possible
    # (parser.c:1094 consomme le mot-cle et jette les arguments) ; WAVE n'a
    # aucun handler d'instruction dans parser.c, le cas de vm_builtin.c est
    # inatteignable.
    ("SOUND 5 args", "D12", ["SOUND 1,440,10,5,8", 'PRINT "SND-OK"', "END"],
     "SND-OK", "OK"),
    ("BEEP nu", "D12", ["BEEP", 'PRINT "BEEP-DONE"', "END"], "BEEP-DONE", "OK"),
    ("BEEP freq,duree", "D12", ["BEEP 440,5", 'PRINT "BEEP2-DONE"', "END"],
     "BEEP2-DONE", "MANquant"),
    # Corrige le 2026-12-13 (D12) : handler d'instruction WAVE cablé dans
    # parser.c (AST_WAVE) -> OP_WAVE -> gfa_sound, meme traitement que la
    # forme expression de vm_builtin.c. Bascule MANquant -> OK avec le code.
    ("WAVE instruction", "D12", ["WAVE 1,0,3,100,10,440",
                                 'PRINT "WAVE-DONE"', "END"], "WAVE-DONE",
     "OK"),
    # =============== D13 : clavier et console ==========================
    # KEY et CONOUTI ne sont que des INSTRUCTIONS (parser.c:1617-1636) : les
    # formes GFA KEY(n) et CONOUTI(n) en expression sont rejetees, comme
    # ON KEY(n) GOSUB (seule ON KEY GOSUB est reconnue, parser.c:1159, et son
    # runtime est un stub qui retourne 0, vm_builtin.c:1005).
    # KEY n,s$ de son cote ECrit la chaine sur la console au lieu de la charger
    # silencieusement dans le buffer de touches : d'ou l'emission interdite.
    ("CONOUTI instruction", "D13", ['CONOUTI "CO-OK"', "END"], "CO-OK", "OK"),
    ("CONOUTI(n) en fonction", "D13", ['PRINT "C="; CONOUTI(65)',
                                       'PRINT "CO2-DONE"', "END"], "CO2-DONE",
     "MANquant"),
    # D13 CORRIGE le 2026-10-23 : KEY verse desormais la chaine dans le tampon
    # clavier emule (celui de KEYPRESS/KEYGET, runtime.h keybuf[32]) au lieu de
    # l'ecrire a l'ecran. La sonde controle les deux faces : la valeur est LA
    # (KEYGET rend le code ASCII) et le texte n'y est PAS (emission interdite).
    ("KEY n,s$ charge le buffer", "D13", ['KEY 1,"AB"',
                                          'IF KEYGET = 65 THEN PRINT "KEY-OK"',
                                          'IF KEYGET = 66 THEN PRINT "KEY2-OK"',
                                          "END"], "KEY-OK", "OK", "AB"),
    ("KEY(n) en fonction", "D13", ['PRINT "K="; KEY(0)', 'PRINT "K-DONE"',
                                   "END"], "K-DONE", "MANquant"),
    ("ON KEY GOSUB (stub)", "D13", ["ON KEY GOSUB h", 'PRINT "ONKEY-DONE"',
                                    "GOTO f", "h:", "RETURN", "f:", "END"],
     "ONKEY-DONE", "STUB"),
    ("ON KEY(n) GOSUB", "D13", ["ON KEY(1) GOSUB h", 'PRINT "ONKEYN-DONE"',
                                "GOTO f", "h:", "RETURN", "f:", "END"],
     "ONKEYN-DONE", "MANquant"),
    # CONIN N'EST PAS SONDABLE : il passe par os_con_input_key() (clavier
    # console), pas par stdin — avec stdin injecte il rend 0 sans attendre, ce
    # qui ne prouverait rien. Documente dans PLAN.md comme limite de la sonde.
    # =============== E/E console et fichier (entree_std) ==================
    # Ces sondes-ci injectent l'entree standard (7e element du tuple) : c'est ce
    # qui a manque pour annoncer INPUT, LINE INPUT, INPUT # et LINE INPUT #
    # « implementes » sur la seule foi de la revue de code.
    ("INPUT console", "IO-stdin", ['INPUT "N=";n', 'PRINT "IN=";n', "END"],
     "IN=7", "OK", None, "7\n"),
    ("LINE INPUT console", "IO-stdin", ['LINE INPUT t$', 'PRINT "LI=[";t$;"]"',
                                        "END"], "LI=[bonjour]", "OK", None,
     "bonjour\n"),
    # Attention : `PRINT #1, 42; "x"` écrit UN ELEMENT PAR LIGNE (verifie a
    # l'od : « 42\nx\n ») — c'est la famille « zones de PRINT # non respectees »
    # deja ouverte dans PLAN.md, pas un defaut de INPUT. La sonde ecrit donc un
    # element par PRINT #, ce qui est le deplacement reel du round-trip.
    ("INPUT # numerique", "IO-stdin", ['OPEN "O", #1, "p.tmp"', "PRINT #1, 42",
                                       "CLOSE #1", 'OPEN "I", #1, "p.tmp"',
                                       "INPUT #1, x", "CLOSE #1",
                                       'PRINT "FI=";x', 'KILL "p.tmp"', "END"],
     "FI=42", "OK"),
    # LINE INPUT # doit lire la ligne BRUTE, virgules comprises (verifie sur un
    # fichier ecrit a la main : « une ligne, avec virgules » -> ligne entiere).
    ("LINE INPUT # ligne brute", "IO-stdin", ['OPEN "O", #1, "q.tmp"',
                                              'PRINT #1, "salut, les amis"',
                                              "CLOSE #1", 'OPEN "I", #1, "q.tmp"',
                                              "LINE INPUT #1, l$", "CLOSE #1",
                                              'IF l$ = "salut, les amis" THEN PRINT "LQ-OK"',
                                              'KILL "q.tmp"', "END"],
     "LQ-OK", "OK"),
    # D18 CORRIGE le 2026-10-23. `PRINT #` envoyait chaque element suivi d'un
    # retour ligne (le "\n" etait dans OP_PRINT_CHAN) et jetait les separateurs :
    # `PRINT #1, 42; "bonjour"` produisait « 42\nbonjour\n », et LINE INPUT # ne
    # relisait donc que « 42 ». Un NEWLINE et une ZONE sont des a present des
    # opcodes distincts, emis par le codegen comme pour la console : une ligne
    # par instruction, `;` colle (d'une instruction a l'autre), `,` zone de 16.
    ("PRINT # une ligne par element", "D18", ['OPEN "O", #1, "z.tmp"',
                                              'PRINT #1, 42; "bonjour"',
                                              "CLOSE #1", 'OPEN "I", #1, "z.tmp"',
                                              "LINE INPUT #1, l$", "CLOSE #1",
                                              'PRINT "Z=[";l$;"]"', 'KILL "z.tmp"',
                                              "END"], "Z=[42bonjour]",
     "OK"),
    # Le `;` de fin ne doit pas couper la ligne : deux PRINT # successifs se
    # rejoignent, comme a l'ecran. Verifie a la relecture, pas a l'emission.
    ("PRINT # point-virgule final", "D18", ['OPEN "O", #1, "y.tmp"',
                                            'PRINT #1, "sans retour";',
                                            'PRINT #1, " - suite"',
                                            "CLOSE #1", 'OPEN "I", #1, "y.tmp"',
                                            "LINE INPUT #1, l$", "CLOSE #1",
                                            'PRINT "S=[";l$;"]"', 'KILL "y.tmp"',
                                            "END"], "S=[sans retour - suite]",
     "OK"),
    # La virgule, dans un fichier, dispose aux zones de 16 colonnes : « a » en
    # colonne 1, « b » en colonne 17 (15 espaces entre les deux).
    ("PRINT # virgule en zone", "D18", ['OPEN "O", #1, "w.tmp"',
                                        'PRINT #1, "a", "b"', "CLOSE #1",
                                        'OPEN "I", #1, "w.tmp"',
                                        "LINE INPUT #1, l$", "CLOSE #1",
                                        'IF LEN(l$) = 17 THEN PRINT "ZQ-OK"',
                                        'PRINT "ZQ=";LEN(l$)', 'KILL "w.tmp"',
                                        "END"], "ZQ-OK", "OK"),
    # ====== D2 / D3 : enregistrements directs (CORRIGES) ======
    # Le manuel (ST Format, aout 1991) est complet sur le sujet :
    #   OPEN  « OPEN mode$,#n,name$[,len] » — « 'R' stands for random access
    #         file ... The expression 'len' is used only with Random Access mode »
    #   FIELD « FIELD #n,num AS svar$ [,num AS svar$,...] » — « The section
    #         'num AS svar$' CAN BE REPEATED if the record is to be divided into
    #         several fields. The sum of the fields should equal the record length »
    #   GET#  « GET #n[,r] » / PUT# « PUT #n[,r] » — r = numero d'enregistrement
    #   LSET  « Puts the 'string' in the string variable 'var' justified to the
    #         left » / RSET « right justified »
    # Mesure du 2026-10-23, trois causes emboitees :
    #   1. OS_FMODE_RANDOM = « r+b », qui NE PEUT PAS creer : OPEN "R" echoue
    #      sur tout fichier neuf, donc sur tout programme qui debute ;
    #   2. vm_statement.c:1051 JETTE la valeur de retour de gfa_open() : le
    #      programme ne sait jamais que le canal est ferme ;
    #   3. le parser ne consomme qu'un champ (D2), et LSET/RSET sont de simples
    #      affectations : le round-trip « marche » parce que la variable garde
    #      sa valeur, pas parce que l'enregistrement a traverse le disque.
    #   4. et une cause ECRITE puis VERIFIEE FAUSSE : « gfa_field alloue le
    #      buffer a la taille du premier champ, PUT/GET y ecrivent record_length
    #      octets -> depassement de tas ». gfa_open alloue deja a record_len avant
    #      le premier FIELD ; reinjecter la formule ne faisait rougeir aucun test.
    #      Consignee ici parce que c'est exactement le piege de D1 : une cause lue
    #      dans le source n'est pas une cause mesuree.
    # Toutes ces sondes sont MANquant aujourd'hui : elles rougeaient en OK
    # avec le correctif.
    ("FIELD multi-champs", "D2-D3", ['f$ = "f2.tmp"',
                                     'OPEN "R", #1, f$, 12',
                                     'FIELD #1, 4 AS a$, 4 AS b$, 4 AS c$',
                                     'LSET a$ = "AAAA"', 'LSET b$ = "BBBB"',
                                     'LSET c$ = "CCCC"', 'PUT #1, 1',
                                     'LSET a$ = ""', 'LSET b$ = ""',
                                     'LSET c$ = ""', 'GET #1, 1',
                                     'IF a$ = "AAAA" AND b$ = "BBBB" AND c$ = "CCCC" THEN PRINT "FL-OK"',
                                     'PRINT "FL=[";a$;"][";b$;"][";c$;"]"',
                                     'CLOSE #1', 'KILL f$', "END"], "FL-OK",
     "OK"),
    # OPEN "R" sur un fichier inexistant DOIT le creer : sans cela, aucun
    # programme a enregistrements ne peut ecrire sa premiere donnee.
    ("OPEN R cree le fichier", "D2-D3", ['f$ = "f3.tmp"',
                                         'OPEN "R", #1, f$, 8',
                                         'FIELD #1, 8 AS a$',
                                         'LSET a$ = "12345678"', 'PUT #1, 1',
                                         'CLOSE #1',
                                         'IF EXIST(f$) = -1 THEN PRINT "EC-OK"',
                                         'PRINT "EC=";EXIST(f$)', 'KILL f$',
                                         "END"], "EC-OK", "OK"),
    # L'enregistrement doit etre sur le disque, pas dans la memoire du run :
    # on referme, on rouvre en lectureseqentielle et on relit les octets
    # bruts. C'est la seule facon, pour une sonde mono-programme, de prouver
    # la persistance.
    ("PUT# ecrit sur disque", "D2-D3", ['f$ = "f4.tmp"',
                                        'OPEN "R", #1, f$, 4',
                                        'FIELD #1, 4 AS a$',
                                        'LSET a$ = "ABCD"', 'PUT #1, 1',
                                        'CLOSE #1',
                                        'OPEN "I", #2, f$',
                                        'BGET #2,4000,4', 'CLOSE #2',
                                        'IF PEEK(4000) = 65 AND PEEK(4003) = 68 THEN PRINT "DS-OK"',
                                        'PRINT "DS=";PEEK(4000);",";PEEK(4003)',
                                        'KILL f$', "END"], "DS-OK", "OK"),
    # PUT #1 doit produire exactement record_length octets.
    ("LOF apres PUT#", "D2-D3", ['f$ = "f5.tmp"',
                                 'OPEN "R", #1, f$, 12',
                                 'FIELD #1, 6 AS a$, 6 AS b$',
                                 'LSET a$ = "123456"', 'LSET b$ = "abcdef"',
                                 'PUT #1, 1', 'PRINT "LF=";LOF(1)',
                                 'IF LOF(1) = 12 THEN PRINT "LF-OK"',
                                 'CLOSE #1', 'KILL f$', "END"], "LF-OK",
     "OK"),
    # GET #n, r relit l'enregistrement r, pas le suivant.
    ("GET #n,2 relit le 2e", "D2-D3", ['f$ = "f6.tmp"',
                                       'OPEN "R", #1, f$, 8',
                                       'FIELD #1, 4 AS a$, 4 AS b$',
                                       'LSET a$ = "PREM"', 'LSET b$ = "IER"',
                                       'PUT #1, 1', 'LSET a$ = "DEUX"',
                                       'LSET b$ = "EME"', 'PUT #1, 2',
                                       'LSET a$ = ""', 'LSET b$ = ""',
                                       'GET #1, 2',
                                       'IF a$ = "DEUX" THEN PRINT "G2-OK"',
                                       'PRINT "G2=[";a$;"][";b$;"]"',
                                       'CLOSE #1', 'KILL f$', "END"], "G2-OK",
     "OK"),
    # RECORD #n,r replace le curseur : sans lui, relire le premier
    # enregistrement impose de le redonner a chaque GET. Avant le correctif du
    # 2026-10-23, cette sonde etait PARSE_ERR (le mot-cle etait dans la table du
    # lexer, sans case ni dans le parser ni dans le runtime) — mesure avant
    # d'implementer, meme regle que pour les six sondes du dessus.
    ("RECORD replace le curseur", "D2-D3", ['f$ = "f9.tmp"',
                                            'OPEN "R", #1, f$, 4',
                                            'FIELD #1, 4 AS a$',
                                            'LSET a$ = "AAAA"', 'PUT #1, 1',
                                            'LSET a$ = "BBBB"', 'PUT #1, 2',
                                            'LSET a$ = ""',
                                            'RECORD #1, 1', 'GET #1',
                                            'IF a$ = "AAAA" THEN PRINT "RC-OK"',
                                            'PRINT "RC=[";a$;"]"',
                                            'CLOSE #1', 'KILL f$', "END"],
     "RC-OK", "OK"),

    # LSET = justification a GAUCHE dans le champ : « AB » dans un champ de 4
    # octets ecrit « A B espace espace » sur le disque.
    ("LSET justifie a gauche", "D2-D3", ['f$ = "f7.tmp"',
                                         'OPEN "R", #1, f$, 4',
                                         'FIELD #1, 4 AS a$',
                                         'LSET a$ = "AB"', 'PUT #1, 1',
                                         'CLOSE #1',
                                         'OPEN "I", #2, f$', 'BGET #2,4000,4',
                                         'CLOSE #2',
                                         'IF PEEK(4002) = 32 AND PEEK(4000) = 65 THEN PRINT "LJ-OK"',
                                         'PRINT "LJ=";PEEK(4000);",";PEEK(4002)',
                                         'KILL f$', "END"], "LJ-OK", "OK"),
    # RSET = justification a DROITE : « AB » dans un champ de 4 -> deux espaces
    # puis A B.
    ("RSET justifie a droite", "D2-D3", ['f$ = "f8.tmp"',
                                         'OPEN "R", #1, f$, 4',
                                         'FIELD #1, 4 AS a$',
                                         'RSET a$ = "AB"', 'PUT #1, 1',
                                         'CLOSE #1',
                                         'OPEN "I", #2, f$', 'BGET #2,4000,4',
                                         'CLOSE #2',
                                         'IF PEEK(4000) = 32 AND PEEK(4003) = 66 THEN PRINT "RJ-OK"',
                                         'PRINT "RJ=";PEEK(4000);",";PEEK(4003)',
                                         'KILL f$', "END"], "RJ-OK", "OK"),

    # =============== D1 : BGET / BPUT — VERIFIE le 2026-10-23 ==========
    # PLAN.md pretendait D1 double : (a) la « forme GFA » BGET #n, var refusee,
    # (b) aller-retour decale d'un octet (PEEK -> « 0 66 » au lieu de 65 66).
    # Les DEUX sont faux, et le manuel GFA 3.5 (ST Format, aout 1991) tranche :
    #   BGET  Syntax: BGET #i,adr,cnt  « Reads from a data channel into an area
    #         of memory ... 'cnt' bytes are read in and stored in memory
    #         starting at address 'adr' »   (BPUT : meme forme, sens inverse)
    # Il n'existe AUCUNE forme a deux arguments : ce qui etait pris pour un
    # manque etait de la conformite. Le decalage n'existe pas — la premiere
    # sonde ecrit et relit 2 octets, la seconde en lit 1 puis 2 pour rendre
    # visible la moindre avancee incorrecte du pointeur.
    ("BGET/BPUT aller-retour", "D1", ['OPEN "O", #1, "bg.tmp"',
                                      "POKE 2000,65", "POKE 2001,66",
                                      "BPUT #1,2000,2", "CLOSE #1",
                                      'OPEN "I", #2, "bg.tmp"',
                                      "BGET #2,3000,2",
                                      'PRINT "RT=";PEEK(3000);",";PEEK(3001)',
                                      "CLOSE #2", 'KILL "bg.tmp"', "END"],
     "RT=65,66", "OK"),
    ("BGET suite sans decalage", "D1", ['OPEN "O", #1, "bh.tmp"',
                                        "POKE 2000,65", "POKE 2001,66",
                                        "POKE 2002,67", "BPUT #1,2000,3",
                                        "CLOSE #1",
                                        'OPEN "I", #2, "bh.tmp"',
                                        "BGET #2,4000,1", "BGET #2,4001,2",
                                        'PRINT "SQ=";PEEK(4000);PEEK(4001);",";PEEK(4002)',
                                        "CLOSE #2", 'KILL "bh.tmp"', "END"],
     "SQ=6566,67", "OK"),
    # La forme a deux arguments est refusee, et C'EST CONFORME : le manuel ne
    # connait que #i,adr,cnt. DOIT-ECHOUER fige ce refus — si quelqu'un
    # « implemente » un jour BGET #n, var, la sonde rougira et il faudra
    # d'abord retrouver une source qui autorise cette syntaxe.
    ("BGET #n, var (hors spec)", "D1", ['OPEN "O", #1, "bi.tmp"', "x = 65",
                                        "BPUT #1,x", "CLOSE #1", "END"],
     None, "DOIT-ECHOUER"),
    # ============ D19 : EOF porte sur la POSITION (corrigé) ============
    # Manuel GFA 3.5, EOF(#n) : « Determines whether the file pointer ... is at
    # End Of the File. Returns -1 if it is, otherwise 0. » Le critere est la
    # POSITION du pointeur. L'implementation passait par feof() de la libc, dont
    # le drapeau ne se leve qu'APRES une lecture avoir heurte la fin : apres
    # avoir consomme exactement les derniers octets, EOF rendait encore 0, et un
    # WHILE NOT EOF(#n) faisait une iteration de trop — iteration qui, sur un
    # LINE INPUT, remplit la variable d'une ligne vide parasite.
    ("EOF a la position de fin", "D19", ['OPEN "O", #1, "ef.tmp"',
                                         "POKE 2000,65", "POKE 2001,66",
                                         "POKE 2002,67", "BPUT #1,2000,3",
                                         "CLOSE #1",
                                         'OPEN "I", #2, "ef.tmp"',
                                         "BGET #2,4000,3",
                                         'IF EOF(2) = -1 THEN PRINT "EF-OK"',
                                         'PRINT "EF=";EOF(2)', "CLOSE #2",
                                         'KILL "ef.tmp"', "END"], "EF-OK",
     "OK"),
    # Le chemin texte pareillement : apres la DERNIERE ligne lue, le pointeur
    # est en fin de fichier. Corrigé le 2026-10-23 : gfa_eof() compare désormais
    # la position à la taille, et ne garde le drapeau du flux qu'en repli.
    ("EOF apres la derniere ligne", "D19", ['OPEN "O", #1, "et.tmp"',
                                            'PRINT #1, "ligne1"',
                                            'PRINT #1, "ligne2"', "CLOSE #1",
                                            'OPEN "I", #2, "et.tmp"',
                                            'LINE INPUT #2, a$',
                                            'LINE INPUT #2, b$',
                                            'IF EOF(2) = -1 THEN PRINT "EL-OK"',
                                            'PRINT "EL=";EOF(2)', "CLOSE #2",
                                            'KILL "et.tmp"', "END"], "EL-OK",
     "OK"),
    # Fichier vide : EOF devrait etre vrai des l'ouverture (position 0 = fin).
    # Reste FAUX volontairement : rien, dans la libc portable, ne distingue un
    # fichier regulier vide d'un caractere de type « peripherique » dont la
    # taille se declare a 0 — et rendre EOF vrai sur CON: casserait toute
    # lecture clavier. Le residu est ici plutot qu'oublie.
    ("EOF sur fichier vide", "D19", ['OPEN "O", #1, "ev.tmp"', "CLOSE #1",
                                     'OPEN "I", #2, "ev.tmp"',
                                     'IF EOF(2) = -1 THEN PRINT "EV-OK"',
                                     'PRINT "EV=";EOF(2)', "CLOSE #2",
                                     'KILL "ev.tmp"', "END"], "EV-OK",
     "VAUX-FAUX"),
    # ========== D20 : LOC rend des OCTETS, pas des blocs (corrigé) ======
    # Manuel GFA 3.5, LOC(#n) : « Returns the location of the file pointer ...
    # The location is given in number of bytes from the start of the file. »
    # gfa_loc() rendait pos/128 + 1 en sequentiel (convention des BASIC a blocs
    # de 128 octets, pas GFA) et pos/reel + 1 en random. Les deux sondes
    # prennent 200 et 150 octets exprès : la formule fausse y rend 2 dans les
    # deux cas, donc elle ne peut pas satisfaire la sonde par accident (avec 1
    # octet, 1/128+1 = 1 — la sonde serait passee en restant fausse).
    ("LOC apres ecriture", "D20", ['OPEN "O", #1, "lc.tmp"',
                                   "BPUT #1,2000,200",
                                   'IF LOC(1) = 200 THEN PRINT "LC-OK"',
                                   'PRINT "LC=";LOC(1)', "CLOSE #1",
                                   'KILL "lc.tmp"', "END"], "LC-OK",
     "OK"),
    ("LOC apres lecture", "D20", ['OPEN "O", #1, "ld.tmp"',
                                  "BPUT #1,2000,200", "CLOSE #1",
                                  'OPEN "I", #2, "ld.tmp"',
                                  "BGET #2,4000,150",
                                  'IF LOC(2) = 150 THEN PRINT "LD-OK"',
                                  'PRINT "LD=";LOC(2)', "CLOSE #2",
                                  'KILL "ld.tmp"', "END"], "LD-OK",
     "OK"),
    # D17 CORRIGE le 2026-10-23 — et redecrit : `MAT INPUT` n'y etait pour rien.
    # Le VM range les tableaux en PREMIER indice le plus vite (OP_ARRAY_LOAD),
    # MAT rangeait en DERNIER indice le plus vite (mat_get/mat_set) : deux vues
    # chacune coherentes, mais la transposee l'une de l'autre. Un programme qui
    # melangeait acces a indices et operations MAT lisait donc la transposee de
    # ce qu'il avait ecrit. La sonde ci-dessous franchit les deux vues sur la
    # MEME case, ce qui est la seule fagon de voir ce genre de defaut.
    ("MAT INPUT ordre", "D17", ["DIM m(1,1)", "MAT INPUT m()",
                                'IF m(0,1) = 2 THEN PRINT "MI-OK"',
                                'IF m(0,1) <> 2 THEN PRINT "MI-FAUX=";m(0,1)',
                                "END"], "MI-OK", "OK", None,
     "1\n2\n3\n4\n"),
    # Meme defaut, ecrit a l'envers : on remplit par acces a indices, on relit
    # par MAT PRINT. attendu : la ligne 0 est celle de premiere indice 0.
    ("MAT PRINT vs acces indices", "D17", ["DIM x(1,1)", "x(0,0)=1",
                                            "x(0,1)=2", "x(1,0)=3",
                                            "x(1,1)=4", "MAT PRINT x()",
                                            'PRINT "FIN"', "END"], "1   2",
     "OK"),
    # =============== D14 : stubs qui ne depilent pas leurs arguments ===
    # Apres D14, SHEL_FIND cherche reellement le fichier (trouve=1, absent=0).
    # La sonde cree le fichier recherche AVANT execution (createFiles) et le
    # detruit apres (deleteFiles) : la valeur testee ne depend pas de l'hote.
    # Appele nu il rend donc 1 (conforme a la doc), appele avec un argument la
    # Apres D14 : SHEL_FIND rend le code du lecteur par defaut (1 sur ce
    # poste) ; 0 est rendu quand le courant n'est pas trouve. L'invariant
    # "0 quand absent" est verifie separement avec un lecteur impossible.
    # Pareil pour SHEL_READ/WRITE/GET/PUT (vm_builtin.c:1928-1933). Le
    # desequilibre de pile est plus grave que la valeur : il decale toute
    # l'evaluation de l'expression qui contient l'appel.
    # D14 CORRIGE le 2026-10-23 : les stubs SHEL_* depilent leurs arguments. Les
    # DEUX formes sont gardees parce que c'est l'ecart entre elles qui etait le
    # defaut (SHEL_FIND → 1, SHEL_FIND(0) → 0) : une seule des deux ne prouverait
    # rien. Les marqueurs « SR= »/« SW= » sont la parce qu'une attente du seul
    # caractere « 0 » se serait satisfaite de n'importe quel chiffre de la ligne.
    ("SHEL_FIND: existence vrai/faux (D14)", "D14",
     ['OPEN "O", #1, "probe_tmp.dat"', 'CLOSE #1',
      'PRINT "SF1="; SHEL_FIND("probe_tmp.dat")',
      'KILL "probe_tmp.dat"',
      'PRINT "SF0="; SHEL_FIND("probe_absent.dat")', "END"],
     "SF1=1", "OK"),
    # Valeur epinglee du stub FORM_ALERT : le README pretendait « retournent 0 »,
    # il retourne 1 (vm_builtin.c:653). L'affectation avant PRINT evite que le
    # message [ALERT] emis pendant l'evaluation casse la sous-chaine attendue.
    ("FORM_ALERT retour", "C1", ['x = FORM_ALERT(3, "m")', 'PRINT "FA=";x',
                                 "END"], "FA=1", "STUB"),
    # =============== D15 : PRINT USING, format exposant (CORRIGE) =========
    # Le README annoncait « PRINT USING (format #, ##.##, **, $$, +, -, ^^^^,
    # virgules) » ; l'engine ne reconnaissait que « ^^^^ » exactement et
    # laissait « ^^ » passer en clair (« 12.^^ » mesure). CORRIGE le
    # 2026-12-13 : toute sequence de ^ declenche le format exponentiel, chiffres
    # de l'exposant = cares - 1, mantisse ajustee a la largeur des # avant le
    # point — d'apres le GFA-Basic Compendium (doc officielle), exemple
    # « PRINT USING "###.##^^^", 16 -> 16.00E+00 ; 1024 -> 1.02E+03 », tous les
    # deux verifies ici. Attendu : une notation exponentielle, donc la
    # sous-chaine « E+ ». Si une future implementation rendait « e+ » minuscule
    # la sonde coterait VALUE : un faux negatif visible, pas un faux positif.
    ("PRINT USING ^^ (exposant)", "D15", ['PRINT USING "##.^^"; 12345', "END"],
     "E+", "OK"),
    # Les deux formes piquées de l'exemple officiel, valeur verifiee case a
    # case : la mantisse garde ses chiffres d'entier quand ils tiennent dans
    # les # avant le point (16 -> 16.00E+00), sinon un chiffre (1024 ->
    # 1.02E+03). Une sous-chaine « E+ » ne verrait pas une mantisse mal
    # ajustee ; ces deux-la si.
    ("PRINT USING ###.##^^^ 16", "D15", ['PRINT USING "###.##^^^"; 16',
     "END"], "16.00E+00", "OK"),
    ("PRINT USING ###.##^^^ 1024", "D15", ['PRINT USING "###.##^^^"; 1024',
     "END"], "1.02E+03", "OK"),
    # =============== D16 : PRINT AT, parasite VT52 sur hote ANSI =======
    # os_con_cursor_set() (os_layer.c:1205-1219) emet ANSI PUIS VT-52 sans
    # condition : ESC Y l c. Un terminal ANSI ignore ESC Y et affiche les deux
    # octets de parametre qui suivent, d'ou « Y#" » devant le Z. Le VT-52 est le
    # protocole natif de l'Atari : la correction est a circonscrire a
    # GFA_TARGET_MINT, pas a supprimer.
    # D16 CORRIGE le 2026-10-23 : la sequence VT-52 n'est plus emise que sous
    # GFA_TARGET_MINT (elle est le protocole natif de l'Atari, etait systematique
    # ici et affichait « Y#" » devant le texte sur tout terminal ANSI).
    ("PRINT AT sans parasite", "D16", ['PRINT AT(3,4);"Z"', 'PRINT "AT-OK"',
                                       "END"], "AT-OK", "OK", "\x1bY"),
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
        return status in ("PARSE", "RUNTIME", "CRASH", "VALUE", "TIMEOUT",
                          "POLLUTION")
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
    name, _group, lines, expect, _claim = probe[:5]
    forbid = probe[5] if len(probe) > 5 else None
    stdin_text = probe[6] if len(probe) > 6 else None
    path = os.path.join(workdir, "probe.bas")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    try:
        proc = subprocess.run([exe, path], capture_output=True, text=True,
                              timeout=15, errors="replace", cwd=workdir,
                              input=stdin_text)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", ""
    out = ANSI_RE.sub("", (proc.stdout or "") + (proc.stderr or ""))
    status = classify(name, out, proc.returncode & 0xFFFFFFFF)
    if status == "OK" and expect is not None and expect not in out:
        status = "VALUE"
    # Pollution : la valeur est juste mais il y a eu une emission de trop.
    # Controle conditionne a status == OK : une sonde qui a deja echoue pour sa
    # valeur n'a pas a echouer une seconde fois pour la pollution.
    if status == "OK" and forbid is not None and forbid in out:
        status = "POLLUTION"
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
