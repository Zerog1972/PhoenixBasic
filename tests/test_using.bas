' test_using.bas - regression D15 : PRINT USING « ^^ », format exposant.
' D'apres le GFA-Basic Compendium (doc officielle GFA Systemtechnik), exemple
' « PRINT USING "###.##^^^", 16 » -> 16.00E+00 et 1024 -> 1.02E+03.
' La mantisse garde ses chiffres d'entier quand ils tiennent dans les # avant
' le point ; sinon elle revient a un chiffre. Chiffres de l'exposant = cares-1.
PRINT USING "##.^^"; 12345
PRINT USING "###.##^^^"; 16
PRINT USING "###.##^^^"; 1024
PRINT USING "###.##^^^"; 2
END
