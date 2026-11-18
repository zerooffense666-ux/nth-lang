# Handoff Report - Tokenization/Parser Interaction for `macro`

## 1. Observation
- `src_nth/core/parser_stmt.nth:245`: `parse_decl_macro` function definition.
- `src_nth/core/parser_stmt.nth:253`: `cursor_match(c, TOK_LPAREN)` is called unconditionally.
- `src_nth/core/parser_expr.nth:37`: `cursor_match` simply returns 0 if the token type does not match, without triggering an error.
- `src_nth/core/parser_stmt.nth:254`: The logic `agar cursor_check(c, TOK_RPAREN) == 0:` tries to parse arguments even if `TOK_LPAREN` was not matched.

## 2. Logic Chain
- The parser expects a `TOK_LPAREN` after the macro name, but does not enforce its presence as mandatory for the definition.
- Because `cursor_match` returns 0 on failure, the parser proceeds to the argument parsing logic in `parse_decl_macro` even if `TOK_LPAREN` was not found.
- This leads to token consumption errors if `()` are missing or incorrectly placed, as the parser proceeds to look for `TOK_RPAREN` and `TOK_COLON` in the wrong position.
- The failure at `(` occurs because `cursor_match` failed, but the parser's subsequent logic was still trying to interpret the *following* tokens as arguments or `TOK_RPAREN`.

## 3. Caveats
- Need to verify if the language design *requires* `()` for all macros or if it should be optional. Assuming `()` should be optional if there are no arguments.

## 4. Conclusion
- `parse_decl_macro` in `src_nth/core/parser_stmt.nth` is incorrectly structured to handle optional arguments. It should only attempt to parse arguments if a `TOK_LPAREN` is successfully matched.

## 5. Verification Method
- **Code Inspection**: Review `src_nth/core/parser_stmt.nth` and update `parse_decl_macro` to:
  ```
  agar cursor_match(c, TOK_LPAREN) == 1:
      // parse parameters
      cursor_match(c, TOK_RPAREN)
  ```
- **Test**: Run a reproduction test case that uses `macro ADD() { ... }` and `macro ADD: { ... }` to ensure both are parsed correctly.
