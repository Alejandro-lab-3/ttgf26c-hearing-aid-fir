`default_nettype none

module tt_um_hearing_aid_fir (
    input  wire [7:0] ui_in,    // Muestra de audio de entrada (0..255, silencio = 128)
    output wire [7:0] uo_out,   // Muestra de audio filtrada
    input  wire [7:0] uio_in,   // uio_in[1:0]: Selector de perfil auditivo
    output wire [7:0] uio_out,  // No usado
    output wire [7:0] uio_oe,   // Habilitación de salida bidireccional (0 = entrada)
    input  wire       ena,      // Señal de habilitación del diseño
    input  wire       clk,      // Reloj de muestreo
    input  wire       rst_n     // Reset activo en bajo
);

    // Configurar pines bidireccionales como entradas
    assign uio_out = 8'b0;
    assign uio_oe  = 8'b0;

    // Registro de salida
    reg [7:0] audio_out_reg;
    assign uo_out = audio_out_reg;

    // Línea de retardo secuencial (4 taps) con signo (-128 a +127)
    reg signed [8:0] x0, x1, x2, x3;

    // Conversión de offset-binary (0..255) a complemento a dos centrado en 0
    wire signed [8:0] sample_in = $signed({1'b0, ui_in}) - 9'sd128;

    // Acumuladores combinacionales de 12 bits para evitar overflow
    wire signed [11:0] fir_lowpass;
    wire signed [11:0] fir_bandpass;
    wire signed [11:0] fir_attenuate;
    reg  signed [11:0] selected_y;

    // 1. Filtro Pasa-Bajas: (x0 + 2*x1 + 2*x2 + x3) >>> 3
    assign fir_lowpass = {3'b000,(x0 + (x1 <<< 1) + (x2 <<< 1) + x3) >>> 3};

    // 2. Filtro Pasa-Banda Vocal: (x0 + x1 - x2 - x3) >>> 2
    assign fir_bandpass = {3'b000,(x0 + x1 - x2 - x3) >>> 2};

    // 3. Atenuador de protección (-6 dB): x0 >>> 1
    assign fir_attenuate = {3'b000,x0 >>> 1};

    // Selección del perfil auditivo según uio_in[1:0]
    always @(*) begin
        case (uio_in[1:0])
            2'b00:   selected_y = {3'b000,x0};            // Modo Bypass
            2'b01:   selected_y = fir_lowpass;   // Modo Suavizado (Pasa-bajas)
            2'b10:   selected_y = fir_bandpass;  // Modo Voz (Pasa-banda)
            2'b11:   selected_y = fir_attenuate; // Modo Protección (-6 dB)
            default: selected_y = {3'b000,x0};
        endcase
    end

    // Re-centrado a offset-binary (+128) y saturación segura a [0, 255]
    wire signed [11:0] y_offset = selected_y + 12'sd128;
    wire [7:0] y_saturated = (y_offset < 12'sd0)   ? 8'd0 :
                             (y_offset > 12'sd255) ? 8'd255 :
                                                     y_offset[7:0];

    // Lógica secuencial síncrona
    always @(posedge clk) begin
        if (!rst_n) begin
            x0            <= 9'sd0;
            x1            <= 9'sd0;
            x2            <= 9'sd0;
            x3            <= 9'sd0;
            audio_out_reg <= 8'd128; // Silencio sin chasquidos al reiniciar
        end else if (ena) begin
            // Desplazamiento de muestras (z^-1)
            x0 <= sample_in;
            x1 <= x0;
            x2 <= x1;
            x3 <= x2;

            // Actualización de salida filtrada
            audio_out_reg <= y_saturated;
        end
    end

    // Evitar warnings de señales no usadas en el linter de Tiny Tapeout
    wire _unused = &{uio_in[7:2], 1'b0};

endmodule
