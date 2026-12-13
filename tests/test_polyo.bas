DIM x(2)
DIM y(2)
x(0) = 0
x(1) = 20
y(0) = 0
y(1) = 0
POLYLINE 2, x(), y()
PRINT "P0="; POINT(10,0)
POLYLINE 2, x(), y() OFFSET 30, 40
PRINT "PO="; POINT(40,40)
PRINT "D7OK"
END
