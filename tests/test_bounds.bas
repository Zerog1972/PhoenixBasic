REM test_bounds.bas - Bornes de tableaux (regression D8 / D9)
REM
REM Correction 2026-10-19 :
REM   * DIM a(n) couvre desormais les indices base..n INCLUS (conformite GFA) :
REM     0..4 pour OPTION BASE 0, 1..3 pour OPTION BASE 1.
REM   * Un indice hors bornes leve l'erreur GFA 16 (Array index too large) en
REM     lecture comme en ecriture. Avant la correction, le controle n'etait
REM     applique QUE si OPTION BASE etait non nul : avec la base 0 par defaut,
REM     z(5) = 99 ecrivait hors du bloc alloue (corruption silencieuse du tas)
REM     et z(9) renvoyait la memoire voisine (ex. 4.85e-28).
REM   * Consequence : QSORT / SSORT trient vraiment la plage demandee, meme
REM     quand DIM dimensionne exactement cette plage (DIM q(4) : QSORT q(),0,4).
REM
REM Aucun RESUME ici : voir defaut D5 (RESUME nu rejoue l'instruction fautive).
REM Le gestionnaire est quitte par GOTO, et ON ERROR est rearme avant chaque cas.
passed = 0
failed = 0

REM --- 1. DIM b(4) = 5 elements (indices 0..4) ------------------------
DIM b(4)
b(0) = 10
b(1) = 20
b(2) = 30
b(3) = 40
b(4) = 50
IF b(4) = 50 THEN passed = passed + 1 ELSE failed = failed + 1
s = 0
FOR i = 0 TO 4
s = s + b(i)
NEXT i
IF s = 150 THEN passed = passed + 1 ELSE failed = failed + 1

REM --- 2. DIM? rend la borne haute declaree, pas le nombre de cases ----
d$ = DIM?(b)
IF d$ = "4" THEN passed = passed + 1 ELSE failed = failed + 1

REM --- 3. tableau 2D : DIM m(1,2) -> 0..1 x 0..2 ----------------------
DIM m(1,2)
m(1,2) = 7
m(0,0) = 1
IF m(1,2) = 7 AND m(0,0) = 1 THEN passed = passed + 1 ELSE failed = failed + 1
d2$ = DIM?(m)
IF d2$ = "1,2" THEN passed = passed + 1 ELSE failed = failed + 1

REM --- 4. ecriture hors bornes -> erreur 16 ---------------------------
ON ERROR GOTO e1
b(9) = 1
failed = failed + 1
GOTO k1
e1:
IF ERR = 16 THEN passed = passed + 1 ELSE failed = failed + 1
k1:

REM --- 5. lecture hors bornes -> erreur 16 ----------------------------
ON ERROR GOTO e2
x = b(9)
failed = failed + 1
GOTO k2
e2:
IF ERR = 16 THEN passed = passed + 1 ELSE failed = failed + 1
k2:

REM --- 6. QSORT sur la plage exacte d'un DIM "juste" (D9) -------------
DIM q(4)
q(0) = 5
q(1) = 2
q(2) = 9
q(3) = 1
q(4) = 7
QSORT q(), 0, 4
IF q(0) = 1 AND q(1) = 2 AND q(2) = 5 AND q(3) = 7 AND q(4) = 9 THEN
passed = passed + 1
ELSE
failed = failed + 1
ENDIF

REM --- 7. SSORT avec la borne haute = dernier indice (D9) -------------
DIM e(3)
e(0) = 4
e(1) = 1
e(2) = 3
e(3) = 2
SSORT e(), 0, 3
IF e(0) = 1 AND e(1) = 2 AND e(2) = 3 AND e(3) = 4 THEN
passed = passed + 1
ELSE
failed = failed + 1
ENDIF

REM --- 8. OPTION BASE 1 : indices 1..n --------------------------------
OPTION BASE 1
DIM c(3)
c(1) = 11
c(2) = 22
c(3) = 33
IF c(1) = 11 AND c(2) = 22 AND c(3) = 33 THEN
passed = passed + 1
ELSE
failed = failed + 1
ENDIF
d3$ = DIM?(c)
IF d3$ = "3" THEN passed = passed + 1 ELSE failed = failed + 1

REM --- 9. avec OPTION BASE 1, l'indice 0 est refuse (erreur 16) -------
ON ERROR GOTO e3
c(0) = 5
failed = failed + 1
GOTO k3
e3:
IF ERR = 16 THEN passed = passed + 1 ELSE failed = failed + 1
k3:

REM --- 10. apres ERASE, DIM recree en conservant la base --------------
ERASE c
DIM c(3)
c(3) = 44
IF c(3) = 44 THEN passed = passed + 1 ELSE failed = failed + 1

IF failed = 0 THEN PRINT "TOUT OK BOUNDS" ELSE PRINT "ECHEC BOUNDS " + STR$(failed)
END
