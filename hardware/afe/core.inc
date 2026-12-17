.include hardware/afe/vendor/OPAx197.LIB
.include hardware/afe/vendor/on.lib
R1 dac cmd 9.9k
R2 cmd 0 100
C1 cmd 0 100n IC=0.01
XU1A cmd sh vcc 0 drive OPAx197
R3 drive gate 100
R4 gate 0 100k
XQ1 drain gate sh F2N7002
R5 sh 0 10
XU1B sh fb vcc 0 iraw OPAx197
R6 fb 0 100
R7 iraw fb 9.9k
XU1C drain buf vcc 0 buf OPAx197
R8 buf vn 10k
R9 vraw vn 40k
R10 supply vp 10k
R11 vp 0 40k
XU1D vp vn vcc 0 vraw OPAx197
R12 vraw vout 1k
C2 vout 0 33n
R13 iraw iout 1k
C3 iout 0 33n
C4 vcc 0 100n
C5 vcc 0 1u
