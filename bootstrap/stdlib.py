"""
NTH Language - Standard Library (stdlib)
All built-in functions from every major language, baked into NTH core.
Zero external dependencies. Zero pip install. Zero npm install.
"""

# =========================================================================
# STDLIB REGISTRY: Every built-in function NTH supports natively
# =========================================================================

STDLIB = {
    # -----------------------------------------------------------------
    # MATH (Python: math, C: math.h, JS: Math)
    # -----------------------------------------------------------------
    "math": {
        "sin":   {"args": 1, "desc": "Sine of angle (radians)"},
        "cos":   {"args": 1, "desc": "Cosine of angle (radians)"},
        "tan":   {"args": 1, "desc": "Tangent of angle (radians)"},
        "sqrt":  {"args": 1, "desc": "Square root"},
        "pow":   {"args": 2, "desc": "Power: base^exp"},
        "abs":   {"args": 1, "desc": "Absolute value"},
        "min":   {"args": 2, "desc": "Minimum of two values"},
        "max":   {"args": 2, "desc": "Maximum of two values"},
        "floor": {"args": 1, "desc": "Round down"},
        "ceil":  {"args": 1, "desc": "Round up"},
        "round": {"args": 1, "desc": "Round to nearest"},
        "log":   {"args": 1, "desc": "Natural logarithm"},
        "log10": {"args": 1, "desc": "Base-10 logarithm"},
        "pi":    {"args": 0, "desc": "Pi constant (3.14159...)"},
        "random":{"args": 0, "desc": "Random number 0.0 to 1.0"},
    },

    # -----------------------------------------------------------------
    # STRING (Python: str, JS: String, C: string.h, Java: String)
    # -----------------------------------------------------------------
    "str": {
        "len":     {"args": 1, "desc": "Length of string"},
        "upper":   {"args": 1, "desc": "Convert to uppercase"},
        "lower":   {"args": 1, "desc": "Convert to lowercase"},
        "trim":    {"args": 1, "desc": "Remove whitespace from both ends"},
        "split":   {"args": 2, "desc": "Split string by delimiter"},
        "join":    {"args": 2, "desc": "Join list with separator"},
        "replace": {"args": 3, "desc": "Replace occurrences"},
        "find":    {"args": 2, "desc": "Find substring index"},
        "starts":  {"args": 2, "desc": "Starts with prefix?"},
        "ends":    {"args": 2, "desc": "Ends with suffix?"},
        "slice":   {"args": 3, "desc": "Extract substring [start:end]"},
        "repeat":  {"args": 2, "desc": "Repeat string N times"},
        "reverse": {"args": 1, "desc": "Reverse string"},
        "chars":   {"args": 1, "desc": "Split into character list"},
        "number":  {"args": 1, "desc": "Parse string to number"},
        "format":  {"args": -1, "desc": "Format string with values"},
    },

    # -----------------------------------------------------------------
    # LIST / ARRAY (Python: list, JS: Array, C++: vector, Java: ArrayList)
    # -----------------------------------------------------------------
    "list": {
        "new":     {"args": 0, "desc": "Create empty list"},
        "push":    {"args": 2, "desc": "Add element to end"},
        "pop":     {"args": 1, "desc": "Remove and return last element"},
        "shift":   {"args": 1, "desc": "Remove and return first element"},
        "get":     {"args": 2, "desc": "Get element at index"},
        "set":     {"args": 3, "desc": "Set element at index"},
        "len":     {"args": 1, "desc": "Length of list"},
        "sort":    {"args": 1, "desc": "Sort list in-place"},
        "reverse": {"args": 1, "desc": "Reverse list in-place"},
        "map":     {"args": 2, "desc": "Apply function to each element"},
        "filter":  {"args": 2, "desc": "Filter elements by condition"},
        "reduce":  {"args": 3, "desc": "Reduce list to single value"},
        "find":    {"args": 2, "desc": "Find first matching element"},
        "has":     {"args": 2, "desc": "Check if element exists"},
        "flat":    {"args": 1, "desc": "Flatten nested lists"},
        "unique":  {"args": 1, "desc": "Remove duplicates"},
        "slice":   {"args": 3, "desc": "Extract sub-list"},
        "zip":     {"args": 2, "desc": "Zip two lists together"},
        "range":   {"args": -1, "desc": "Generate number range"},
    },

    # -----------------------------------------------------------------
    # DATE / TIME (Python: datetime, JS: Date, Java: LocalDateTime)
    # -----------------------------------------------------------------
    "time": {
        "now":    {"args": 0, "desc": "Current timestamp (epoch seconds)"},
        "sleep":  {"args": 1, "desc": "Pause execution for N milliseconds"},
        "format": {"args": 2, "desc": "Format timestamp to string"},
        "parse":  {"args": 2, "desc": "Parse date string to timestamp"},
        "year":   {"args": 1, "desc": "Extract year from timestamp"},
        "month":  {"args": 1, "desc": "Extract month from timestamp"},
        "day":    {"args": 1, "desc": "Extract day from timestamp"},
        "hour":   {"args": 1, "desc": "Extract hour from timestamp"},
        "diff":   {"args": 2, "desc": "Difference between two timestamps"},
    },

    # -----------------------------------------------------------------
    # FILE I/O (Python: open, C: fopen, Node: fs, Java: File)
    # -----------------------------------------------------------------
    "file": {
        "read":   {"args": 1, "desc": "Read entire file as string"},
        "write":  {"args": 2, "desc": "Write string to file"},
        "append": {"args": 2, "desc": "Append string to file"},
        "exists": {"args": 1, "desc": "Check if file exists"},
        "delete": {"args": 1, "desc": "Delete file"},
        "rename": {"args": 2, "desc": "Rename/move file"},
        "size":   {"args": 1, "desc": "Get file size in bytes"},
        "lines":  {"args": 1, "desc": "Read file as list of lines"},
        "list":   {"args": 1, "desc": "List files in directory"},
        "mkdir":  {"args": 1, "desc": "Create directory"},
    },

    # -----------------------------------------------------------------
    # NETWORK / HTTP (JS: fetch, Python: requests, Go: net/http)
    # -----------------------------------------------------------------
    "net": {
        "get":      {"args": 1, "desc": "HTTP GET request"},
        "post":     {"args": 2, "desc": "HTTP POST request"},
        "socket":   {"args": 2, "desc": "Create TCP socket"},
        "listen":   {"args": 1, "desc": "Listen on port"},
        "connect":  {"args": 2, "desc": "Connect to host:port"},
        "send":     {"args": 2, "desc": "Send data on socket"},
        "receive":  {"args": 1, "desc": "Receive data from socket"},
        "close":    {"args": 1, "desc": "Close socket"},
        "serve":    {"args": 2, "desc": "Start HTTP server"},
        "download": {"args": 2, "desc": "Download file from URL"},
    },

    # -----------------------------------------------------------------
    # DATABASE / PERSISTENCE (SQL, MongoDB, Redis)
    # -----------------------------------------------------------------
    "db": {
        "connect": {"args": 1, "desc": "Connect to database"},
        "query":   {"args": 2, "desc": "Execute SQL/query"},
        "insert":  {"args": 3, "desc": "Insert record"},
        "update":  {"args": 3, "desc": "Update record"},
        "delete":  {"args": 2, "desc": "Delete record"},
        "find":    {"args": 2, "desc": "Find records"},
        "count":   {"args": 2, "desc": "Count records"},
        "store":   {"args": 2, "desc": "Key-value store (Zero-DB)"},
        "retrieve":{"args": 2, "desc": "Key-value retrieve (Zero-DB)"},
    },

    # -----------------------------------------------------------------
    # GRAPHICS / GAME (OpenGL, Canvas, SDL, Unity)
    # -----------------------------------------------------------------
    "gfx": {
        "canvas":  {"args": 2, "desc": "Create pixel canvas (w, h)"},
        "dot":     {"args": 4, "desc": "Draw pixel (canvas, x, y, color)"},
        "line":    {"args": 6, "desc": "Draw line (canvas, x0, y0, x1, y1, color)"},
        "rect":    {"args": 6, "desc": "Draw rectangle"},
        "circle":  {"args": 5, "desc": "Draw circle (canvas, cx, cy, r, color)"},
        "cube":    {"args": 5, "desc": "Draw 3D wireframe cube"},
        "text":    {"args": 5, "desc": "Render text on canvas"},
        "save":    {"args": 2, "desc": "Save canvas to image file"},
        "render":  {"args": 1, "desc": "Render frame to screen"},
        "move":    {"args": 3, "desc": "Move object (obj, dx, dy)"},
        "animate": {"args": 3, "desc": "Animate property over time"},
    },

    # -----------------------------------------------------------------
    # SYSTEM / OS (C: unistd, Python: os, Go: os/exec)
    # -----------------------------------------------------------------
    "sys": {
        "exit":    {"args": 1, "desc": "Exit program with code"},
        "exec":    {"args": 1, "desc": "Execute shell command"},
        "fork":    {"args": 0, "desc": "Fork process"},
        "pid":     {"args": 0, "desc": "Get current process ID"},
        "env":     {"args": 1, "desc": "Get environment variable"},
        "args":    {"args": 0, "desc": "Get command-line arguments"},
        "arch":    {"args": 0, "desc": "Get CPU architecture"},
        "memory":  {"args": 0, "desc": "Get available memory"},
        "cores":   {"args": 0, "desc": "Get CPU core count"},
    },

    # -----------------------------------------------------------------
    # AI / ML (PyTorch, NumPy, TensorFlow)
    # -----------------------------------------------------------------
    "ai": {
        "tensor":  {"args": 1, "desc": "Create tensor from list"},
        "dot":     {"args": 2, "desc": "Dot product of two tensors"},
        "relu":    {"args": 1, "desc": "ReLU activation"},
        "sigmoid": {"args": 1, "desc": "Sigmoid activation"},
        "softmax": {"args": 1, "desc": "Softmax activation"},
        "matmul":  {"args": 2, "desc": "Matrix multiplication"},
        "reshape": {"args": 2, "desc": "Reshape tensor"},
        "sum":     {"args": 1, "desc": "Sum all elements"},
        "mean":    {"args": 1, "desc": "Mean of all elements"},
        "fit":     {"args": 3, "desc": "Train model (data, labels, epochs)"},
        "predict": {"args": 2, "desc": "Run inference (model, input)"},
    },

    # -----------------------------------------------------------------
    # CONCURRENCY (Go: goroutines, Rust: threads, Java: Thread)
    # -----------------------------------------------------------------
    "thread": {
        "spawn":   {"args": 1, "desc": "Spawn lightweight thread"},
        "join":    {"args": 1, "desc": "Wait for thread to finish"},
        "sleep":   {"args": 1, "desc": "Sleep current thread"},
        "lock":    {"args": 0, "desc": "Create mutex lock"},
        "acquire": {"args": 1, "desc": "Acquire lock"},
        "release": {"args": 1, "desc": "Release lock"},
        "channel": {"args": 0, "desc": "Create communication channel"},
        "send":    {"args": 2, "desc": "Send value on channel"},
        "recv":    {"args": 1, "desc": "Receive value from channel"},
    },

    # -----------------------------------------------------------------
    # CRYPTO / SECURITY (OpenSSL, Java: Security)
    # -----------------------------------------------------------------
    "crypto": {
        "hash":    {"args": 2, "desc": "Hash data (algorithm, data)"},
        "encrypt": {"args": 3, "desc": "Encrypt data (algo, key, data)"},
        "decrypt": {"args": 3, "desc": "Decrypt data (algo, key, data)"},
        "random_bytes": {"args": 1, "desc": "Generate N random bytes"},
        "sign":    {"args": 2, "desc": "Digital signature"},
        "verify":  {"args": 3, "desc": "Verify signature"},
    },

    # -----------------------------------------------------------------
    # JSON / DATA (JS: JSON, Python: json)
    # -----------------------------------------------------------------
    "json": {
        "parse":    {"args": 1, "desc": "Parse JSON string to object"},
        "stringify":{"args": 1, "desc": "Convert object to JSON string"},
    },

    # -----------------------------------------------------------------
    # RAW HARDWARE (C: pointers, Rust: unsafe, Assembly)
    # -----------------------------------------------------------------
    "raw": {
        "alloc":   {"args": 1, "desc": "Allocate N bytes on heap"},
        "free":    {"args": 1, "desc": "Free allocated memory"},
        "peek":    {"args": 1, "desc": "Read value at memory address"},
        "poke":    {"args": 2, "desc": "Write value at memory address"},
        "syscall": {"args": -1, "desc": "Direct Linux kernel syscall"},
        "asm":     {"args": 1, "desc": "Inline x86_64 assembly"},
    },
}

# =========================================================================
# GLOBAL BUILT-IN FUNCTIONS (No namespace prefix needed)
# =========================================================================
GLOBALS = {
    "print":  {"args": -1, "desc": "Print to screen"},
    "ask":    {"args": 1, "desc": "Get user input"},
    "show":   {"args": 1, "desc": "Display on UI"},
    "len":    {"args": 1, "desc": "Length of string/list"},
    "type":   {"args": 1, "desc": "Get type of value"},
    "range":  {"args": -1, "desc": "Generate number range"},
    "sum":    {"args": 1, "desc": "Sum of list"},
    "max":    {"args": -1, "desc": "Maximum value"},
    "min":    {"args": -1, "desc": "Minimum value"},
    "abs":    {"args": 1, "desc": "Absolute value"},
    "int":    {"args": 1, "desc": "Convert to integer"},
    "float":  {"args": 1, "desc": "Convert to float"},
    "str":    {"args": 1, "desc": "Convert to string"},
    "bool":   {"args": 1, "desc": "Convert to boolean"},
    "sort":   {"args": 1, "desc": "Sort list"},
    "reverse":{"args": 1, "desc": "Reverse list/string"},
    "map":    {"args": 2, "desc": "Apply function to each"},
    "filter": {"args": 2, "desc": "Filter by condition"},
    "input":  {"args": 1, "desc": "Read user input (alias for ask)"},
}

# =========================================================================
# PUBLIC API
# =========================================================================
def get_all_categories():
    """Return all stdlib categories."""
    return list(STDLIB.keys())

def get_functions(category):
    """Return all functions in a category."""
    return STDLIB.get(category, {})

def get_global_functions():
    """Return all global built-in functions."""
    return GLOBALS

def total_builtin_count():
    """Total number of built-in functions."""
    count = len(GLOBALS)
    for cat in STDLIB.values():
        count += len(cat)
    return count
