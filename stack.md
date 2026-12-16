**hardware:**

STM32 timer / DAC → reconstruction filter → op-amp + MOSFET current
sink → test load / cell
Kelvin voltage sense + shunt current sense → analog gain / anti-alias
filters → dual ADC + DMA → MCU DSP → UART / PC

**software**:

kiCad + ngspice
STM32CubeIDE
Arm GNU Toolchain, OpenOCD
Python, NumPy, SciPly, Matplotlib
Git obv
