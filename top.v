// NTH VERILOG EMITTER
module top(
    input wire clk,
    output reg [31:0] data_out
);
    always @(posedge clk) begin
        data_out <= 32'h0;
    end
endmodule
