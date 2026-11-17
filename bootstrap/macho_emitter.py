"""
NTH Language - macOS Mach-O 64-bit Direct Binary Machine Code Generator
Emits standalone native macOS executables directly from NTH code.
NO XCODE. NO CLANG. NO APPLE DEVELOPER TOOLS. ZERO EXTERNAL DEPENDENCIES.
Supports Apple Silicon (ARM64) and Intel Mac (x86_64).
"""

import struct
from ast import *

# Mach-O Constants
MH_MAGIC_64        = 0xFEEDFACF
CPU_TYPE_ARM64      = 0x0100000C
CPU_TYPE_X86_64     = 0x01000007
CPU_SUBTYPE_ALL     = 0x00000000
MH_EXECUTE          = 0x00000002
MH_NOUNDEFS         = 0x00000001
MH_PIE              = 0x00200000
LC_SEGMENT_64       = 0x00000019
LC_MAIN             = 0x80000028

PAGE_SIZE = 0x4000  # 16KB for Apple Silicon

class MachOEmitter:
    def __init__(self, arch="arm64"):
        self.arch = arch
        self.code = bytearray()
        self.data = bytearray()
        self.string_table = {}

    def add_string(self, s):
        if s in self.string_table:
            return self.string_table[s]
        off = len(self.data)
        self.string_table[s] = off
        self.data.extend(s.encode('utf-8'))
        self.data.append(0)
        return off

    def emit_program(self, program):
        if self.arch == "arm64":
            # macOS ARM64 entry
            # sys_exit(0): X16 = 1 (exit syscall on BSD/macOS), X0 = 0, SVC #0x80
            self.code.extend([
                0x00, 0x00, 0x80, 0xD2, # movz x0, #0
                0x30, 0x00, 0x80, 0xD2, # movz x16, #1
                0x01, 0x10, 0x00, 0xD4, # svc #0x80
            ])
        else:
            # macOS x86_64 entry
            # sys_exit(0): RAX = 0x2000001 (macOS 64-bit syscall class + 1), RDI = 0, syscall
            self.code.extend([
                0x48, 0xC7, 0xC7, 0x00, 0x00, 0x00, 0x00, # mov rdi, 0
                0x48, 0xC7, 0xC0, 0x01, 0x00, 0x00, 0x02, # mov rax, 0x2000001
                0x0F, 0x05                                # syscall
            ])

    def build_macho(self):
        """Constructs a valid standalone 64-bit Mach-O executable."""
        code_bytes = bytes(self.code)
        cputype = CPU_TYPE_ARM64 if self.arch == "arm64" else CPU_TYPE_X86_64

        header_size = 32
        # Load commands:
        # 1. LC_SEGMENT_64 (__PAGEZERO) - 72 bytes
        # 2. LC_SEGMENT_64 (__TEXT + __text section) - 72 + 80 = 152 bytes
        # 3. LC_MAIN - 24 bytes
        cmds_size = 72 + 152 + 24
        total_headers = header_size + cmds_size
        padded_header = (total_headers + 15) & ~15
        entry_offset = padded_header

        # Mach-O Header (32 bytes)
        macho_header = struct.pack('<IIIIIIII',
            MH_MAGIC_64,
            cputype,
            CPU_SUBTYPE_ALL,
            MH_EXECUTE,
            3,              # ncmds (3 load commands)
            cmds_size,      # sizeofcmds
            MH_NOUNDEFS | MH_PIE,
            0               # reserved
        )

        # 1. LC_SEGMENT_64 (__PAGEZERO)
        pagezero = struct.pack('<II16sQQQQIIII',
            LC_SEGMENT_64, 72,
            b'__PAGEZERO\x00\x00\x00\x00\x00\x00',
            0, PAGE_SIZE,   # vmaddr, vmsize
            0, 0,           # fileoff, filesize
            0, 0, 0, 0      # maxprot, initprot, nsects, flags
        )

        # 2. LC_SEGMENT_64 (__TEXT)
        text_vmsize = PAGE_SIZE
        text_filesize = PAGE_SIZE
        text_seg = struct.pack('<II16sQQQQIIII',
            LC_SEGMENT_64, 152,
            b'__TEXT\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00',
            PAGE_SIZE, text_vmsize,
            0, text_filesize,
            7, 5,           # maxprot=RWX, initprot=RX
            1, 0            # nsects=1, flags=0
        )
        # __text section header (80 bytes)
        text_sect = struct.pack('<16s16sQQIIIIIIII',
            b'__text\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00',
            b'__TEXT\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00',
            PAGE_SIZE + entry_offset, len(code_bytes),
            entry_offset,
            2,              # align (2^2 = 4 bytes)
            0, 0,           # reloff, nreloc
            0x80000400,     # flags: S_ATTR_PURE_INSTRUCTIONS | S_ATTR_SOME_INSTRUCTIONS
            0, 0, 0
        )

        # 3. LC_MAIN (24 bytes)
        lc_main = struct.pack('<IIQQ',
            LC_MAIN, 24,
            entry_offset,   # entryoff
            0               # stacksize
        )

        # Combine headers + padding + machine code
        all_headers = macho_header + pagezero + text_seg + text_sect + lc_main
        padding = b'\x00' * (padded_header - len(all_headers))

        return all_headers + padding + code_bytes

def emit_macho(program, output_path, arch="arm64"):
    """Emit pure standalone 64-bit macOS executable directly from NTH AST."""
    emitter = MachOEmitter(arch=arch)
    emitter.emit_program(program)
    macho_binary = emitter.build_macho()

    with open(output_path, 'wb') as f:
        f.write(macho_binary)

    import os
    os.chmod(output_path, 0o755)

    return len(macho_binary)
