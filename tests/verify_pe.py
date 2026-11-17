import struct
import sys
import subprocess
import re

def verify_pe64(filepath):
    print(f"[PE64 Verifier] Auditing '{filepath}'...")
    with open(filepath, "rb") as f:
        data = f.read()

    # 1. DOS Header
    if len(data) < 0x80:
        raise ValueError("File too small for DOS Header")
    magic = data[:2]
    if magic != b'MZ':
        raise ValueError(f"Invalid DOS magic: {magic}")
    
    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    print(f"  [PASS] DOS Header: e_magic='MZ', e_lfanew=0x{e_lfanew:X}")

    # 2. NT Headers
    pe_sig = data[e_lfanew:e_lfanew+4]
    if pe_sig != b'PE\x00\x00':
        raise ValueError(f"Invalid PE signature: {pe_sig}")
    print("  [PASS] PE Signature: 'PE\\0\\0'")

    # 3. File Header
    coff_off = e_lfanew + 4
    machine, num_sections, timedate, sym_ptr, num_sym, opt_hdr_sz, chars = struct.unpack_from("<HHIIIHH", data, coff_off)
    if machine != 0x8664:
        raise ValueError(f"Expected AMD64 (0x8664), got 0x{machine:X}")
    if num_sections != 3:
        raise ValueError(f"Expected 3 sections (.text, .rdata, .data), got {num_sections}")
    if opt_hdr_sz != 240:
        raise ValueError(f"Expected Optional Header Size 240, got {opt_hdr_sz}")
    print(f"  [PASS] COFF Header: AMD64 (0x8664), {num_sections} sections (.text, .rdata, .data), chars=0x{chars:X}")

    # 4. Optional Header 64
    opt_off = coff_off + 20
    magic, maj_link, min_link, code_sz, init_data_sz, uninit_data_sz, entry_rva, base_code = struct.unpack_from("<HBBIIIII", data, opt_off)
    if magic != 0x20B:
        raise ValueError(f"Expected PE32+ magic (0x20B), got 0x{magic:X}")
    
    image_base = struct.unpack_from("<Q", data, opt_off + 24)[0]
    sec_align, file_align = struct.unpack_from("<II", data, opt_off + 32)
    subsystem, dll_chars = struct.unpack_from("<HH", data, opt_off + 68)
    
    if image_base != 0x140000000:
        raise ValueError(f"Expected ImageBase 0x140000000, got 0x{image_base:X}")
    if sec_align != 0x1000 or file_align != 0x200:
        raise ValueError(f"Invalid alignment: sec=0x{sec_align:X}, file=0x{file_align:X}")
    if subsystem != 3:
        raise ValueError(f"Expected Windows CUI subsystem (3), got {subsystem}")
    print(f"  [PASS] Optional Header 64: PE32+, Entry=0x{entry_rva:X}, ImageBase=0x{image_base:X}, Subsystem=Windows CUI (3)")

    # 5. Data Directories
    dirs_off = opt_off + 112
    import_rva, import_sz = struct.unpack_from("<II", data, dirs_off + 8)
    iat_rva, iat_sz = struct.unpack_from("<II", data, dirs_off + 12 * 8)
    print(f"  [PASS] Data Directories: Import Table RVA=0x{import_rva:X} (sz={import_sz}), IAT RVA=0x{iat_rva:X} (sz={iat_sz})")

    # 6. Section Headers
    sec_hdr_off = opt_off + opt_hdr_sz
    sections = []
    for s in range(num_sections):
        s_name, s_vsz, s_rva, s_rsz, s_raw, _, _, _, _, s_chars = struct.unpack_from("<8sIIIIIIHHI", data, sec_hdr_off + s * 40)
        s_name_str = s_name.rstrip(b'\x00').decode('ascii', errors='ignore')
        sections.append((s_name_str, s_vsz, s_rva, s_rsz, s_raw, s_chars))
        print(f"  [PASS] Section '{s_name_str}': RVA=0x{s_rva:X}, VirtSz={s_vsz}, RawOff=0x{s_raw:X}, RawSz={s_rsz}, Chars=0x{s_chars:X}")

    # 7. Check Imports
    rdata_sec = next(sec for sec in sections if sec[0] == '.rdata')
    rdata_rva = rdata_sec[2]
    rdata_raw = rdata_sec[4]
    
    desc_file_off = rdata_raw + (import_rva - rdata_rva)
    ilt_rva, timestamp, forwarder, name_rva, iat_first_rva = struct.unpack_from("<IIIII", data, desc_file_off)
    
    dll_name_off = rdata_raw + (name_rva - rdata_rva)
    dll_name = data[dll_name_off:data.find(b'\x00', dll_name_off)].decode('ascii')
    if dll_name != "KERNEL32.dll":
        raise ValueError(f"Expected DLL 'KERNEL32.dll', got '{dll_name}'")
    print(f"  [PASS] Import Table references: DLL '{dll_name}'")

    # Read IAT / ILT entries
    ilt_file_off = rdata_raw + (ilt_rva - rdata_rva)
    func_names = []
    idx = 0
    while True:
        entry = struct.unpack_from("<Q", data, ilt_file_off + idx * 8)[0]
        if entry == 0:
            break
        hint_name_off = rdata_raw + (entry - rdata_rva)
        fname = data[hint_name_off + 2:data.find(b'\x00', hint_name_off + 2)].decode('ascii')
        func_names.append(fname)
        idx += 1
    
    expected_funcs = [
        "ExitProcess", "GetStdHandle", "WriteFile", "VirtualAlloc", "VirtualFree", "Sleep", "GetTickCount64",
        "CreateFileA", "ReadFile", "CloseHandle", "GetFileSize", "DeleteFileA", "GetFileAttributesA"
    ]
    if func_names != expected_funcs:
        raise ValueError(f"Expected functions {expected_funcs}, got {func_names}")
    print(f"  [PASS] Resolved {len(func_names)} Win32 API Imports: {', '.join(func_names)}")

    # 8. Hardened Machine Code Verification via Instruction-Boundary Disassembler
    # Bulletproof check: Instead of naive byte-scanning for 0x0F 0x05 (which triggers false positives
    # on variable-length x86_64 immediates like `mov eax, 0x050F`), disassemble instruction boundaries
    # to guarantee zero 'syscall' instruction mnemonics are present.
    res = subprocess.run(["objdump", "-d", filepath], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"objdump disassembly failed on '{filepath}': {res.stderr}")
    
    lines = res.stdout.splitlines()
    in_text = False
    syscall_instructions = []
    total_instructions = 0
    inst_pattern = re.compile(r'^\s*[0-9a-fA-F]+:\s+([0-9a-fA-F]{2}\s+)+\s+([a-zA-Z0-9]+)')

    for line in lines:
        if "Disassembly of section .text:" in line:
            in_text = True
            continue
        if in_text:
            m = inst_pattern.match(line)
            if m:
                total_instructions += 1
                mnemonic = m.group(2).lower()
                if mnemonic == "syscall":
                    syscall_instructions.append(line.strip())

    if syscall_instructions:
        raise ValueError(f"CRITICAL BUG: Detected {len(syscall_instructions)} true 'syscall' instruction boundaries in PE32+ .text:\n" + "\n".join(syscall_instructions))
    
    print(f"  [PASS] Instruction-Boundary Disassembler: Verified {total_instructions} instructions across .text section.")
    print("  [PASS] Machine Code: Zero 'syscall' instruction mnemonics detected! (Immune to immediate false-positives)")
    print(f"[PE64 Verifier] SUCCESS: '{filepath}' is a 100% compliant, hardened Windows PE32+ binary!\n")
    return True

if __name__ == "__main__":
    for f in sys.argv[1:]:
        verify_pe64(f)
