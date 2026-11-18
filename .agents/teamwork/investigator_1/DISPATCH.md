## 2026-11-18T04:18:14Z
Perform a deep dive investigation into the Tokenization and Parser interaction for the `macro` declaration.
The issue is a suspected token mismatch or consumption issue at runtime in `parse_decl_macro` when handling the macro name or argument list.

Task:
1. Examine `src_nth/core/lexer.nth` and `src_nth/core/parser.nth` for token consumption logic.
2. Investigate why `macro ADD()` fails at the `(` token.
3. Propose a precise fix for the parser/lexer interaction.
