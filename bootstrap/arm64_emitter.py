"""
NTH Language - ARM64 (AArch64) Direct Binary Machine Code Generator
Emits pure AArch64 CPU instructions directly into ELF64.
Supports Apple Silicon (M1/M2/M3/M4 via Linux/Asahi), AWS Graviton, Android, Raspberry Pi.
NO GCC. NO CLANG. ZERO EXTERNAL TOOLS.
"""

import struct
from ast import *

ELF_BASE_ADDR = 0x400000
ELF_HEADER_SIZE = 64
PHDR_SIZE = 56
CODE_OFFSET = ELF_HEADER_SIZE + PHDR_SIZE
CODE_VADDR = ELF_BASE_ADDR + CODE_OFFSET

# Linux ARM64 Syscalls
SYS_READ   = 63
SYS_WRITE  = 64
SYS_CLOSE  = 57
SYS_MMAP   = 222
SYS_SOCKET = 198
SYS_BIND   = 200
SYS_LISTEN = 201
SYS_ACCEPT = 202
SYS_CLONE  = 220
SYS_EXIT   = 93

class ARM64Buffer:
    """Accumulates raw 32-bit little-endian ARM64 instructions."""
    def __init__(self):
        self.code = bytearray()
        self.data = bytearray()
        self.string_table = {}

    def emit_inst(self, word):
        """Emit a 32-bit ARM64 instruction (little-endian)."""
        self.code.extend(struct.pack('<I', word & 0xFFFFFFFF))

    def pos(self):
        return len(self.code)

    def add_string(self, s):
        if s in self.string_table:
            return self.string_table[s]
        off = len(self.data)
        self.string_table[s] = off
        self.data.extend(s.encode('utf-8'))
        self.data.append(0)
        return off

    # ----- ARM64 Instruction Encoders -----

    def movz(self, rd, imm16, shift=0):
        """MOVZ Xd, #imm16, LSL #shift"""
        hw = (shift // 16) & 3
        inst = 0xD2800000 | (hw << 21) | ((imm16 & 0xFFFF) << 5) | (rd & 0x1F)
        self.emit_inst(inst)

    def movk(self, rd, imm16, shift=0):
        """MOVK Xd, #imm16, LSL #shift"""
        hw = (shift // 16) & 3
        inst = 0xF2800000 | (hw << 21) | ((imm16 & 0xFFFF) << 5) | (rd & 0x1F)
        self.emit_inst(inst)

    def mov_reg(self, rd, rm):
        """ORR Xd, XZR, Xm (MOV Xd, Xm)"""
        inst = 0xAA0003E0 | ((rm & 0x1F) << 16) | (rd & 0x1F)
        self.emit_inst(inst)

    def add(self, rd, rn, rm):
        """ADD Xd, Xn, Xm"""
        inst = 0x8B000000 | ((rm & 0x1F) << 16) | ((rn & 0x1F) << 5) | (rd & 0x1F)
        self.emit_inst(inst)

    def sub(self, rd, rn, rm):
        """SUB Xd, Xn, Xm"""
        inst = 0xCB000000 | ((rm & 0x1F) << 16) | ((rn & 0x1F) << 5) | (rd & 0x1F)
        self.emit_inst(inst)

    def mul(self, rd, rn, rm):
        """MUL Xd, Xn, Xm (MADD Xd, Xn, Xm, XZR)"""
        inst = 0x9B007C00 | ((rm & 0x1F) << 16) | ((rn & 0x1F) << 5) | (rd & 0x1F)
        self.emit_inst(inst)

    def sdiv(self, rd, rn, rm):
        """SDIV Xd, Xn, Xm"""
        inst = 0x9AC00C00 | ((rm & 0x1F) << 16) | ((rn & 0x1F) << 5) | (rd & 0x1F)
        self.emit_inst(inst)

    def ret(self, rn=30):
        """RET Xn (default LR = X30)"""
        inst = 0xD65F0000 | ((rn & 0x1F) << 5)
        self.emit_inst(inst)

    def svc(self, imm16=0):
        """SVC #imm16 (Linux ARM64 Syscall)"""
        inst = 0xD4000001 | ((imm16 & 0xFFFF) << 5)
        self.emit_inst(inst)

    def nop(self):
        """NOP"""
        self.emit_inst(0xD503201F)

class ARM64Emitter:
    def __init__(self):
        self.buf = ARM64Buffer()
        self.variables = {}
        self.stack_offset = 0
        self._string_patches = []

    def emit_program(self, program):
        # Entry point: X8 = sys_write, X0 = stdout(1)
        for node in program.body:
            if isinstance(node, PrintStmt):
                for val in node.values:
                    if isinstance(val, StringLit):
                        text = val.value + "\n"
                        off = self.buf.add_string(text)
                        # Load syscall 64 (sys_write) into X8
                        self.buf.movz(8, SYS_WRITE)
                        # X0 = 1 (stdout)
                        self.buf.movz(0, 1)
                        # X1 = address of string (placeholder, patched later)
                        patch_pos = self.buf.pos()
                        self.buf.movz(1, 0)
                        self.buf.movk(1, 0, shift=16)
                        self._string_patches.append((patch_pos, off))
                        # X2 = length
                        self.buf.movz(2, len(text))
                        # SVC #0
                        self.buf.svc(0)

        # sys_exit(0): X8 = 93, X0 = 0
        self.buf.movz(8, SYS_EXIT)
        self.buf.movz(0, 0)
        self.buf.svc(0)

    def build_elf(self):
        code = bytes(self.buf.code)
        data = bytes(self.buf.data)
        code_size = len(code)
        data_offset = CODE_OFFSET + code_size
        data_vaddr = ELF_BASE_ADDR + data_offset
        total_size = data_offset + len(data)

        # Patch strings into MOVZ + MOVK instructions
        for patch_pos, str_offset in self._string_patches:
            addr = data_vaddr + str_offset
            low16 = addr & 0xFFFF
            high16 = (addr >> 16) & 0xFFFF
            # Patch MOVZ X1, low16
            inst1 = 0xD2800000 | (low16 << 5) | 1
            struct.pack_into('<I', self.buf.code, patch_pos, inst1)
            # Patch MOVK X1, high16, LSL #16
            inst2 = 0xF2800000 | (1 << 21) | (high16 << 5) | 1
            struct.pack_into('<I', self.buf.code, patch_pos + 4, inst2)

        code = bytes(self.buf.code)

        # ELF64 Header for ARM64 (EM_AARCH64 = 0xB7 = 183)
        elf_header = struct.pack('<4sBBBBBxxxxxxx',
            b'\x7fELF', 2, 1, 1, 0, 0
        )
        elf_header += struct.pack('<HHIQQQIHHHHHH',
            2,              # ET_EXEC
            0xB7,           # EM_AARCH64 (183)
            1,              # EV_CURRENT
            CODE_VADDR,     # entry point
            ELF_HEADER_SIZE,
            0, 0,
            ELF_HEADER_SIZE, PHDR_SIZE, 1, 0, 0, 0
        )

        phdr = struct.pack('<IIQQQQQQ',
            1, 5, 0, ELF_BASE_ADDR, ELF_BASE_ADDR,
            total_size, total_size, 0x1000
        )

        return elf_header + phdr + code + data

def emit_arm64(program, output_path):
    """Emit pure standalone ELF64 ARM64 binary. Zero GCC."""
    emitter = ARM64Emitter()
    emitter.emit_program(program)
    binary = emitter.build_elf()
    with open(output_path, 'wb') as f:
        f.write(binary)
    import os
    os.chmod(output_path, 0o755)
    return len(binary)
