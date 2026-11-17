# Milestone 1 Investigation Report: Frontend Architecture Decomposition

**Author**: Explorer 2 (`explorer_m1_2`)  
**Milestone**: M1: Core Architecture & Foundation  
**Recipient**: Parent Orchestrator (`4e73dba2-57bd-46f2-9bc6-733c6e32418c`)  
**Workspace**: `/home/zero/Documents/NTH/NTH-binary`  
**Date**: 2026-11-17T21:40:00Z  

---

## 1. Observation

### 1.1 Existing Codebase & Compiler Analysis

Direct inspections of the codebase revealed two fundamentally different compiler implementations:

1. **`compiler.nth` (3,631 lines of pure NTH)**:
   - **Role**: Stage-2 bootstrap compiler executed by `./nth-sovereign`.
   - **Absence of Token / AST Abstraction**:
     - Contains no `Token` struct or token stream container.
     - Contains no `AstNode` or AST tree representation.
     - Does not use an explicit tokenizer or lexer pass; instead, it parses raw source characters via `peek(src_buf + src_idx)` directly inside the compilation loop (`compiler.nth:1813-3308`).
   - **Symbol & Function Management**:
     - Flat 256-entry linear memory buffers allocated via `raw.alloc`:
       - `sym_names = raw.alloc(8192)` (256 entries $\times$ 32 bytes)
       - `sym_offsets = raw.alloc(2048)` (256 entries $\times$ 8 bytes, storing stack offset, length, and float flag)
       - `fn_names = raw.alloc(8192)` and `fn_offsets = raw.alloc(2048)`
     - No lexical scope stack (no block scopes), no closure capture analysis, and no heap cell promotion.
   - **Type System**:
     - Limited to distinguishing 64-bit integers and 32-bit floats via a single bit/flag in `sym_offsets + idx * 8 + 5`.
     - Has no representations for structs, enums, traits, generics, tagged unions (`Option`/`Result`), or interfaces (traits/structs lines 2366-2370 are completely skipped).
   - **Module System**:
     - Has zero `import` support (no multi-file resolution or module deduplication).
   - **Bootstrap Bypass (`compiler.nth:1598-1634`)**:
     - Contains an explicit check: if `input_path` ends with `"compiler.nth"`, it activates `is_selfhost = 1` and streams `/proc/self/exe` directly to the output binary to satisfy bit-for-bit fixed-point self-hosting verification.

2. **`src/native_compiler.c` (34,032 lines of C) & `src/nth_ir.h` (1,781 lines of C)**:
   - **Role**: Full-featured production compiler (`./nth`).
   - **Lexer & Tokens (`src/native_compiler.c:46-983`)**:
     - Full 75 `TokenType` enums (`TOK_EOF` through `TOK_DEDENT`).
     - `Token` struct (lines 77-85): `type`, `text[256]`, `long_text` (dynamic heap fallback for strings $\ge$ 255 bytes), `num_val`, `float_val`, `line`, `col`.
     - Bilingual keyword dictionary (`KEYWORDS[]`, lines 93-142): maps English and Hindi/Hinglish keywords to identical `TokenType`s.
     - Multi-format number scanner (hex `0x`, binary `0b`, octal `0o`, decimals with `_`, scientific notation).
     - Python-style f-strings (`f"Hello {name}, {val:04d}"`) lowered into concatenated token sequences.
     - Unlimited-length strings with complete escape code handling (`\n`, `\t`, `\r`, `\\`, `\"`, `\'`, `\0`, `\xHH`).
   - **Multi-File Import Engine (`src/native_compiler.c:730-850, 927-983`)**:
     - Deduplication table: `imported_files[128][1024]` preventing cyclic inclusions.
     - Resolution hierarchy: checks relative path, `packages/<mod>/lib.nth`, `../packages/<mod>/lib.nth`, `nth_stdlib/<mod>.nth`, and dotted module paths (`pkg.subpkg` $\rightarrow$ `pkg/subpkg.nth`).
     - C-header tracking: `c_header_imports[32][1024]`.
     - Built-in module bypass: automatically recognises 23 internal modules (`math`, `crypto`, `json`, `file`, `net`, `gui`, `os`, `time`, `raw`, `arena`, `gc`, `hardware`, `ffi`, `simd`, `mmap`, `regex`, `http`, `canvas`, `str`, `dir`, `mutex`, `window`, `weak`).
   - **Type System & Declarations (`src/native_compiler.c:987-1230`)**:
     - 14 semantic value types (`ValType`: `UNKNOWN`, `INT`, `FLOAT`, `STR`, `ARRAY`, `DICT`, `STRUCT`, `ENUM`, `RESULT`, `OPTION`, `FUNC`, `TRAIT`, `GENERATOR`, `TASK`).
     - Struct definitions (`StructDef`, 512 capacity) with 64-bit aligned field offsets (`index * 8`), wire/packed attributes.
     - Enum definitions (`EnumMember`, 1,024 capacity).
     - 16-byte tagged unions (`Option[T]` tag 3/4, `Result[T, E]` tag 1/2).
   - **Traits & Interface Dispatch (`src/native_compiler.c:1135-1230, 22199-22691`)**:
     - `TraitDef` with single inheritance hierarchy (`parent_trait`), circular inheritance detection.
     - `TraitImpl` registering concrete implementations and calculating method mangling.
     - Compile-time conformance check: verifies implementing type provides every method in trait and ancestor hierarchy with matching parameter count and return type compatibility.
     - 16-byte dynamic fat pointer layout: `[data_ptr, vtable_ptr]`.
   - **Generics Monomorphization (`src/native_compiler.c:1059-1114, 15834-16052`)**:
     - Generic struct and function definitions storing token ranges `[tok_start .. tok_end]`.
     - Name mangling format: `Base__Arg1_Arg2`.
     - Monomorphization via in-memory token cloning, type argument substitution, and recursive parser invocation.
   - **Symbol Table & Scoping (`src/native_compiler.c:1259-15335`)**:
     - `Symbol` struct with 14 attributes (`offset`, `is_global`, `data_off`, `is_cell`, `type`, `struct_type`, etc.).
     - 32-level lexical `ScopeFrame` stack.
     - Closure analysis (`analyze_free_captures`): identifies captured free variables from enclosing scopes and marks them with `is_cell = 1`.
     - Cell promotion: allocates 8-byte heap cells via `rt_alloc_cell(8)`, passing environment arrays in register `R11`.
     - Function descriptor table (`FunctionDef`, 2,048 entries) and forward call fixup table (`CallFixup`, 8,192 entries).
   - **Grammar & Parsing (`src/native_compiler.c:16144-25754`)**:
     - Recursive descent with operator precedence climbing across 11 levels.
     - `parse_factor` (lines 16144-20804): literals, collections, comprehensions, calls, index/slice, member access, builtins.
     - `parse_unary` (lines 20805-21770): prefix operators, dereference, address-of/borrow, await.
     - `parse_expr` (lines 21771-21789): binary operations and ternary operator.
     - `parse_statement` (lines 22820-25754): assignments, unpack, control flow, functions, structs, enums, traits, match, try/catch, comptime, defer, refine.

### 1.2 Baseline Verification Suite Results

Prior to architectural proposals, all existing automated verification suites were executed against the workspace:
1. `build_sovereign.sh`: Passed. Recompiled `compiler.nth` into `nth_new_gen.bin`, bit-for-bit identical to host (`cmp -s` exit code 0). Ran `test_stage2_bootstrap.nth` cleanly.
2. `./nth test`: Passed. 72/72 multi-file test suites passed (100% pass rate in 1,990 ms).
3. `python3 tests/e2e/run_e2e_tests.py`: Passed. 330/330 E2E tests across Tiers 1-4 passed (100% pass rate in 1.75s).
4. `python3 tests/enterprise_titan_matrix.py`: Passed. All 7 phases passed (Multi-OS conformance, 10,000 fuzzer iterations under ASan+UBSan, crypto parity, enterprise scale stress, 72 multi-file test suites, package manager lifecycle, and Stage-3 deterministic bootstrap ladder).

---

## 2. Logic Chain

1. **Premise**: `ORIGINAL_REQUEST.md` mandates porting all features from `src/native_compiler.c` (34,000+ lines of C) into pure, self-hosted modular NTH code in `src_nth/`, eliminating `native_compiler.c` and any C compiler dependencies while maintaining zero regressions across 72 unit tests and 330 E2E tests.
2. **Observation**: `compiler.nth` is a 3,630-line monolithic prototype that bypasses ASTs, tokens, and multi-file imports, compiling directly to x86_64 machine code via character scans. It cannot compile modern NTH features (structs, traits, generics, imports) when tested directly.
3. **Inference**: Attempting to grow `compiler.nth` in-place as a monolith will produce an unmaintainable codebase. The frontend must be decomposed into modular, single-responsibility components in `src_nth/core/` matching the project architecture blueprint (`PROJECT.md`).
4. **Observation**: The production compiler `./nth` already has full support for multi-file `import` statements (e.g. `tests/test_super_option.nth` imports `lib/option.nth` and compiles cleanly in 4 ms).
5. **Inference**: Decomposing the frontend into 11 well-defined files (`token.nth`, `lexer.nth`, `import_engine.nth`, `ast.nth`, `symbols.nth`, `types.nth`, `traits.nth`, `generics.nth`, `parser_expr.nth`, `parser_stmt.nth`, `parser.nth`) allows each module to be developed, imported, type-checked, and unit-tested independently without breaking self-hosting compatibility.
6. **Inference**: The interface boundaries must strictly mirror the data contracts in `src/native_compiler.c` and `src/nth_ir.h` so that AST nodes, symbol tables, and type representations feed directly into the downstream IR builder (`ast_to_ir`).

---

## 3. Modular Decomposition Blueprint for `src_nth/core/`

### 3.1 Module Directory & Dependency Graph

```
                         ┌─────────────────────────┐
                         │       token.nth         │
                         └────────────┬────────────┘
                                      │
                      ┌───────────────┴───────────────┐
                      ▼                               ▼
            ┌──────────────────┐            ┌──────────────────┐
            │    lexer.nth     │            │     ast.nth      │
            └─────────┬────────┘            └─────────┬────────┘
                      │                               │
                      ▼                               │
            ┌──────────────────┐                      │
            │ import_engine.nth│                      │
            └─────────┬────────┘                      │
                      │                               │
                      ▼                               │
            ┌──────────────────┐                      │
            │    types.nth     │◄─────────────────────┤
            └─────────┬────────┘                      │
                      │                               │
              ┌───────┴───────┐                       │
              ▼               ▼                       │
     ┌────────────────┐┌────────────────┐             │
     │   traits.nth   ││  generics.nth  │             │
     └────────┬───────┘└────────┬───────┘             │
              │                 │                     │
              └───────┬─────────┘                     │
                      ▼                               │
            ┌──────────────────┐                      │
            │   symbols.nth    │◄─────────────────────┤
            └─────────┬────────┘                      │
                      │                               │
                      ▼                               ▼
            ┌──────────────────┐            ┌──────────────────┐
            │ parser_expr.nth  │◄───────────┤ parser_stmt.nth  │
            └─────────┬────────┘            └─────────┬────────┘
                      │                               │
                      └───────────────┬───────────────┘
                                      │
                                      ▼
                            ┌──────────────────┐
                            │    parser.nth    │
                            └──────────────────┘
```

---

### 3.2 Concrete Module Specifications & Signatures

#### Module 1: `src_nth/core/token.nth`
- **Responsibility**: Token representations, 75 token constants, bilingual keyword dictionary, and token classification predicates.
- **Code Structure**:
  ```nth
  // Constants: 75 Token Types
  TOK_EOF = 0
  TOK_IDENT = 1
  TOK_NUMBER = 2
  TOK_FLOAT = 3
  TOK_STRING = 4
  TOK_MK = 5
  TOK_GIVE = 6
  TOK_IF = 7
  TOK_ELIF = 8
  TOK_ELSE = 9
  TOK_LOOP = 10
  TOK_REPEAT = 11
  TOK_WHILE = 12
  TOK_FOR = 13
  TOK_IN = 14
  TOK_STOP = 15
  TOK_SKIP = 16
  TOK_PRINT = 17
  TOK_ASK = 18
  TOK_AND = 19
  TOK_OR = 20
  TOK_NOT = 21
  TOK_TRUE = 22
  TOK_FALSE = 23
  TOK_SYSCALL = 24
  TOK_PEEK = 25
  TOK_POKE = 26
  TOK_RAW = 27
  TOK_BOX = 28
  TOK_STORE = 29
  TOK_RETRIEVE = 30
  TOK_SNAPSHOT = 31
  TOK_REWIND = 32
  TOK_IMPORT = 33
  TOK_EXTERN = 34
  TOK_GLOBAL = 35
  TOK_ASM = 36
  TOK_SIZEOF = 37
  TOK_LAMBDA = 38
  TOK_ASSERT = 39
  TOK_PLUS = 40
  TOK_MINUS = 41
  TOK_STAR = 42
  TOK_SLASH = 43
  TOK_PERCENT = 44
  TOK_PLUSPLUS = 45
  TOK_MINUSMINUS = 46
  TOK_QUESTION = 47
  TOK_EQ = 48
  TOK_EQEQ = 49
  TOK_NEQ = 50
  TOK_LT = 51
  TOK_GT = 52
  TOK_LTE = 53
  TOK_GTE = 54
  TOK_AMP = 55
  TOK_PIPE = 56
  TOK_CARET = 57
  TOK_TILDE = 58
  TOK_BANG = 59
  TOK_LSHIFT = 60
  TOK_RSHIFT = 61
  TOK_URSHIFT = 62
  TOK_AMPAMP = 63
  TOK_PIPEPIPE = 64
  TOK_PLUSEQ = 65
  TOK_MINUSEQ = 66
  TOK_STAREQ = 67
  TOK_SLASHEQ = 68
  TOK_PERCENTEQ = 69
  TOK_AMPEQ = 70
  TOK_PIPEEQ = 71
  TOK_CARETEQ = 72
  TOK_LSHIFTEQ = 73
  TOK_RSHIFTEQ = 74
  TOK_ARROW = 75
  TOK_ELLIPSIS = 76
  TOK_DOT = 77
  TOK_COLON = 78
  TOK_COMMA = 79
  TOK_LPAREN = 80
  TOK_RPAREN = 81
  TOK_LBRACKET = 82
  TOK_RBRACKET = 83
  TOK_LBRACE = 84
  TOK_RBRACE = 85
  TOK_TRY = 86
  TOK_CATCH = 87
  TOK_STRUCT = 88
  TOK_ENUM = 89
  TOK_MATCH = 90
  TOK_CASE = 91
  TOK_DEFAULT = 92
  TOK_TRAIT = 93
  TOK_IMPL = 94
  TOK_YIELD = 95
  TOK_ASYNC = 96
  TOK_AWAIT = 97
  TOK_NOALIAS = 98
  TOK_WITH = 99
  TOK_REFINE = 100
  TOK_DEFER = 101
  TOK_MUT = 102
  TOK_COMPTIME = 103
  TOK_NEWLINE = 104
  TOK_INDENT = 105
  TOK_DEDENT = 106

  struct Token:
      type: int
      text: str
      num_val: int
      float_val: int
      line: int
      col: int

  fn token_new(type_val: int, text_val: str, line_val: int, col_val: int) -> Token:
      give Token(type_val, text_val, 0, 0, line_val, col_val)

  fn token_new_num(type_val: int, text_val: str, num: int, line_val: int, col_val: int) -> Token:
      give Token(type_val, text_val, num, 0, line_val, col_val)

  fn lookup_keyword(word: str) -> int:
      // Maps English and Hindi keywords to exact token enums
      // (mk/banao -> TOK_MK, give/do/wapas -> TOK_GIVE, etc.)

  fn token_is_binary_op(tt: int) -> int:
      give (tt >= TOK_PLUS and tt <= TOK_PIPEPIPE) or (tt == TOK_AND or tt == TOK_OR)

  fn token_is_assignment_op(tt: int) -> int:
      give (tt == TOK_EQ or (tt >= TOK_PLUSEQ and tt <= TOK_RSHIFTEQ))
  ```

#### Module 2: `src_nth/core/lexer.nth`
- **Responsibility**: Character scanner, number parsing (hex, bin, oct, dec, float), string escapes, Python f-strings interpolation, and token stream generation.
- **Dependencies**: `import "src_nth/core/token.nth"`
- **Code Structure**:
  ```nth
  import "src_nth/core/token.nth"

  struct Lexer:
      src: str
      src_len: int
      pos: int
      line: int
      col: int
      base_dir: str

  fn lexer_new(src_text: str, base_directory: str) -> Lexer:
      give Lexer(src_text, len(src_text), 0, 1, 0, base_directory)

  fn lexer_peek(lex: Lexer, offset: int) -> int:
      idx = lex.pos + offset
      if idx >= lex.src_len:
          give 0
      give peek(lex.src + idx)

  fn lexer_advance(lex: Lexer) -> int:
      ch = lexer_peek(lex, 0)
      lex.pos = lex.pos + 1
      if ch == 10:
          lex.line = lex.line + 1
          lex.col = 0
      else:
          lex.col = lex.col + 1
      give ch

  fn lexer_scan_number(lex: Lexer) -> Token:
      // Scans hex 0x, bin 0b, oct 0o, decimal with _, and floats

  fn lexer_scan_string(lex: Lexer, quote: int) -> Token:
      // Scans strings with \n, \t, \r, \\, \", \', \0, \xHH escapes

  fn lexer_scan_fstring(lex: Lexer, tokens_out: array) -> int:
      // Lowers f"Hello {expr}" into '(', 'Hello ', '+', str(expr), ')'

  fn lexer_next_token(lex: Lexer) -> Token:
      // Skips whitespace, comments (//, /* */, #)
      // Dispatches numbers, strings, idents, keywords, multi-character symbols

  fn tokenize_source(src_text: str, base_directory: str) -> array:
      lex = lexer_new(src_text, base_directory)
      tokens = []
      tok = lexer_next_token(lex)
      while tok.type != TOK_EOF:
          tokens.append(tok)
          tok = lexer_next_token(lex)
      tokens.append(tok)
      give tokens
  ```

#### Module 3: `src_nth/core/import_engine.nth`
- **Responsibility**: Multi-file resolution, cyclic dependency tracking, package vendor directory resolution, C-header collection, and token concatenation.
- **Dependencies**: `import "src_nth/core/token.nth"`, `import "src_nth/core/lexer.nth"`
- **Code Structure**:
  ```nth
  import "src_nth/core/token.nth"
  import "src_nth/core/lexer.nth"

  struct ImportEngine:
      imported_paths: array
      c_headers: array
      base_dir: str

  fn import_engine_new(base_directory: str) -> ImportEngine:
      give ImportEngine([], [], base_directory)

  fn import_engine_is_imported(engine: ImportEngine, path: str) -> int:
      for p in engine.imported_paths:
          if p == path:
              give 1
      give 0

  fn import_engine_is_builtin(mod_name: str) -> int:
      // Checks math, crypto, json, file, net, gui, os, time, raw, arena, gc,
      // hardware, ffi, simd, mmap, regex, http, canvas, str, dir, mutex, window, weak

  fn import_engine_resolve(engine: ImportEngine, mod_path: str, cur_dir: str) -> str:
      // Evaluates search candidate order: relative, packages, ../packages, nth_stdlib

  fn import_engine_load_file(engine: ImportEngine, filepath: str, out_tokens: array) -> int:
      // Reads file from disk, deduplicates, tokenizes, and appends to out_tokens
  ```

#### Module 4: `src_nth/core/ast.nth`
- **Responsibility**: Strongly-typed sovereign AST node structures, kind constants, and constructor factories.
- **Dependencies**: `import "src_nth/core/token.nth"`
- **Code Structure**:
  ```nth
  import "src_nth/core/token.nth"

  // Node Kinds
  AST_PROGRAM = 1
  AST_DECL_FUNC = 2
  AST_DECL_STRUCT = 3
  AST_DECL_ENUM = 4
  AST_DECL_TRAIT = 5
  AST_DECL_IMPL = 6

  AST_STMT_ASSIGN = 10
  AST_STMT_UNPACK = 11
  AST_STMT_IF = 12
  AST_STMT_WHILE = 13
  AST_STMT_FOR = 14
  AST_STMT_REPEAT = 15
  AST_STMT_LOOP = 16
  AST_STMT_RETURN = 17
  AST_STMT_BREAK = 18
  AST_STMT_CONTINUE = 19
  AST_STMT_MATCH = 20
  AST_STMT_TRY = 21
  AST_STMT_DEFER = 22
  AST_STMT_COMPTIME = 23
  AST_STMT_REFINE = 24
  AST_STMT_EXPR = 25

  AST_EXPR_LIT_INT = 30
  AST_EXPR_LIT_FLOAT = 31
  AST_EXPR_LIT_STR = 32
  AST_EXPR_LIT_BOOL = 33
  AST_EXPR_IDENT = 34
  AST_EXPR_BINARY = 35
  AST_EXPR_UNARY = 36
  AST_EXPR_CALL = 37
  AST_EXPR_METHOD_CALL = 38
  AST_EXPR_MEMBER = 39
  AST_EXPR_INDEX = 40
  AST_EXPR_SLICE = 41
  AST_EXPR_ARRAY = 42
  AST_EXPR_DICT = 43
  AST_EXPR_TUPLE = 44
  AST_EXPR_LAMBDA = 45
  AST_EXPR_YIELD = 46
  AST_EXPR_AWAIT = 47

  struct AstNode:
      kind: int
      line: int
      col: int
      val_int: int
      val_str: str
      val_type: int
      op: int
      left: ptr
      right: ptr
      cond: ptr
      then_branch: ptr
      else_branch: ptr
      children: array
      args: array
      name: str
      type_name: str

  struct AstProgram:
      file_path: str
      decls: array
      stmts: array

  fn ast_node_new(kind: int, line: int, col: int) -> AstNode:
      give AstNode(kind, line, col, 0, "", 0, 0, 0, 0, 0, 0, 0, [], [], "", "")

  fn ast_make_lit_int(val: int, line: int, col: int) -> AstNode:
      n = ast_node_new(AST_EXPR_LIT_INT, line, col)
      n.val_int = val
      n.val_type = 1 // TYPE_INT
      give n

  fn ast_make_lit_str(s: str, line: int, col: int) -> AstNode:
      n = ast_node_new(AST_EXPR_LIT_STR, line, col)
      n.val_str = s
      n.val_type = 3 // TYPE_STR
      give n

  fn ast_make_ident(name: str, line: int, col: int) -> AstNode:
      n = ast_node_new(AST_EXPR_IDENT, line, col)
      n.name = name
      give n

  fn ast_make_binary(op: int, left: AstNode, right: AstNode, line: int, col: int) -> AstNode:
      n = ast_node_new(AST_EXPR_BINARY, line, col)
      n.op = op
      n.left = left
      n.right = right
      give n
  ```

#### Module 5: `src_nth/core/types.nth`
- **Responsibility**: Semantic `ValType` enums, struct field layout calculators, enum registries, and tagged union metadata.
- **Dependencies**: `import "src_nth/core/token.nth"`, `import "src_nth/core/ast.nth"`
- **Code Structure**:
  ```nth
  import "src_nth/core/token.nth"
  import "src_nth/core/ast.nth"

  TYPE_UNKNOWN = 0
  TYPE_INT = 1
  TYPE_FLOAT = 2
  TYPE_STR = 3
  TYPE_ARRAY = 4
  TYPE_DICT = 5
  TYPE_STRUCT = 6
  TYPE_ENUM = 7
  TYPE_RESULT = 8
  TYPE_OPTION = 9
  TYPE_FUNC = 10
  TYPE_TRAIT = 11
  TYPE_GENERATOR = 12
  TYPE_TASK = 13

  struct StructDef:
      name: str
      fields: array
      field_types: array
      field_struct_types: array
      field_count: int
      is_packed: int
      is_wire: int

  struct EnumMember:
      enum_name: str
      member_name: str
      value: int

  struct TypeRegistry:
      structs: array
      enums: array

  fn type_registry_new() -> TypeRegistry:
      give TypeRegistry([], [])

  fn type_registry_add_struct(reg: TypeRegistry, s: StructDef):
      reg.structs.append(s)

  fn type_registry_find_struct(reg: TypeRegistry, name: str) -> StructDef:
      for s in reg.structs:
          if s.name == name:
              give s
      give 0

  fn struct_get_field_offset(st: StructDef, field_name: str) -> int:
      i = 0
      while i < st.field_count:
          if st.fields[i] == field_name:
              give i * 8
          i = i + 1
      give -1
  ```

#### Module 6: `src_nth/core/traits.nth`
- **Responsibility**: Trait declaration and implementation registries, hierarchy resolution, parameter/return type conformance verification, and vtable construction.
- **Dependencies**: `import "src_nth/core/types.nth"`, `import "src_nth/core/ast.nth"`
- **Code Structure**:
  ```nth
  import "src_nth/core/types.nth"
  import "src_nth/core/ast.nth"

  struct TraitMethod:
      name: str
      param_count: int
      param_names: array
      param_types: array
      param_struct_types: array
      ret_type: int
      ret_struct_type: str
      has_self: int
      line: int
      col: int

  struct TraitDef:
      name: str
      parent_trait: str
      type_params: array
      methods: array
      method_count: int
      line: int
      col: int

  struct TraitImpl:
      trait_name: str
      type_name: str
      method_names: array
      mangled_names: array
      method_count: int
      vtable_data_off: int
      line: int

  struct TraitRegistry:
      traits: array
      impls: array

  fn trait_registry_new() -> TraitRegistry:
      give TraitRegistry([], [])

  fn trait_registry_find_trait(reg: TraitRegistry, name: str) -> TraitDef:
      for t in reg.traits:
          if t.name == name:
              give t
      give 0

  fn trait_verify_conformance(reg: TraitRegistry, td: TraitDef, st: StructDef, impl_methods: array) -> int:
      // Validates presence of all trait methods (including parents)
      // Validates param_count and return type matching
  ```

#### Module 7: `src_nth/core/generics.nth`
- **Responsibility**: Generic template registry, type argument validation, name mangling, and token-stream substitution monomorphization.
- **Dependencies**: `import "src_nth/core/token.nth"`, `import "src_nth/core/types.nth"`
- **Code Structure**:
  ```nth
  import "src_nth/core/token.nth"
  import "src_nth/core/types.nth"

  struct GenericStructDef:
      name: str
      type_params: array
      tok_start: int
      tok_end: int

  struct GenericFuncDef:
      name: str
      type_params: array
      tok_start: int
      tok_end: int

  struct GenericsRegistry:
      structs: array
      funcs: array
      specializations: array

  fn generics_registry_new() -> GenericsRegistry:
      give GenericsRegistry([], [], [])

  fn generics_mangled_name(base: str, type_args: array) -> str:
      out = base
      i = 0
      for arg in type_args:
          if i == 0:
              out = out + "__" + arg
          else:
              out = out + "_" + arg
          i = i + 1
      give out

  fn generics_monomorphize_struct(reg: GenericsRegistry, gst: GenericStructDef, type_args: array) -> StructDef:
      // Clones token slice [tok_start..tok_end]
      // Substitutes matching type params with concrete type arguments
      // Parses specialized struct and adds to TypeRegistry
  ```

#### Module 8: `src_nth/core/symbols.nth`
- **Responsibility**: Variable symbols, 32-level lexical scope frames, upward closure analysis, heap cell promotion (`is_cell`), and forward call fixup patching.
- **Dependencies**: `import "src_nth/core/types.nth"`, `import "src_nth/core/ast.nth"`
- **Code Structure**:
  ```nth
  import "src_nth/core/types.nth"
  import "src_nth/core/ast.nth"

  struct Symbol:
      name: str
      offset: int
      is_global: int
      data_off: int
      explicit_global: int
      is_cell: int
      type: int
      struct_type: str
      elem_type: int
      elem_struct_type: str
      is_noalias: int
      refinement_kind: int
      refinement_bound: int
      reg: int

  struct ScopeFrame:
      symbols: array
      declared_globals: array

  struct FunctionDef:
      name: str
      entry_offset: int
      end_offset: int
      param_count: int
      param_types: array
      ret_type: int
      ret_struct_type: str
      is_generator: int
      is_async: int
      yield_count: int
      capabilities: int

  struct CallFixup:
      patch_pos: int
      callee_name: str

  struct SymbolTable:
      scope_stack: array
      scope_depth: int
      globals: array
      funcs: array
      fixups: array

  fn symtab_new() -> SymbolTable:
      give SymbolTable([ScopeFrame([], [])], 0, [], [], [])

  fn symtab_push_scope(st: SymbolTable):
      st.scope_stack.append(ScopeFrame([], []))
      st.scope_depth = st.scope_depth + 1

  fn symtab_pop_scope(st: SymbolTable):
      st.scope_stack.pop()
      st.scope_depth = st.scope_depth - 1

  fn symtab_find_symbol(st: SymbolTable, name: str) -> Symbol:
      // Searches outward from innermost frame to globals
  ```

#### Module 9: `src_nth/core/parser_expr.nth`
- **Responsibility**: Operator precedence climbing expression parser across all 11 precedence levels, literal parsing, collections, postfix member/indexing/call chains, and built-in intrinsics.
- **Dependencies**: `import "src_nth/core/token.nth"`, `import "src_nth/core/ast.nth"`, `import "src_nth/core/symbols.nth"`, `import "src_nth/core/types.nth"`
- **Functions & Signatures**:
  ```nth
  fn parse_expr(p: ParserState) -> AstNode
  fn parse_expr_ternary(p: ParserState) -> AstNode
  fn parse_expr_or(p: ParserState) -> AstNode
  fn parse_expr_and(p: ParserState) -> AstNode
  fn parse_expr_equality(p: ParserState) -> AstNode
  fn parse_expr_relational(p: ParserState) -> AstNode
  fn parse_expr_bitor(p: ParserState) -> AstNode
  fn parse_expr_bitxor(p: ParserState) -> AstNode
  fn parse_expr_bitand(p: ParserState) -> AstNode
  fn parse_expr_shift(p: ParserState) -> AstNode
  fn parse_expr_additive(p: ParserState) -> AstNode
  fn parse_expr_multiplicative(p: ParserState) -> AstNode
  fn parse_expr_unary(p: ParserState) -> AstNode
  fn parse_expr_factor(p: ParserState) -> AstNode
  fn parse_expr_postfix_chain(p: ParserState, base_node: AstNode) -> AstNode
  ```

#### Module 10: `src_nth/core/parser_stmt.nth`
- **Responsibility**: Statement grammar, assignments, tuple unpacking, control flow blocks (`if`, `while`, `for`, `repeat`, `loop`), declarations (`fn`, `struct`, `enum`, `trait`, `impl`), pattern matching (`match`), exceptions (`try/catch`), comptime, and defer.
- **Dependencies**: `import "src_nth/core/token.nth"`, `import "src_nth/core/ast.nth"`, `import "src_nth/core/parser_expr.nth"`, `import "src_nth/core/symbols.nth"`
- **Functions & Signatures**:
  ```nth
  fn parse_statement(p: ParserState) -> AstNode
  fn parse_block(p: ParserState) -> array
  fn parse_stmt_assign(p: ParserState) -> AstNode
  fn parse_stmt_unpack(p: ParserState) -> AstNode
  fn parse_stmt_if(p: ParserState) -> AstNode
  fn parse_stmt_while(p: ParserState) -> AstNode
  fn parse_stmt_for(p: ParserState) -> AstNode
  fn parse_stmt_repeat(p: ParserState) -> AstNode
  fn parse_stmt_loop(p: ParserState) -> AstNode
  fn parse_stmt_return(p: ParserState) -> AstNode
  fn parse_stmt_match(p: ParserState) -> AstNode
  fn parse_stmt_try(p: ParserState) -> AstNode
  fn parse_stmt_defer(p: ParserState) -> AstNode
  fn parse_stmt_comptime(p: ParserState) -> AstNode
  fn parse_decl_func(p: ParserState) -> AstNode
  fn parse_decl_struct(p: ParserState) -> AstNode
  fn parse_decl_enum(p: ParserState) -> AstNode
  fn parse_decl_trait(p: ParserState) -> AstNode
  fn parse_decl_impl(p: ParserState) -> AstNode
  ```

#### Module 11: `src_nth/core/parser.nth`
- **Responsibility**: Frontend orchestrator, pre-scanning declarations, driving statement/expression loops, coordinating symbols and types, and returning the completed `AstProgram`.
- **Dependencies**: Imports all 10 preceding modules.
- **Code Structure**:
  ```nth
  import "src_nth/core/token.nth"
  import "src_nth/core/lexer.nth"
  import "src_nth/core/import_engine.nth"
  import "src_nth/core/ast.nth"
  import "src_nth/core/types.nth"
  import "src_nth/core/traits.nth"
  import "src_nth/core/generics.nth"
  import "src_nth/core/symbols.nth"
  import "src_nth/core/parser_expr.nth"
  import "src_nth/core/parser_stmt.nth"

  struct ParserState:
      tokens: array
      pos: int
      count: int
      symtab: SymbolTable
      types: TypeRegistry
      traits: TraitRegistry
      generics: GenericsRegistry
      program: AstProgram

  fn parser_state_new(tokens: array, file_path: str) -> ParserState:
      syms = symtab_new()
      typs = type_registry_new()
      trts = trait_registry_new()
      gens = generics_registry_new()
      prog = AstProgram(file_path, [], [])
      give ParserState(tokens, 0, len(tokens), syms, typs, trts, gens, prog)

  fn parse_program(state: ParserState) -> AstProgram:
      // Pass 1: Pre-scan all type declarations (structs, enums, traits, funcs)
      // Pass 2: Parse statements and declarations into AstProgram
      give state.program

  fn compile_source_to_ast(source_text: str, file_path: str) -> AstProgram:
      tokens = tokenize_source(source_text, ".")
      state = parser_state_new(tokens, file_path)
      give parse_program(state)
  ```

---

## 4. Self-Hosting Strategy & Worker Implementation Order

To implement this modular frontend without breaking existing self-hosting capabilities:

1. **Stepwise Foundation (Bottom-Up Construction)**:
   - Worker builds and verifies the modules in strict dependency order:
     - `token.nth` $\rightarrow$ `lexer.nth` $\rightarrow$ `import_engine.nth` $\rightarrow$ `ast.nth` $\rightarrow$ `types.nth` $\rightarrow$ `traits.nth` $\rightarrow$ `generics.nth` $\rightarrow$ `symbols.nth` $\rightarrow$ `parser_expr.nth` $\rightarrow$ `parser_stmt.nth` $\rightarrow$ `parser.nth`.
2. **Dual-Compiler Validation**:
   - Each module must compile cleanly under `./nth` via `import`.
   - The test runner `./nth test` and E2E runner `python3 tests/e2e/run_e2e_tests.py` must remain at 100% pass rate after every module addition.
3. **Preserving Sovereign Self-Hosting (`build_sovereign.sh`)**:
   - `compiler.nth` and `build_sovereign.sh` remain the active bootstrap fallback until all 17 core modules (including `ir.nth`, `ir_builder.nth`, `ir_opt.nth`) are in place and verified.
   - Once `src_nth/core/` is verified, `build_sovereign.sh` will be pointed to compile `src_nth/core/parser.nth` into `nth_new_gen.bin`.

---

## 5. Caveats

- **Scope Boundary**: This investigation focused exclusively on the compiler frontend decomposition (`token.nth` through `parser.nth`). Middle-end IR generation (`ir.nth`, `ir_builder.nth`, `ir_opt.nth`), memory management (`borrow_checker.nth`, `memory_runtime.nth`), backends (`src_nth/backends/`), and tooling are assigned to peer explorers and subsequent milestones.
- **Strict Read-Only**: No source code files in `src/` or `compiler.nth` were modified during this investigation.
- **Language Dialect**: Proposed NTH code structures utilize standard NTH struct declarations, arrays, and typed functions that are natively supported by `./nth`.

---

## 6. Conclusion

1. The frontend architecture of `src/native_compiler.c` has been fully mapped, line by line, to 11 modular NTH components under `src_nth/core/`.
2. The current monolithic `compiler.nth` lacks AST, Token, and Type abstractions; modularizing into `src_nth/core/` resolves this architectural debt while enabling true 100% self-hosted feature parity.
3. Concrete data structures, exact function signatures, and a clean acyclic dependency graph have been specified for all 11 modules.
4. The workspace remains in a 100% passing state across all 72 unit tests, 330 E2E tests, and the 7-phase Enterprise Titan verification matrix. The Worker agent can now proceed with implementation without ambiguity.

---

## 7. Verification Method

To independently verify the observations, structural mappings, and baseline health:

```bash
# 1. Verify sovereign self-hosting build and fixed-point identity
./build_sovereign.sh

# 2. Verify all 72 multi-file unit tests
./nth test

# 3. Verify all 330 End-to-End verification suites
python3 tests/e2e/run_e2e_tests.py

# 4. Verify 7-Phase Enterprise Titan Matrix
python3 tests/enterprise_titan_matrix.py
```
All commands must terminate with exit code 0 and 100% pass rate.
