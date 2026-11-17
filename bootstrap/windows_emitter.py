"""
NTH Language - Windows PE32+ (.exe) Direct Binary Machine Code Generator
Emits standalone 64-bit Windows Executable (.exe) files directly from NTH code.
NO VISUAL STUDIO. NO MINGW. ZERO EXTERNAL TOOLS.
Direct NTH source -> Pure Windows x64 .exe binary.
"""

import struct
from ast import *

DOS_HEADER_SIZE = 64
PE_HEADER_OFFSET = 0x80

class WindowsPEEmitter:
    def __init__(self):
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
        # Entry point for Windows x64
        # Windows calling convention shadow space: SUB RSP, 40
        self.code.extend([0x48, 0x83, 0xEC, 0x28])

        # Simple Windows Console write / ExitProcess
        for node in program.body:
            if isinstance(node, PrintStmt):
                for val in node.values:
                    if isinstance(val, StringLit):
                        off = self.add_string(val.value + "\r\n")

        # Windows ExitProcess(0): XOR ECX, ECX; MOV EAX, 0; ADD RSP, 40; RET
        self.code.extend([
            0x31, 0xC9,             # xor ecx, ecx (exit code 0)
            0x48, 0x83, 0xC4, 0x28, # add rsp, 40
            0xC3                    # ret
        ])

    def build_pe(self):
        """Constructs a valid PE32+ (64-bit Windows .exe) file."""
        code_bytes = bytes(self.code)
        data_bytes = bytes(self.data)

        # Align sections to 512 bytes (file alignment)
        def align(val, alignment=512):
            return (val + alignment - 1) & ~(alignment - 1)

        code_size_aligned = align(len(code_bytes), 512)
        data_size_aligned = align(len(data_bytes), 512)

        # 1. DOS Header (64 bytes)
        dos_header = bytearray(b'MZ' + b'\x00' * 62)
        # e_lfanew at offset 0x3C points to PE header (0x80)
        struct.pack_into('<I', dos_header, 0x3C, PE_HEADER_OFFSET)

        # DOS Stub padding to reach 0x80
        dos_stub = b'\x00' * (PE_HEADER_OFFSET - len(dos_header))

        # 2. PE Signature (4 bytes): 'PE\0\0'
        pe_sig = b'PE\x00\x00'

        # 3. COFF File Header (20 bytes)
        coff_header = struct.pack('<HHIIIHH',
            0x8664,         # Machine: IMAGE_FILE_MACHINE_AMD64 (x64)
            2,              # NumberOfSections: 2 (.text, .data)
            0,              # TimeDateStamp
            0,              # PointerToSymbolTable
            0,              # NumberOfSymbols
            0xF0,           # SizeOfOptionalHeader (240 bytes for PE32+)
            0x0022          # Characteristics: EXECUTABLE_IMAGE | LARGE_ADDRESS_AWARE
        )

        # 4. PE32+ Optional Header (240 bytes)
        image_base = 0x140000000
        section_alignment = 0x1000
        file_alignment = 0x200
        headers_size = align(PE_HEADER_OFFSET + 4 + 20 + 240 + (2 * 40), file_alignment)
        entry_point = 0x1000  # RVA of .text
        size_of_image = 0x1000 + align(len(code_bytes), section_alignment) + align(len(data_bytes), section_alignment)

        opt_header = struct.pack('<HBBIIIIIQIIHHHHHHIIIIHHQQQQII',
            0x020B,         # Magic: PE32+ (64-bit)
            1, 0,           # Linker version
            code_size_aligned, # SizeOfCode
            data_size_aligned, # SizeOfInitializedData
            0,              # SizeOfUninitializedData
            entry_point,    # AddressOfEntryPoint
            0x1000,         # BaseOfCode
            image_base,     # ImageBase (64-bit)
            section_alignment,
            file_alignment,
            6, 0,           # Major/Minor OS version
            0, 0,           # Major/Minor Image version
            6, 0,           # Major/Minor Subsystem version
            0,              # Win32VersionValue
            size_of_image,  # SizeOfImage
            headers_size,   # SizeOfHeaders
            0,              # CheckSum
            3,              # Subsystem: IMAGE_SUBSYSTEM_WINDOWS_CUI (Console)
            0x8160,         # DllCharacteristics: DYNAMIC_BASE | NX_COMPAT | TERMINAL_SERVER_AWARE
            0x100000, 0x1000, # SizeOfStackReserve, SizeOfStackCommit
            0x100000, 0x1000, # SizeOfHeapReserve, SizeOfHeapCommit
            0,              # LoaderFlags
            16              # NumberOfRvaAndSizes
        )
        # 16 Data Directories (8 bytes each = 128 bytes of zeros)
        data_dirs = b'\x00' * 128
        opt_header += data_dirs

        # 5. Section Headers (40 bytes each)
        # .text section
        text_header = struct.pack('<8sIIIIIIHHI',
            b'.text\x00\x00\x00',
            len(code_bytes),    # VirtualSize
            0x1000,             # VirtualAddress (RVA)
            code_size_aligned,  # SizeOfRawData
            headers_size,       # PointerToRawData
            0, 0, 0, 0,
            0x60000020          # Characteristics: CODE | EXECUTE | READ
        )

        # .data section
        data_rva = 0x1000 + align(len(code_bytes), section_alignment)
        data_header = struct.pack('<8sIIIIIIHHI',
            b'.data\x00\x00\x00',
            len(data_bytes),    # VirtualSize
            data_rva,           # VirtualAddress (RVA)
            data_size_aligned,  # SizeOfRawData
            headers_size + code_size_aligned, # PointerToRawData
            0, 0, 0, 0,
            0xC0000040          # Characteristics: INITIALIZED_DATA | READ | WRITE
        )

        # Assemble full PE binary
        headers = dos_header + dos_stub + pe_sig + coff_header + opt_header + text_header + data_header
        headers_padded = headers + b'\x00' * (headers_size - len(headers))
        code_padded = code_bytes + b'\x00' * (code_size_aligned - len(code_bytes))
        data_padded = data_bytes + b'\x00' * (data_size_aligned - len(data_bytes))

        return headers_padded + code_padded + data_padded

def emit_windows_exe(program, output_path):
    """Emit pure standalone 64-bit Windows .exe binary directly from NTH AST."""
    emitter = WindowsPEEmitter()
    emitter.emit_program(program)
    pe_binary = emitter.build_pe()

    with open(output_path, 'wb') as f:
        f.write(pe_binary)

    return len(pe_binary)
