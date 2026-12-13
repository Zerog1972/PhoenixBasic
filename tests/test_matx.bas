' test_matx.bas - regression D4 / solde D8' : MAT XCPY (forme du manuel,
' copie en transposant, la source reste intacte) et produit par un scalaire.
DIM a(1,1)
a(0,0)=1
a(0,1)=2
a(1,0)=3
a(1,1)=4
DIM b(1,1)
MAT XCPY b() = a()
IF b(0,0)=1 AND b(0,1)=3 AND b(1,0)=2 AND b(1,1)=4 THEN PRINT "T1-OK"
IF a(1,0)=3 THEN PRINT "T2-OK"
MAT c = 3 * a()
IF c(0,0)=3 AND c(1,1)=12 THEN PRINT "T3-OK"
MAT a = 2 * a()
IF a(0,0)=2 AND a(1,1)=8 THEN PRINT "T4-OK"
k=5
MAT d = k * c()
IF d(0,1)=30 THEN PRINT "T5-OK"
END
