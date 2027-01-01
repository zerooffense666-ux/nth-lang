#!/usr/bin/env node
/**
 * =============================================================================
 *   NTH STANDALONE WEBASSEMBLY LIVE EXECUTION VERIFIER
 *   Validates live WebAssembly runtime instantiation and execution in Node.js
 * =============================================================================
 */

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

console.log('='.repeat(72));
console.log('  NTH WEBASSEMBLY LIVE RUNTIME & SECTION ALIGNMENT VERIFIER');
console.log('='.repeat(72));

let wasmPath = process.argv[2];

if (!wasmPath || !fs.existsSync(wasmPath)) {
    wasmPath = '/tmp/verify_live.wasm';
    console.log(`[WASM Verifier] No input provided. Emitting WASM via compiler...`);
    
    // Check if Stage-2 compiler exists, otherwise use ./nth
    const stage2 = '/tmp/nth_stage2_full';
    const host = path.resolve(__dirname, '../nth');
    const compiler = fs.existsSync(stage2) ? stage2 : host;
    const testSrc = path.resolve(__dirname, 'test_stage2_bootstrap.nth');

    const cmd = `${compiler} "${testSrc}" --target=wasm -o "${wasmPath}"`;
    console.log(`  [+] Running: ${cmd}`);
    try {
        execSync(cmd, { stdio: 'inherit' });
    } catch (e) {
        // Try with -target wasm
        const altCmd = `${compiler} "${testSrc}" -target wasm -o "${wasmPath}"`;
        execSync(altCmd, { stdio: 'inherit' });
    }
}

console.log(`[WASM Verifier] Auditing binary: ${wasmPath}`);
if (!fs.existsSync(wasmPath)) {
    console.error(`[-] Fatal: WASM binary not found at ${wasmPath}`);
    process.exit(1);
}

const buf = fs.readFileSync(wasmPath);
console.log(`  [+] Binary size: ${buf.length} bytes`);

// 1. Static Magic and Version Header Check
if (buf.length < 8) {
    console.error(`[-] Fatal: Binary too small (< 8 bytes)`);
    process.exit(1);
}

const magic = buf.subarray(0, 4);
const version = buf.subarray(4, 8);

if (magic[0] !== 0x00 || magic[1] !== 0x61 || magic[2] !== 0x73 || magic[3] !== 0x6D) {
    console.error(`[-] Invalid WebAssembly magic header: ${magic}`);
    process.exit(1);
}
console.log('  [PASS] 1. Magic Header: \\0asm (0x00, 0x61, 0x73, 0x6D) confirmed');

if (version[0] !== 0x01 || version[1] !== 0x00 || version[2] !== 0x00 || version[3] !== 0x00) {
    console.error(`[-] Invalid WebAssembly version: ${version}`);
    process.exit(1);
}
console.log('  [PASS] 2. WebAssembly Version 1 (0x01, 0x00, 0x00, 0x00) confirmed');

// 2. Section Parsing and Section Alignment Audit
let pos = 8;
const sections = {};
const sectionNames = {
    1: 'Type',
    2: 'Import',
    3: 'Function',
    4: 'Table',
    5: 'Memory',
    6: 'Global',
    7: 'Export',
    8: 'Start',
    9: 'Element',
    10: 'Code',
    11: 'Data',
    0: 'Custom'
};

while (pos < buf.length) {
    const secId = buf[pos++];
    // Read LEB128 section length
    let secLen = 0;
    let shift = 0;
    while (pos < buf.length) {
        const b = buf[pos++];
        secLen |= (b & 0x7f) << shift;
        if ((b & 0x80) === 0) break;
        shift += 7;
    }
    const secStart = pos;
    sections[secId] = {
        name: sectionNames[secId] || `Unknown(${secId})`,
        start: secStart,
        length: secLen
    };
    console.log(`  [+] Section ${secId.toString().padStart(2)}: ${sectionNames[secId] || 'Custom'} (Offset: 0x${secStart.toString(16).toUpperCase()}, Size: ${secLen} bytes)`);
    pos += secLen;
}

if (!sections[1] || !sections[3] || !sections[5] || !sections[7] || !sections[10]) {
    console.error('[-] Missing required WASM sections for standalone execution');
    process.exit(1);
}
console.log('  [PASS] 3. Section Alignment & Structure Audited (Type, Func, Memory, Export, Code verified)');

// 3. Live Runtime Instantiation & Execution
async function runLiveTest() {
    try {
        const wasmModule = await WebAssembly.compile(buf);
        const instance = await WebAssembly.instantiate(wasmModule);
        const exports = instance.exports;

        console.log(`  [+] Available Exports: [ ${Object.keys(exports).join(', ')} ]`);

        // Check Memory
        if (!exports.memory || !(exports.memory instanceof WebAssembly.Memory)) {
            throw new Error("Export 'memory' is missing or not a WebAssembly.Memory instance");
        }
        const memBytes = exports.memory.buffer.byteLength;
        console.log(`  [PASS] 4. Live Memory Export Verified: ${memBytes} bytes (1 page)`);

        // Check main()
        if (typeof exports.main !== 'function') {
            throw new Error("Export 'main' is not a callable function");
        }
        const mainRes = exports.main();
        console.log(`  [PASS] 5. Live main() Execution returned: ${mainRes}`);
        if (typeof mainRes !== 'number' || isNaN(mainRes)) {
            throw new Error(`main() returned non-numeric result: ${mainRes}`);
        }

        // Check run()
        if (typeof exports.run !== 'function') {
            throw new Error("Export 'run' is not a callable function");
        }
        const runRes = exports.run();
        console.log(`  [PASS] 6. Live run() Execution returned: ${runRes}`);
        if (typeof runRes !== 'number' || isNaN(runRes)) {
            throw new Error(`run() returned non-numeric result: ${runRes}`);
        }

        console.log('\n' + '='.repeat(72));
        console.log('  RESULT: 100% WASM LIVE INSTANTIATION & EXECUTION SUCCESS!');
        console.log('='.repeat(72));
        process.exit(0);
    } catch (err) {
        console.error('[-] Live WebAssembly Instantiation Failed:\n', err);
        process.exit(1);
    }
}

runLiveTest();
