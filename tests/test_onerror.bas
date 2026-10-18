REM test_onerror.bas - ON ERROR GOTO, ERROR, RESUME NEXT, ERR
REM Verifie le pipeline complet de gestion d'erreur:
REM   - ERROR n        -> handler, ERR = n
REM   - division par 0 -> handler, ERR = 0 (code officiel 11.2 #0)
REM   - RESUME NEXT    -> reprend l'instruction suivante
REM   - ERR = 0        -> apres RESUME
REM Le cas FATAL est deplace dans fatal_stop.bas : il termine le programme en
REM erreur (code retour non nul) et serait compte comme un echec par la boucle
REM test-bas. C'est tests/test_fatal.c qui le verifie.
PRINT "--- ON ERROR / RESUME ---"
x = 0

REM 1. ERROR explicite
ON ERROR GOTO err1
ERROR 7
PRINT "AUCUN1"
err1:
IF ERR = 7 THEN x = x + 1 ELSE PRINT "KO ERR1"

REM 2. Division par zero : code officiel #0 du cahier (l'implementait levait 11,
REM qui est en realite « Not GFA-BASIC 3.5 program »). ERR valant 0 y compris
REM sans erreur, le compteur h prouve que le gestionnaire a bien ete appele :
REM sans lui, l'assertion serait satisfaite meme si l'erreur n'eclatait jamais.
h = 0
ON ERROR GOTO err2
y = 10 / 0
PRINT "AUCUN2"
err2:
h = h + 1
IF ERR = 0 THEN x = x + 1 ELSE PRINT "KO ERR2"
IF h = 1 THEN x = x + 1 ELSE PRINT "KO ERR2-APPEL"

REM 3. RESUME NEXT : reprend apres l'instruction fautive
ON ERROR GOTO err3
z = 100 / 0
w = 42
IF w = 42 THEN x = x + 1 ELSE PRINT "KO RESNEXT"
GOTO after3
err3:
RESUME NEXT
after3:

REM 4. ERR remise a zero apres RESUME
IF ERR = 0 THEN x = x + 1 ELSE PRINT "KO ERRCLR"

IF x = 5 THEN PRINT "TOUT OK ON ERROR" ELSE PRINT "ECHEC ON ERROR"
END
