REM fatal_stop.bas - Fixture de tests/test_fatal.c (hors suite test-bas)
REM
REM Volontairement nomme sans prefixe test_ : FATAL doit terminer le programme
REM avec un code retour non nul (cahier des charges, section 11), ce que la
REM boucle test-bas interpreterait comme un echec.
REM
REM Ce que verifie test_fatal.c en lancant ce programme :
REM   - le processus rend un code retour non nul,
REM   - le gestionnaire ON ERROR (fatal_handler) n'est PAS execute,
REM   - l'execution s'arrete avant PRINT "APRES FATAL",
REM   - la sortie emise avant FATAL est conservee.
PRINT "AVANT FATAL"
ON ERROR GOTO fatal_handler
FATAL 99
PRINT "APRES FATAL"
END
fatal_handler:
PRINT "KO FATAL"
END
