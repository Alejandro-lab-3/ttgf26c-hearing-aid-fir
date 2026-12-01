import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles


@cocotb.test()
async def test_project(dut):
    dut._log.info("Iniciando pruebas del Coprocesador FIR Auditivo")

    # Configurar reloj de 48 kHz (periodo ~20.83 us -> 20 us aproximado)
    clock = Clock(dut.clk, 20, units="us")
    cocotb.start_soon(clock.start())

    # Reset inicial
    dut.ena.value = 1
    dut.ui_in.value = 128  # Silencio (offset binary)
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)

    # Verificar estado de silencio tras reset
    assert int(dut.uo_out.value) == 128, f"Esperado 128 tras reset, obtenido {int(dut.uo_out.value)}"

    # ---------------------------------------------------------
    # PRUEBA 1: Modo Bypass (uio_in = 00)
    # ---------------------------------------------------------
    dut._log.info("Probando Modo 00: Bypass")
    dut.uio_in.value = 0b00
    dut.ui_in.value = 200  # Señal positiva (+72)
    await ClockCycles(dut.clk, 2)
    assert int(dut.uo_out.value) == 200, f"Bypass fallo: esperado 200, obtenido {int(dut.uo_out.value)}"

    # ---------------------------------------------------------
    # PRUEBA 2: Modo Pasa-Banda Vocal (uio_in = 10) - Rechazo DC
    # ---------------------------------------------------------
    dut._log.info("Probando Modo 10: Pasa-Banda Vocal (rechazo de ruido DC/grave)")
    dut.uio_in.value = 0b10
    dut.ui_in.value = 200  # Señal constante (+72)
    # Esperar 6 ciclos para llenar los 4 taps (x0=x1=x2=x3 = +72)
    # (72 + 72 - 72 - 72) / 4 = 0 -> salida centrada en 128
    await ClockCycles(dut.clk, 6)
    assert int(dut.uo_out.value) == 128, f"Rechazo DC fallo: esperado 128, obtenido {int(dut.uo_out.value)}"

    # ---------------------------------------------------------
    # PRUEBA 3: Modo Pasa-Bajas (uio_in = 01) - Atenuacion alta frecuencia
    # ---------------------------------------------------------
    dut._log.info("Probando Modo 01: Filtro Pasa-Bajas")
    dut.uio_in.value = 0b01
    # Inyectar onda alternante rapida (Nyquist): +64 (192) y -64 (64)
    # (64 - 128 + 128 - 64) / 8 = 0 -> salida debe suavizarse cerca de 128
    samples = [192, 64, 192, 64, 192, 64]
    for s in samples:
        dut.ui_in.value = s
        await ClockCycles(dut.clk, 1)

    await ClockCycles(dut.clk, 1)
    out_val = int(dut.uo_out.value)
    assert out_val == 128, f"Pasa-bajas Nyquist fallo: esperado 128, obtenido {out_val}"

    # ---------------------------------------------------------
    # PRUEBA 4: Modo Proteccion -6 dB (uio_in = 11)
    # ---------------------------------------------------------
    dut._log.info("Probando Modo 11: Atenuacion de Proteccion (-6 dB)")
    dut.uio_in.value = 0b11
    dut.ui_in.value = 208  # +80 respecto a 128
    await ClockCycles(dut.clk, 2)
    # +80 / 2 = +40 -> 128 + 40 = 168
    assert int(dut.uo_out.value) == 168, f"Atenuador fallo: esperado 168, obtenido {int(dut.uo_out.value)}"

    dut._log.info("Todas las pruebas pasaron exitosamente.")
