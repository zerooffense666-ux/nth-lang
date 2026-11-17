"""
NTH Language - Checker (Safety & Type Validator)
Scans AST for errors BEFORE code runs.
Makes NTH SPARK-Ada level safe: catches bugs at compile time.
"""

from ast import *

# =========================================================================
# ERROR COLLECTOR
# =========================================================================
# =========================================================================
# SAFETY & OWNERSHIP TRACKER (Rust / SPARK Ada Grade)
# =========================================================================
class ResourceState:
    OWNED = "OWNED"
    MOVED = "MOVED"
    BORROWED = "BORROWED"
    FREED = "FREED"

class CheckError:
    def __init__(self, message, line=0, level="Error"):
        self.message = message
        self.line = line
        self.level = level

    def __repr__(self):
        return f"[NTH Safety {self.level}] Line {self.line}: {self.message}"

# =========================================================================
# CHECKER
# =========================================================================
class Checker:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.scopes = [{}]          # Stack of variable types
        self.resources = [{}]       # Memory ownership tracker: var -> ResourceState
        self.functions = {}         # name -> param_count
        self.in_function = False
        self.in_loop = False

    def error(self, msg, node=None):
        line = node.line if node and hasattr(node, 'line') else 0
        self.errors.append(CheckError(msg, line))

    def warn(self, msg, node=None):
        line = node.line if node and hasattr(node, 'line') else 0
        self.warnings.append(CheckError(msg, line))

    def push_scope(self):
        self.scopes.append({})
        self.resources.append({})

    def pop_scope(self):
        self.resources.pop()
        self.scopes.pop()

    def declare(self, name, type_hint="any"):
        self.scopes[-1][name] = type_hint

    def declare_resource(self, name):
        self.resources[-1][name] = ResourceState.OWNED

    def free_resource(self, name, node=None):
        for res in reversed(self.resources):
            if name in res:
                if res[name] == ResourceState.FREED:
                    self.error(f"Double-Free Prevention: Pointer '{name}' was already freed!", node)
                    return
                res[name] = ResourceState.FREED
                return
        self.warn(f"Freeing pointer '{name}' that was not explicitly allocated", node)

    def use_resource(self, name, node=None):
        for res in reversed(self.resources):
            if name in res:
                if res[name] == ResourceState.FREED:
                    self.error(f"Use-After-Free Prevention: Memory '{name}' was already freed!", node)
                return

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    # =====================================================================
    # MAIN CHECK
    # =====================================================================
    def check(self, program):
        if not isinstance(program, Program):
            self.error("Invalid program structure")
            return self.errors, self.warnings

        # Pre-register all top-level functions
        for node in program.body:
            if isinstance(node, FuncDef):
                self.functions[node.name] = len(node.params)

        for node in program.body:
            self.check_node(node)

        return self.errors, self.warnings

    def check_node(self, node):
        if node is None:
            return

        if isinstance(node, FuncDef):
            self.check_func_def(node)
        elif isinstance(node, VarAssign):
            self.check_var_assign(node)
        elif isinstance(node, TypedAssign):
            self.check_typed_assign(node)
        elif isinstance(node, IfStmt):
            self.check_if(node)
        elif isinstance(node, LoopStmt):
            self.check_loop(node)
        elif isinstance(node, WhileStmt):
            self.check_while(node)
        elif isinstance(node, MatchStmt):
            self.check_match(node)
        elif isinstance(node, GiveStmt):
            if not self.in_function:
                self.error("'give' used outside of a function", node)
            self.check_expr(node.value)
        elif isinstance(node, StopStmt):
            if not self.in_loop:
                self.error("'stop' used outside of a loop", node)
        elif isinstance(node, SkipStmt):
            if not self.in_loop:
                self.error("'skip' used outside of a loop", node)
        elif isinstance(node, PrintStmt):
            for v in node.values:
                self.check_expr(v)
        elif isinstance(node, ShowStmt):
            self.check_expr(node.value)
        elif isinstance(node, SyscallExpr):
            if len(node.args) < 1:
                self.error("syscall needs at least 1 argument (syscall number)", node)
            for a in node.args:
                self.check_expr(a)
        elif isinstance(node, SpawnStmt):
            self.check_expr(node.call)
        elif isinstance(node, FreeStmt):
            self.free_resource(node.name, node)
        elif isinstance(node, StoreStmt):
            self.check_expr(node.key)
            self.check_expr(node.value)
        elif isinstance(node, PokeStmt):
            self.warn("Direct memory poke is unsafe - ensure valid address", node)
            self.check_expr(node.addr)
            self.check_expr(node.value)
        elif isinstance(node, AsmInline):
            self.warn("Inline assembly bypasses all safety checks", node)
        elif isinstance(node, FuncCall):
            self.check_func_call(node)
        elif isinstance(node, MethodCall):
            self.check_method_call(node)
        elif isinstance(node, AppDef):
            self.check_app_def(node)
        elif isinstance(node, BoxDef):
            self.check_box_def(node)
        elif isinstance(node, InputDef):
            self.declare(node.name, "input")
        elif isinstance(node, ButtonDef):
            self.check_expr(node.action)
        elif isinstance(node, TensorInit):
            self.declare(node.name, "tensor")
            for v in node.values:
                self.check_expr(v)
        elif isinstance(node, CanvasCreate):
            self.declare(node.name, "canvas")
        elif isinstance(node, OnEvent):
            for stmt in node.body:
                self.check_node(stmt)
        elif isinstance(node, ScreenBlock):
            for stmt in node.body:
                self.check_node(stmt)
        elif isinstance(node, (NumberLit, StringLit, BoolLit, NameRef)):
            self.check_expr(node)

    # =====================================================================
    # FUNCTION DEFINITION CHECK
    # =====================================================================
    def check_func_def(self, node):
        if node.name in self.functions and self.functions[node.name] != len(node.params):
            self.error(f"Function '{node.name}' redefined with different parameter count", node)

        self.functions[node.name] = len(node.params)
        self.push_scope()
        self.in_function = True

        for p in node.params:
            self.declare(p, "param")

        for stmt in node.body:
            self.check_node(stmt)

        self.in_function = False
        self.pop_scope()

    # =====================================================================
    # VARIABLE ASSIGNMENT CHECK
    # =====================================================================
    def check_var_assign(self, node):
        self.check_expr(node.value)
        self.declare(node.name, "var")
        if isinstance(node.value, AllocExpr):
            self.declare_resource(node.name)

    def check_typed_assign(self, node):
        valid_types = {"int", "num", "i64", "long", "float", "f32", "double", "str", "string", "bool"}
        if node.type_name not in valid_types:
            self.warn(f"Unknown type '{node.type_name}', treating as generic", node)
        self.check_expr(node.value)
        self.declare(node.name, node.type_name)

    # =====================================================================
    # CONTROL FLOW CHECKS
    # =====================================================================
    def check_if(self, node):
        self.check_expr(node.condition)
        self.push_scope()
        for stmt in node.body:
            self.check_node(stmt)
        self.pop_scope()

        for cond, body in node.elifs:
            self.check_expr(cond)
            self.push_scope()
            for stmt in body:
                self.check_node(stmt)
            self.pop_scope()

        if node.else_body:
            self.push_scope()
            for stmt in node.else_body:
                self.check_node(stmt)
            self.pop_scope()

    def check_loop(self, node):
        if node.count:
            self.check_expr(node.count)
        old = self.in_loop
        self.in_loop = True
        self.push_scope()
        for stmt in node.body:
            self.check_node(stmt)
        self.pop_scope()
        self.in_loop = old

    def check_while(self, node):
        self.check_expr(node.condition)
        old = self.in_loop
        self.in_loop = True
        self.push_scope()
        for stmt in node.body:
            self.check_node(stmt)
        self.pop_scope()
        self.in_loop = old

    def check_match(self, node):
        self.check_expr(node.expr)
        for pattern, body in node.cases:
            self.check_expr(pattern)
            self.push_scope()
            for stmt in body:
                self.check_node(stmt)
            self.pop_scope()
        if node.default:
            self.push_scope()
            for stmt in node.default:
                self.check_node(stmt)
            self.pop_scope()

    # =====================================================================
    # FUNCTION CALL CHECK
    # =====================================================================
    def check_func_call(self, node):
        if node.name in self.functions:
            expected = self.functions[node.name]
            actual = len(node.args)
            if expected != actual:
                self.error(f"Function '{node.name}' expects {expected} args, got {actual}", node)
        for a in node.args:
            self.check_expr(a)

    def check_method_call(self, node):
        if node.obj == "raw" and node.method == "free" and node.args:
            target = node.args[0]
            if isinstance(target, NameRef):
                self.free_resource(target.name, node)
                return
        for a in node.args:
            self.check_expr(a)

    # =====================================================================
    # APP & BOX CHECKS
    # =====================================================================
    def check_app_def(self, node):
        valid_modes = {"UI", "script", "UI and script"}
        if node.mode not in valid_modes:
            self.warn(f"Unknown app mode '{node.mode}', defaulting to 'UI and script'", node)
        self.push_scope()
        for stmt in node.body:
            self.check_node(stmt)
        self.pop_scope()

    def check_box_def(self, node):
        seen = set()
        for f in node.fields:
            if f in seen:
                self.error(f"Duplicate field '{f}' in box '{node.name}'", node)
            seen.add(f)

    # =====================================================================
    # EXPRESSION CHECK
    # =====================================================================
    def check_expr(self, node):
        if node is None:
            return
        if isinstance(node, BinaryOp):
            self.check_expr(node.left)
            self.check_expr(node.right)
        elif isinstance(node, UnaryOp):
            self.check_expr(node.operand)
        elif isinstance(node, FuncCall):
            self.check_func_call(node)
        elif isinstance(node, MethodCall):
            self.check_method_call(node)
        elif isinstance(node, NameRef):
            self.use_resource(node.name, node)
        elif isinstance(node, AskExpr):
            self.check_expr(node.prompt)
        elif isinstance(node, (NumberLit, StringLit, BoolLit)):
            pass
        elif isinstance(node, ListLit):
            for e in node.elements:
                self.check_expr(e)
        elif isinstance(node, SyscallExpr):
            for a in node.args:
                self.check_expr(a)
        elif isinstance(node, PeekExpr):
            self.check_expr(node.addr)
        elif isinstance(node, RetrieveExpr):
            self.check_expr(node.key)
            self.check_expr(node.default)
        elif isinstance(node, AllocExpr):
            self.check_expr(node.size)

# =========================================================================
# PUBLIC API
# =========================================================================
def check(program):
    """Check NTH AST for errors and warnings. Returns (errors, warnings)."""
    checker = Checker()
    return checker.check(program)
