' test_resume.bas - regression D5 (PLAN.md) : RESUME nu rejoue l'enonce
' entier depuis sa tete, pile restauree. Avant la correction, RESUME
' relancait l'opcode en echec sur une pile deja videe : l'erreur ne
' partait pas et le programme refluait dans son gestionnaire.
ON ERROR GOTO h
a=0
b=10/a
GOTO suite
h:
a=2
RESUME
suite:
IF b<>5 THEN PRINT "KO-REPLAY"
' RESUME NEXT sur une instruction ERROR : semantique existante, preservee
ON ERROR GOTO h2
ERROR 7
GOTO fin2
h2:
RESUME NEXT
fin2:
PRINT "DONE"
END
