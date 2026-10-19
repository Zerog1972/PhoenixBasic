REM test_poly.bas - Polylignes / polygones sur tableau (regression D7)
REM
REM Correction 2026-10-19 : le mode de OP_POLY_GFX (0 ligne, 1 plein, 2 bezier,
REM 3 marqueurs) etait range dans operand.int_val, qui porte AUSSI le pointeur
REM de la variable tableau (gfa_instruction.operand est une union). Le pointeur
REM etait donc ecrase par 0..3 et la VM dereferencait l'adresse 0x00000002 :
REM violation d'acces systematique, independamment du contenu du tableau et
REM meme avec n = 0. Le mode est desormais dans operand2.
REM
REM Les controles GFA du cahier 11.2 sont en force et verifies ici :
REM   27  Too many points for Polyline/Polyfill/Polymark max. 128
REM   28  Array must have one dimension
REM   29  Number of points too large for array
REM (Auparavant n etait plafonne a 32 puis tronque en silence : polygone faux.)
passed = 0
failed = 0

DIM p(7)
p(0) = 10
p(1) = 10
p(2) = 40
p(3) = 10
p(4) = 40
p(5) = 30
p(6) = 10
p(7) = 30

REM --- 1. POLYMARK dessine reellement les 4 points --------------------
POLYMARK 4, p()
IF POINT(10,10) = 1 AND POINT(40,10) = 1 THEN passed = passed + 1 ELSE failed = failed + 1
IF POINT(40,30) = 1 AND POINT(10,30) = 1 THEN passed = passed + 1 ELSE failed = failed + 1

REM --- 2. POLYLINE trace le premier segment (10,10)-(40,10) -----------
POLYLINE 4, p()
IF POINT(20,10) = 1 AND POINT(35,10) = 1 THEN passed = passed + 1 ELSE failed = failed + 1

REM --- 3. POLYFILL / APOLY / CURVE s'executent sans planter -----------
POLYFILL 4, p()
passed = passed + 1
APOLY 4, p()
passed = passed + 1
CURVE 4, p()
passed = passed + 1
IF POINT(10,10) = 1 THEN passed = passed + 1 ELSE failed = failed + 1

REM --- 4. 129 points -> erreur 27 -------------------------------------
DIM big(260)
ON ERROR GOTO e27
POLYLINE 129, big()
failed = failed + 1
GOTO k27
e27:
IF ERR = 27 THEN passed = passed + 1 ELSE failed = failed + 1
k27:

REM --- 5. 128 points passent (limite haute autorisee) -----------------
ON ERROR GOTO e27b
POLYMARK 128, big()
passed = passed + 1
GOTO k27b
e27b:
failed = failed + 1
k27b:

REM --- 6. tableau trop petit pour 2*n -> erreur 29 --------------------
DIM small(5)
ON ERROR GOTO e29
POLYLINE 4, small()
failed = failed + 1
GOTO k29
e29:
IF ERR = 29 THEN passed = passed + 1 ELSE failed = failed + 1
k29:

REM --- 7. tableau a 2 dimensions -> erreur 28 -------------------------
DIM two(2,2)
ON ERROR GOTO e28
POLYLINE 2, two()
failed = failed + 1
GOTO k28
e28:
IF ERR = 28 THEN passed = passed + 1 ELSE failed = failed + 1
k28:

REM --- 8. HLINE (forme « points sur la pile ») toujours fonctionnelle --
HLINE 60,10,50
IF POINT(30,60) = 1 THEN passed = passed + 1 ELSE failed = failed + 1

IF failed = 0 THEN PRINT "TOUT OK POLY" ELSE PRINT "ECHEC POLY " + STR$(failed)
END
