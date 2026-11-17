"""
NTH Language - Parser
Reads tokens from lexer and builds AST (Abstract Syntax Tree).
Handles NTH's ultra-casual indentation-based syntax.
"""

from lexer import *
from ast import *

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.in_app = False

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token(TK_EOF, None)

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def expect(self, type, value=None):
        tok = self.peek()
        if tok.type != type or (value is not None and tok.value != value):
            raise SyntaxError(f"[NTH] Line {tok.line}: Expected {type}({value}), got {tok.type}({tok.value})")
        return self.advance()

    def match(self, type, value=None):
        tok = self.peek()
        if tok.type == type and (value is None or tok.value == value):
            return self.advance()
        return None

    def skip_newlines(self):
        while self.peek().type == TK_NEWLINE:
            self.advance()

    # =====================================================================
    # PROGRAM
    # =====================================================================
    def parse(self):
        body = []
        self.skip_newlines()
        while self.peek().type != TK_EOF:
            stmt = self.parse_top_level()
            if stmt:
                body.append(stmt)
            self.skip_newlines()
        return Program(body)

    def parse_top_level(self):
        """Parse a top-level statement (function def, app def, or statement)."""
        tok = self.peek()

        if tok.type == TK_KEYWORD and tok.value == "mk":
            return self.parse_func_def()
        if tok.type == TK_KEYWORD and tok.value == "box":
            return self.parse_box_def()
        if tok.type == TK_KEYWORD and tok.value == "on":
            return self.parse_on_event()

        # App definition: name: UI and script
        if tok.type == TK_NAME and self.lookahead_is(TK_COLON):
            return self.parse_app_def()

        return self.parse_statement()

    def lookahead_is(self, type, offset=1):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx].type == type
        return False

    # =====================================================================
    # FUNCTION DEFINITION: mk name(params):
    # =====================================================================
    def parse_func_def(self):
        self.expect(TK_KEYWORD, "mk")
        name = self.expect(TK_NAME).value
        self.expect(TK_LPAREN)
        params = []
        while self.peek().type != TK_RPAREN:
            params.append(self.expect(TK_NAME).value)
            self.match(TK_COMMA)
        self.expect(TK_RPAREN)
        self.match(TK_COLON)
        body = self.parse_block()
        return FuncDef(name, params, body)

    # =====================================================================
    # BOX DEFINITION: box Name:
    # =====================================================================
    def parse_box_def(self):
        self.expect(TK_KEYWORD, "box")
        name = self.expect(TK_NAME).value
        self.match(TK_COLON)
        self.skip_newlines()
        self.expect(TK_INDENT)
        fields = []
        while self.peek().type != TK_DEDENT and self.peek().type != TK_EOF:
            self.skip_newlines()
            if self.peek().type == TK_DEDENT:
                break
            fields.append(self.expect(TK_NAME).value)
            self.skip_newlines()
        if self.peek().type == TK_DEDENT:
            self.advance()
        return BoxDef(name, fields)

    # =====================================================================
    # APP DEFINITION: calculator: UI and script
    # =====================================================================
    def parse_app_def(self):
        name = self.expect(TK_NAME).value
        self.expect(TK_COLON)

        # Parse mode: UI / script / UI and script
        mode = ""
        while self.peek().type != TK_NEWLINE and self.peek().type != TK_EOF:
            mode += self.advance().value if isinstance(self.peek().value, str) else str(self.advance().value)
            mode += " "
        mode = mode.strip()
        if not mode:
            mode = "UI and script"

        prev_app = self.in_app
        self.in_app = True
        body = self.parse_block()
        self.in_app = prev_app
        return AppDef(name, mode, body)

    # =====================================================================
    # ON EVENT: on launch:
    # =====================================================================
    def parse_on_event(self):
        self.expect(TK_KEYWORD, "on")
        event = self.expect(TK_NAME).value
        self.match(TK_COLON)
        body = self.parse_block()
        return OnEvent(event, body)

    # =====================================================================
    # BLOCK (Indented body)
    # =====================================================================
    def parse_block(self):
        stmts = []
        self.skip_newlines()
        if self.peek().type != TK_INDENT:
            # Single-line block
            stmt = self.parse_statement()
            if stmt:
                stmts.append(stmt)
            return stmts

        self.expect(TK_INDENT)
        while self.peek().type != TK_DEDENT and self.peek().type != TK_EOF:
            self.skip_newlines()
            if self.peek().type == TK_DEDENT:
                break
            stmt = self.parse_statement()
            if stmt:
                stmts.append(stmt)
            self.skip_newlines()
        if self.peek().type == TK_DEDENT:
            self.advance()
        return stmts

    # =====================================================================
    # STATEMENT
    # =====================================================================
    def parse_statement(self):
        tok = self.peek()

        # Keywords
        if tok.type == TK_KEYWORD:
            if tok.value == "mk":
                return self.parse_func_def()
            if tok.value in ("give", "out", "return"):
                return self.parse_give()
            if tok.value == "if":
                return self.parse_if()
            if tok.value in ("loop", "repeat"):
                return self.parse_loop()
            if tok.value == "while":
                return self.parse_while()
            if tok.value == "match":
                return self.parse_match()
            if tok.value == "print":
                return self.parse_print()
            if tok.value in ("stop", "break"):
                self.advance()
                return StopStmt()
            if tok.value in ("skip", "continue"):
                self.advance()
                return SkipStmt()
            if tok.value == "show":
                self.advance()
                return ShowStmt(self.parse_expr())
            if tok.value == "spawn":
                return self.parse_spawn()
            if tok.value == "store":
                return self.parse_store()
            if tok.value == "syscall":
                return self.parse_syscall()
            if tok.value == "asm":
                return self.parse_asm()
            if tok.value == "poke":
                return self.parse_poke()
            if tok.value == "screen" and not (self.lookahead_is(TK_EQ) or self.lookahead_is(TK_DOT)):
                return self.parse_screen()
            if tok.value == "canvas" and not (self.lookahead_is(TK_EQ) or self.lookahead_is(TK_DOT)):
                return self.parse_canvas()
            if tok.value == "tensor" and not (self.lookahead_is(TK_EQ) or self.lookahead_is(TK_DOT)):
                return self.parse_tensor()

        # Operator buttons in app context: + = a + b
        if tok.type in (TK_PLUS, TK_MINUS, TK_STAR, TK_SLASH):
            return self.parse_button_def()

        # Assignment, method call, or expression
        if tok.type == TK_NAME or (tok.type == TK_KEYWORD and (self.lookahead_is(TK_DOT) or self.lookahead_is(TK_EQ))):
            return self.parse_name_stmt()

        # Fallback: expression statement
        expr = self.parse_expr()
        return expr

    # =====================================================================
    # GIVE / RETURN
    # =====================================================================
    def parse_give(self):
        self.advance()  # skip give/out/return
        val = self.parse_expr()
        return GiveStmt(val)

    # =====================================================================
    # IF / ELIF / ELSE
    # =====================================================================
    def parse_if(self):
        self.expect(TK_KEYWORD, "if")
        cond = self.parse_expr()
        self.match(TK_COLON)
        body = self.parse_block()

        elifs = []
        self.skip_newlines()
        while self.peek().type == TK_KEYWORD and self.peek().value == "elif":
            self.advance()
            elif_cond = self.parse_expr()
            self.match(TK_COLON)
            elif_body = self.parse_block()
            elifs.append((elif_cond, elif_body))
            self.skip_newlines()

        else_body = []
        self.skip_newlines()
        if self.peek().type == TK_KEYWORD and self.peek().value == "else":
            self.advance()
            self.match(TK_COLON)
            else_body = self.parse_block()

        return IfStmt(cond, body, elifs, else_body)

    # =====================================================================
    # LOOP / REPEAT
    # =====================================================================
    def parse_loop(self):
        self.advance()  # skip loop/repeat
        count = None
        if self.peek().type in (TK_NUMBER, TK_NAME):
            count = self.parse_expr()
        self.match(TK_COLON)
        body = self.parse_block()
        return LoopStmt(count, body)

    # =====================================================================
    # WHILE
    # =====================================================================
    def parse_while(self):
        self.expect(TK_KEYWORD, "while")
        cond = self.parse_expr()
        self.match(TK_COLON)
        body = self.parse_block()
        return WhileStmt(cond, body)

    # =====================================================================
    # MATCH
    # =====================================================================
    def parse_match(self):
        self.expect(TK_KEYWORD, "match")
        expr = self.parse_expr()
        self.match(TK_COLON)
        self.skip_newlines()

        cases = []
        default = []

        self.expect(TK_INDENT)
        while self.peek().type != TK_DEDENT and self.peek().type != TK_EOF:
            self.skip_newlines()
            if self.peek().type == TK_DEDENT:
                break
            if self.peek().type == TK_KEYWORD and self.peek().value == "else":
                self.advance()
                self.match(TK_COLON)
                default = self.parse_block()
            else:
                pattern = self.parse_expr()
                self.expect(TK_COLON)
                body = self.parse_block()
                cases.append((pattern, body))
            self.skip_newlines()
        if self.peek().type == TK_DEDENT:
            self.advance()

        return MatchStmt(expr, cases, default)

    # =====================================================================
    # PRINT
    # =====================================================================
    def parse_print(self):
        self.expect(TK_KEYWORD, "print")
        values = []
        # Support both print("x") and print "x"
        if self.match(TK_LPAREN):
            while self.peek().type != TK_RPAREN and self.peek().type != TK_EOF:
                values.append(self.parse_expr())
                self.match(TK_COMMA)
            self.expect(TK_RPAREN)
        else:
            values.append(self.parse_expr())
        return PrintStmt(values)

    # =====================================================================
    # SYSCALL
    # =====================================================================
    def parse_syscall(self):
        self.expect(TK_KEYWORD, "syscall")
        self.expect(TK_LPAREN)
        args = []
        while self.peek().type != TK_RPAREN and self.peek().type != TK_EOF:
            args.append(self.parse_expr())
            self.match(TK_COMMA)
        self.expect(TK_RPAREN)
        return SyscallExpr(args)

    # =====================================================================
    # ASM
    # =====================================================================
    def parse_asm(self):
        self.expect(TK_KEYWORD, "asm")
        self.expect(TK_LPAREN)
        code = self.expect(TK_STRING).value
        self.expect(TK_RPAREN)
        return AsmInline(code)

    # =====================================================================
    # POKE
    # =====================================================================
    def parse_poke(self):
        self.expect(TK_KEYWORD, "poke")
        self.expect(TK_LPAREN)
        addr = self.parse_expr()
        self.expect(TK_COMMA)
        val = self.parse_expr()
        self.expect(TK_RPAREN)
        return PokeStmt(addr, val)

    # =====================================================================
    # SPAWN
    # =====================================================================
    def parse_spawn(self):
        self.expect(TK_KEYWORD, "spawn")
        call = self.parse_expr()
        return SpawnStmt(call)

    # =====================================================================
    # STORE
    # =====================================================================
    def parse_store(self):
        self.expect(TK_KEYWORD, "store")
        self.expect(TK_LPAREN)
        key = self.parse_expr()
        self.expect(TK_COMMA)
        val = self.parse_expr()
        self.expect(TK_RPAREN)
        return StoreStmt(key, val)

    # =====================================================================
    # TENSOR
    # =====================================================================
    def parse_tensor(self):
        self.expect(TK_KEYWORD, "tensor")
        name = self.expect(TK_NAME).value
        self.expect(TK_EQ)
        self.expect(TK_LBRACKET)
        values = []
        while self.peek().type != TK_RBRACKET and self.peek().type != TK_EOF:
            values.append(self.parse_expr())
            self.match(TK_COMMA)
        self.expect(TK_RBRACKET)
        return TensorInit(name, values)

    # =====================================================================
    # CANVAS
    # =====================================================================
    def parse_canvas(self):
        self.expect(TK_KEYWORD, "canvas")
        name = self.expect(TK_NAME).value
        self.expect(TK_EQ)
        # create(w, h)
        self.expect(TK_NAME)  # "create"
        self.expect(TK_LPAREN)
        w = self.parse_expr()
        self.expect(TK_COMMA)
        h = self.parse_expr()
        self.expect(TK_RPAREN)
        return CanvasCreate(name, w, h)

    # =====================================================================
    # SCREEN BLOCK
    # =====================================================================
    def parse_screen(self):
        self.expect(TK_KEYWORD, "screen")
        bg = self.expect(TK_NAME).value
        self.match(TK_COLON)
        body = self.parse_block()
        return ScreenBlock(bg, body)

    # =====================================================================
    # BUTTON DEF: + = a + b
    # =====================================================================
    def parse_button_def(self):
        label = self.advance().value  # +, -, *, /
        self.expect(TK_EQ)
        action = self.parse_expr()
        return ButtonDef(label, action)

    # =====================================================================
    # NAME STATEMENT (assignment, typed assign, method call, function call)
    # =====================================================================
    def parse_name_stmt(self):
        name_tok = self.advance()
        name = name_tok.value

        # Method call: name.method(args) or name.method
        if self.match(TK_DOT):
            method = self.advance().value
            if self.match(TK_LPAREN):
                args = []
                while self.peek().type != TK_RPAREN and self.peek().type != TK_EOF:
                    args.append(self.parse_expr())
                    self.match(TK_COMMA)
                self.expect(TK_RPAREN)
                return MethodCall(name, method, args)
            return MethodCall(name, method, [])

        # Typed assignment: name: type = value
        if self.peek().type == TK_COLON and self.lookahead_is(TK_NAME, 1):
            self.advance()  # skip :
            type_name = self.expect(TK_NAME).value
            self.expect(TK_EQ)
            val = self.parse_expr()
            return TypedAssign(name, type_name, val)

        # Regular assignment: name = value
        if self.match(TK_EQ):
            # Check for retrieve
            if self.peek().type == TK_KEYWORD and self.peek().value == "retrieve":
                self.advance()
                self.expect(TK_LPAREN)
                key = self.parse_expr()
                self.expect(TK_COMMA)
                default = self.parse_expr()
                self.expect(TK_RPAREN)
                return VarAssign(name, RetrieveExpr(key, default))
            if self.peek().type == TK_KEYWORD and self.peek().value == "ask":
                self.advance()
                prompt = self.parse_expr()
                return VarAssign(name, AskExpr(prompt))
            if self.peek().type == TK_KEYWORD and self.peek().value == "raw":
                self.advance()
                self.expect(TK_DOT)
                method = self.expect(TK_NAME).value
                self.expect(TK_LPAREN)
                arg = self.parse_expr()
                self.expect(TK_RPAREN)
                return VarAssign(name, AllocExpr(arg))
            val = self.parse_expr()
            if self.in_app and (isinstance(val, (StoreStmt, MethodCall, FileOp)) or name[0].isupper()):
                return ButtonDef(name, val)
            return VarAssign(name, val)

        # Function call: name(args)
        if self.match(TK_LPAREN):
            args = []
            while self.peek().type != TK_RPAREN and self.peek().type != TK_EOF:
                args.append(self.parse_expr())
                self.match(TK_COMMA)
            self.expect(TK_RPAREN)
            return FuncCall(name, args)

        # Just a name reference (e.g. input field in app context)
        return InputDef(name)

    # =====================================================================
    # EXPRESSIONS (Precedence climbing)
    # =====================================================================
    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.peek().type == TK_KEYWORD and self.peek().value == "or":
            op = self.advance().value
            right = self.parse_and()
            left = BinaryOp(left, op, right)
        return left

    def parse_and(self):
        left = self.parse_comparison()
        while self.peek().type == TK_KEYWORD and self.peek().value == "and":
            op = self.advance().value
            right = self.parse_comparison()
            left = BinaryOp(left, op, right)
        return left

    def parse_comparison(self):
        left = self.parse_addition()
        while self.peek().type in (TK_EQEQ, TK_NEQ, TK_LT, TK_GT, TK_LTE, TK_GTE):
            op = self.advance().value
            right = self.parse_addition()
            left = BinaryOp(left, op, right)
        return left

    def parse_addition(self):
        left = self.parse_multiplication()
        while self.peek().type in (TK_PLUS, TK_MINUS):
            op = self.advance().value
            right = self.parse_multiplication()
            left = BinaryOp(left, op, right)
        return left

    def parse_multiplication(self):
        left = self.parse_unary()
        while self.peek().type in (TK_STAR, TK_SLASH, TK_PERCENT):
            op = self.advance().value
            right = self.parse_unary()
            left = BinaryOp(left, op, right)
        return left

    def parse_unary(self):
        if self.peek().type == TK_MINUS:
            self.advance()
            return UnaryOp("-", self.parse_unary())
        if self.peek().type == TK_KEYWORD and self.peek().value == "not":
            self.advance()
            return UnaryOp("not", self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()

        if tok.type == TK_NUMBER:
            self.advance()
            return NumberLit(tok.value, False)

        if tok.type == TK_FLOAT:
            self.advance()
            return NumberLit(tok.value, True)

        if tok.type == TK_STRING:
            self.advance()
            return StringLit(tok.value)

        if tok.type == TK_BOOL:
            self.advance()
            return BoolLit(tok.value)

        if tok.type == TK_KEYWORD and tok.value == "ask":
            self.advance()
            prompt = self.parse_expr()
            return AskExpr(prompt)

        if tok.type == TK_KEYWORD and tok.value == "peek":
            self.advance()
            self.expect(TK_LPAREN)
            addr = self.parse_expr()
            self.expect(TK_RPAREN)
            return PeekExpr(addr)

        if tok.type == TK_KEYWORD and tok.value == "retrieve":
            self.advance()
            self.expect(TK_LPAREN)
            key = self.parse_expr()
            self.expect(TK_COMMA)
            default = self.parse_expr()
            self.expect(TK_RPAREN)
            return RetrieveExpr(key, default)

        if tok.type == TK_KEYWORD and tok.value == "store":
            return self.parse_store()

        if tok.type == TK_KEYWORD and tok.value == "syscall":
            return self.parse_syscall()

        if tok.type == TK_LBRACKET:
            self.advance()
            elements = []
            while self.peek().type != TK_RBRACKET and self.peek().type != TK_EOF:
                elements.append(self.parse_expr())
                self.match(TK_COMMA)
            self.expect(TK_RBRACKET)
            return ListLit(elements)

        if tok.type == TK_LPAREN:
            self.advance()
            expr = self.parse_expr()
            self.expect(TK_RPAREN)
            return expr

        if tok.type == TK_NAME or (tok.type == TK_KEYWORD and self.lookahead_is(TK_DOT)):
            self.advance()
            name = tok.value

            # Method call: name.method(args)
            if self.match(TK_DOT):
                method = self.advance().value
                if self.match(TK_LPAREN):
                    args = []
                    while self.peek().type != TK_RPAREN and self.peek().type != TK_EOF:
                        args.append(self.parse_expr())
                        self.match(TK_COMMA)
                    self.expect(TK_RPAREN)
                    return MethodCall(name, method, args)
                return MethodCall(name, method, [])

            # Function call: name(args)
            if self.match(TK_LPAREN):
                args = []
                while self.peek().type != TK_RPAREN and self.peek().type != TK_EOF:
                    args.append(self.parse_expr())
                    self.match(TK_COMMA)
                self.expect(TK_RPAREN)
                return FuncCall(name, args)

            return NameRef(name)

        # Skip unexpected tokens
        self.advance()
        return NumberLit(0)

# =========================================================================
# PUBLIC API
# =========================================================================
def parse(source):
    """Parse NTH source code into an AST."""
    from lexer import tokenize
    tokens = tokenize(source)
    return Parser(tokens).parse()
