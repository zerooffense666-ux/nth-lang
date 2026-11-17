"""
NTH Language - AST (Abstract Syntax Tree)
Blueprint of every possible code structure in NTH.
"""

# =========================================================================
# BASE NODE
# =========================================================================
class Node:
    """Every AST node inherits from this."""
    def __init__(self, line=0, col=0):
        self.line = line
        self.col = col

class NodeVisitor:
    """Compatibility with python tools inspecting ast."""
    pass

# =========================================================================
# PROGRAM ROOT
# =========================================================================
class Program(Node):
    def __init__(self, body):
        super().__init__()
        self.body = body  # list of top-level statements

# =========================================================================
# LITERALS (Numbers, Strings, Booleans)
# =========================================================================
class NumberLit(Node):
    def __init__(self, value, is_float=False):
        super().__init__()
        self.value = value
        self.is_float = is_float

class StringLit(Node):
    def __init__(self, value):
        super().__init__()
        self.value = value

class BoolLit(Node):
    def __init__(self, value):
        super().__init__()
        self.value = value  # True / False

class ListLit(Node):
    def __init__(self, elements):
        super().__init__()
        self.elements = elements

# =========================================================================
# NAMES & VARIABLES
# =========================================================================
class NameRef(Node):
    """Reference to a variable or function name."""
    def __init__(self, name):
        super().__init__()
        self.name = name

class VarAssign(Node):
    """x = 10"""
    def __init__(self, name, value):
        super().__init__()
        self.name = name
        self.value = value

class TypedAssign(Node):
    """x: int = 10 (TypeScript/Kotlin style typed assignment)"""
    def __init__(self, name, type_name, value):
        super().__init__()
        self.name = name
        self.type_name = type_name
        self.value = value

# =========================================================================
# EXPRESSIONS & OPERATORS
# =========================================================================
class BinaryOp(Node):
    """a + b, a * b, a > b, a and b"""
    def __init__(self, left, op, right):
        super().__init__()
        self.left = left
        self.op = op
        self.right = right

class UnaryOp(Node):
    """-x, not x"""
    def __init__(self, op, operand):
        super().__init__()
        self.op = op
        self.operand = operand

class FuncCall(Node):
    """add(10, 20)"""
    def __init__(self, name, args):
        super().__init__()
        self.name = name
        self.args = args

class MethodCall(Node):
    """obj.method(args) -- e.g. file.read("x.txt"), tensor.dot(a, b)"""
    def __init__(self, obj, method, args):
        super().__init__()
        self.obj = obj
        self.method = method
        self.args = args

# =========================================================================
# FUNCTIONS (mk keyword)
# =========================================================================
class FuncDef(Node):
    """mk add(a, b): give a + b"""
    def __init__(self, name, params, body):
        super().__init__()
        self.name = name
        self.params = params  # list of param names
        self.body = body      # list of statements

# =========================================================================
# CONTROL FLOW
# =========================================================================
class IfStmt(Node):
    def __init__(self, condition, body, elifs, else_body):
        super().__init__()
        self.condition = condition
        self.body = body
        self.elifs = elifs        # list of (condition, body)
        self.else_body = else_body

class LoopStmt(Node):
    """loop / repeat N:"""
    def __init__(self, count, body):
        super().__init__()
        self.count = count  # None = infinite, number = finite
        self.body = body

class WhileStmt(Node):
    """while condition:"""
    def __init__(self, condition, body):
        super().__init__()
        self.condition = condition
        self.body = body

class MatchStmt(Node):
    """match expr: "a": ..., "b": ..., else: ..."""
    def __init__(self, expr, cases, default):
        super().__init__()
        self.expr = expr
        self.cases = cases    # list of (pattern, body)
        self.default = default

class GiveStmt(Node):
    """give x (return value from function)"""
    def __init__(self, value):
        super().__init__()
        self.value = value

class StopStmt(Node):
    """stop (break out of loop)"""
    pass

class SkipStmt(Node):
    """skip (continue to next iteration)"""
    pass

# =========================================================================
# I/O & DISPLAY
# =========================================================================
class PrintStmt(Node):
    def __init__(self, values):
        super().__init__()
        self.values = values  # list of expressions

class AskExpr(Node):
    """ask "prompt" (user input)"""
    def __init__(self, prompt):
        super().__init__()
        self.prompt = prompt

class ShowStmt(Node):
    """show expr (display result on UI)"""
    def __init__(self, value):
        super().__init__()
        self.value = value

# =========================================================================
# APP / UI DEFINITIONS (NTH Casual UI System)
# =========================================================================
class AppDef(Node):
    """calculator: UI and script"""
    def __init__(self, name, mode, body):
        super().__init__()
        self.name = name
        self.mode = mode  # "UI", "script", "UI and script"
        self.body = body

class ScreenBlock(Node):
    """screen black: center box red"""
    def __init__(self, bg_color, body):
        super().__init__()
        self.bg_color = bg_color
        self.body = body

class ButtonDef(Node):
    """+ = a + b (operator button with formula)"""
    def __init__(self, label, action):
        super().__init__()
        self.label = label
        self.action = action

class InputDef(Node):
    """a (auto input field in app context)"""
    def __init__(self, name):
        super().__init__()
        self.name = name

# =========================================================================
# DATA STRUCTURES (box keyword)
# =========================================================================
class BoxDef(Node):
    """box Person: name, age, score"""
    def __init__(self, name, fields):
        super().__init__()
        self.name = name
        self.fields = fields

# =========================================================================
# LOW-LEVEL / SYSTEMS
# =========================================================================
class SyscallExpr(Node):
    """syscall(1, 1, "Hello", 5)"""
    def __init__(self, args):
        super().__init__()
        self.args = args

class AsmInline(Node):
    """asm("nop")"""
    def __init__(self, code):
        super().__init__()
        self.code = code

class PeekExpr(Node):
    """peek(0xB8000)"""
    def __init__(self, addr):
        super().__init__()
        self.addr = addr

class PokeStmt(Node):
    """poke(0xB8000, 42)"""
    def __init__(self, addr, value):
        super().__init__()
        self.addr = addr
        self.value = value

class AllocExpr(Node):
    """raw.alloc(1024)"""
    def __init__(self, size):
        super().__init__()
        self.size = size

class FreeStmt(Node):
    """raw.free(ptr)"""
    def __init__(self, name):
        super().__init__()
        self.name = name

# =========================================================================
# CONCURRENCY (Go-style)
# =========================================================================
class SpawnStmt(Node):
    """spawn worker()"""
    def __init__(self, call):
        super().__init__()
        self.call = call

# =========================================================================
# AI / TENSOR
# =========================================================================
class TensorInit(Node):
    """tensor w = [1.0, 2.0, 3.0]"""
    def __init__(self, name, values):
        super().__init__()
        self.name = name
        self.values = values

# =========================================================================
# PERSISTENCE (Zero-DB)
# =========================================================================
class StoreStmt(Node):
    """store("key", value)"""
    def __init__(self, key, value):
        super().__init__()
        self.key = key
        self.value = value

class RetrieveExpr(Node):
    """retrieve("key", default)"""
    def __init__(self, key, default):
        super().__init__()
        self.key = key
        self.default = default

# =========================================================================
# FILE / WEB / CANVAS
# =========================================================================
class FileOp(Node):
    """file.read("x.txt"), file.write("x.txt", data)"""
    def __init__(self, op, args):
        super().__init__()
        self.op = op
        self.args = args

class WebServe(Node):
    """web.serve(8080, "index.html")"""
    def __init__(self, port, target):
        super().__init__()
        self.port = port
        self.target = target

class CanvasCreate(Node):
    """canvas c = create(w, h)"""
    def __init__(self, name, width, height):
        super().__init__()
        self.name = name
        self.width = width
        self.height = height

class DrawOp(Node):
    """draw.line/dot/cube(...)"""
    def __init__(self, shape, args):
        super().__init__()
        self.shape = shape
        self.args = args

# =========================================================================
# ON EVENT (Launch handler)
# =========================================================================
class OnEvent(Node):
    """on launch: ..."""
    def __init__(self, event, body):
        super().__init__()
        self.event = event
        self.body = body
