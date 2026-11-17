"""
NTH Language - Lexer (Tokenizer)
Reads raw NTH source code and splits it into meaningful tokens.
Handles NTH's ultra-casual indentation-based syntax.
"""

# =========================================================================
# TOKEN TYPES
# =========================================================================
# Literals
TK_NUMBER   = "NUMBER"
TK_FLOAT    = "FLOAT"
TK_STRING   = "STRING"
TK_BOOL     = "BOOL"

# Identifiers & Keywords
TK_NAME     = "NAME"
TK_KEYWORD  = "KEYWORD"

# Operators
TK_PLUS     = "+"
TK_MINUS    = "-"
TK_STAR     = "*"
TK_SLASH    = "/"
TK_PERCENT  = "%"
TK_EQ       = "="
TK_EQEQ     = "=="
TK_NEQ      = "!="
TK_LT       = "<"
TK_GT       = ">"
TK_LTE      = "<="
TK_GTE      = ">="
TK_AND      = "and"
TK_OR       = "or"
TK_NOT      = "not"
TK_DOT      = "."
TK_ARROW    = "->"

# Delimiters
TK_COLON    = ":"
TK_COMMA    = ","
TK_LPAREN   = "("
TK_RPAREN   = ")"
TK_LBRACKET = "["
TK_RBRACKET = "]"

# Structure
TK_NEWLINE  = "NEWLINE"
TK_INDENT   = "INDENT"
TK_DEDENT   = "DEDENT"
TK_EOF      = "EOF"

# NTH Keywords (Ultra-casual, child-simple)
KEYWORDS = {
    # Functions & Structure
    "mk", "give", "out", "return",
    # Control Flow
    "if", "elif", "else", "loop", "repeat", "while", "match",
    "stop", "skip", "break", "continue",
    # I/O
    "print", "ask", "show", "input",
    # App / UI
    "app", "screen", "center", "card", "button",
    # Data
    "box", "tensor", "canvas", "draw", "file", "web",
    # Systems
    "syscall", "asm", "raw", "poke", "peek", "spawn",
    # Persistence
    "store", "retrieve",
    # Events
    "on",
    # Logic
    "and", "or", "not", "true", "false",
    # Mode
    "UI", "script",
}

# Bilingual Keywords: Full Hindi & Hinglish Casual Syntax Support!
KEYWORD_ALIASES = {
    # Functions
    "banao": "mk", "kaam": "mk", "fn": "mk",
    "do": "give", "wapas": "give", "nikalo": "give",
    # Control Flow
    "agar": "if", "yadi": "if",
    "warna_agar": "elif", "ya_fir": "elif",
    "warna": "else", "nahin_to": "else",
    "chalao": "loop", "ghumaao": "repeat", "baar": "repeat",
    "jabtak": "while",
    "ruk": "stop", "roko": "stop",
    "aage": "skip", "chhodo": "skip",
    # I/O
    "dikhao": "print", "bolo": "print", "likho": "print",
    "pucho": "ask", "lo": "ask",
    # Logic
    "aur": "and", "ya": "or", "nahi": "not",
    "sahi": "true", "galat": "false",
}

# =========================================================================
# TOKEN CLASS
# =========================================================================
class Token:
    __slots__ = ("type", "value", "line", "col")

    def __init__(self, type, value, line=0, col=0):
        self.type = type
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, L{self.line})"

# =========================================================================
# LEXER
# =========================================================================
class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens = []
        self.indent_stack = [0]

    def peek(self):
        if self.pos < len(self.source):
            return self.source[self.pos]
        return '\0'

    def advance(self):
        ch = self.source[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def lookahead(self, offset=1):
        idx = self.pos + offset
        if idx < len(self.source):
            return self.source[idx]
        return '\0'

    def skip_comment(self):
        """Skip // single-line comments"""
        while self.pos < len(self.source) and self.peek() != '\n':
            self.advance()

    def read_string(self, quote_char):
        """Read a quoted string literal."""
        result = []
        self.advance()  # skip opening quote
        while self.pos < len(self.source):
            ch = self.peek()
            if ch == '\\':
                self.advance()
                esc = self.advance()
                escape_map = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', '"': '"', "'": "'"}
                result.append(escape_map.get(esc, esc))
            elif ch == quote_char:
                self.advance()  # skip closing quote
                break
            elif ch == '\n':
                break  # unterminated string
            else:
                result.append(self.advance())
        return ''.join(result)

    def read_multiline_string(self):
        """Read triple-quoted string: \"\"\"...\"\"\""""
        self.advance()  # skip 3rd quote
        result = []
        while self.pos < len(self.source):
            if self.peek() == '"' and self.lookahead(0) == '"' and self.lookahead(1) == '"':
                self.advance(); self.advance(); self.advance()
                break
            result.append(self.advance())
        return ''.join(result)

    def read_number(self):
        """Read integer or float number."""
        start = self.pos
        is_float = False
        is_hex = False

        if self.peek() == '0' and self.lookahead() in ('x', 'X'):
            self.advance(); self.advance()
            is_hex = True
            while self.pos < len(self.source) and self.peek() in '0123456789abcdefABCDEF_':
                self.advance()
            text = self.source[start:self.pos].replace('_', '')
            return int(text, 16), False

        while self.pos < len(self.source) and (self.peek().isdigit() or self.peek() == '_'):
            self.advance()

        if self.pos < len(self.source) and self.peek() == '.' and self.lookahead().isdigit():
            is_float = True
            self.advance()  # skip dot
            while self.pos < len(self.source) and (self.peek().isdigit() or self.peek() == '_'):
                self.advance()

        text = self.source[start:self.pos].replace('_', '')
        if is_float:
            return float(text), True
        return int(text), False

    def read_name(self):
        """Read identifier / keyword name."""
        start = self.pos
        while self.pos < len(self.source) and (self.peek().isalnum() or self.peek() == '_'):
            self.advance()
        return self.source[start:self.pos]

    def handle_indentation(self):
        """Process indentation at start of line to emit INDENT/DEDENT tokens."""
        spaces = 0
        while self.pos < len(self.source) and self.peek() in (' ', '\t'):
            if self.peek() == '\t':
                spaces += 4
            else:
                spaces += 1
            self.advance()

        # Skip blank lines and comment-only lines
        if self.pos < len(self.source) and (self.peek() == '\n' or
            (self.peek() == '/' and self.lookahead() == '/')):
            return

        current = self.indent_stack[-1]

        if spaces > current:
            self.indent_stack.append(spaces)
            self.tokens.append(Token(TK_INDENT, spaces, self.line, 1))
        elif spaces < current:
            while self.indent_stack[-1] > spaces:
                self.indent_stack.pop()
                self.tokens.append(Token(TK_DEDENT, spaces, self.line, 1))

    def tokenize(self):
        """Main tokenization loop. Returns list of tokens."""
        at_line_start = True

        while self.pos < len(self.source):
            ch = self.peek()

            # Handle newlines
            if ch == '\n':
                # Collapse multiple newlines
                if self.tokens and self.tokens[-1].type != TK_NEWLINE:
                    self.tokens.append(Token(TK_NEWLINE, "\\n", self.line, self.col))
                self.advance()
                at_line_start = True
                continue

            # Handle indentation at start of line
            if at_line_start:
                self.handle_indentation()
                at_line_start = False
                continue

            # Skip spaces (not at line start)
            if ch in (' ', '\t'):
                self.advance()
                continue

            # Comments
            if ch == '/' and self.lookahead() == '/':
                self.skip_comment()
                continue

            ln, cl = self.line, self.col

            # Strings
            if ch == '"':
                if self.lookahead() == '"' and self.lookahead(1) == '"':
                    self.advance(); self.advance()
                    val = self.read_multiline_string()
                    self.tokens.append(Token(TK_STRING, val, ln, cl))
                else:
                    val = self.read_string('"')
                    self.tokens.append(Token(TK_STRING, val, ln, cl))
                continue

            if ch == "'":
                val = self.read_string("'")
                self.tokens.append(Token(TK_STRING, val, ln, cl))
                continue

            # Numbers
            if ch.isdigit() or (ch == '0' and self.lookahead() in ('x', 'X')):
                val, is_float = self.read_number()
                self.tokens.append(Token(TK_FLOAT if is_float else TK_NUMBER, val, ln, cl))
                continue

            # Names / Keywords
            if ch.isalpha() or ch == '_':
                name = self.read_name()
                if name in KEYWORD_ALIASES:
                    name = KEYWORD_ALIASES[name]
                if name in ("true", "false"):
                    self.tokens.append(Token(TK_BOOL, name == "true", ln, cl))
                elif name in KEYWORDS:
                    self.tokens.append(Token(TK_KEYWORD, name, ln, cl))
                else:
                    self.tokens.append(Token(TK_NAME, name, ln, cl))
                continue

            # Two-character operators
            two = ch + self.lookahead() if self.pos + 1 < len(self.source) else ch
            if two in ("==", "!=", "<=", ">=", "->"):
                self.advance(); self.advance()
                op_map = {"==": TK_EQEQ, "!=": TK_NEQ, "<=": TK_LTE, ">=": TK_GTE, "->": TK_ARROW}
                self.tokens.append(Token(op_map[two], two, ln, cl))
                continue

            # Single-character tokens
            single_map = {
                '+': TK_PLUS, '-': TK_MINUS, '*': TK_STAR, '/': TK_SLASH,
                '%': TK_PERCENT, '=': TK_EQ, '<': TK_LT, '>': TK_GT,
                '.': TK_DOT, ':': TK_COLON, ',': TK_COMMA,
                '(': TK_LPAREN, ')': TK_RPAREN,
                '[': TK_LBRACKET, ']': TK_RBRACKET,
            }
            if ch in single_map:
                self.advance()
                self.tokens.append(Token(single_map[ch], ch, ln, cl))
                continue

            # Unknown character - skip
            self.advance()

        # Emit remaining DEDENTs
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TK_DEDENT, 0, self.line, 1))

        self.tokens.append(Token(TK_EOF, None, self.line, self.col))
        return self.tokens

# =========================================================================
# PUBLIC API
# =========================================================================
def tokenize(source):
    """Tokenize NTH source code. Returns list of Token objects."""
    return Lexer(source).tokenize()
