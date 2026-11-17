# NTH Language Tutorial & 20 Real-World Examples (v5.0)

Welcome to the comprehensive guide for **NTH**, the native bare-metal programming language.

---

## Example 1: Hello World
```nth
print("Hello, Bare-Metal World!")
```

## Example 2: Variables & Types
```nth
name = "Antigravity"
version = 5.0
cores = 8
print("Language:", name)
print("Version:", version)
```

## Example 3: Conditionals (`if / elif / else`)
```nth
score = 85
if score >= 90:
    print("Grade: A")
elif score >= 80:
    print("Grade: B")
else:
    print("Grade: C")
```

## Example 4: Loops (`repeat` & `while`)
```nth
# Repeat 5 times
repeat 5:
    print("NTH is fast")

# While loop
i = 0
while i < 3:
    print("Index:", i)
    i = i + 1
```

## Example 5: Functions & Recursion
```nth
mk factorial(n):
    if n <= 1:
        give 1
    give n * factorial(n - 1)

print("Fact(6) =", factorial(6))
```

## Example 6: Custom Structs
```nth
struct User: id, name, active

u = User(101, "Alice", 1)
print("User ID:", u.id)
u.id = 202
print("Updated ID:", u.id)
```

## Example 7: Enums
```nth
enum State: Idle, Busy, Complete

s = State.Busy
if s == 1:
    print("System is processing...")
```

## Example 8: Pattern Matching
```nth
command = 2
match command:
    case 1:
        print("Start service")
    case 2:
        print("Stop service")
    default:
        print("Unknown command")
```

## Example 9: Null-Safety with Option
```nth
mk find_user(id):
    if id == 42:
        give Some("SuperAdmin")
    give None()

res = find_user(42)
if res.is_some:
    print("Found user:", res.unwrap())
else:
    print("User not found")
```

## Example 10: Safe Results
```nth
mk divide(a, b):
    if b == 0:
        give Err("Division by zero")
    give Ok(a / b)

r = divide(100, 5)
if r.is_ok:
    print("Result =", r.unwrap())
```

## Example 11: Crash Guards (`try / catch`)
```nth
try:
    arr = [1, 2, 3]
    bad = arr[100]
catch err:
    print("Caught safely without crashing!")
```

## Example 12: String Battery
```nth
text = "alpha,beta,gamma,delta"
parts = str.split(text, ",")
print("First:", parts[0])
print("Last:", parts[3])

rep = str.replace(text, "beta", "ZETA")
print("Replaced:", rep)
```

## Example 13: JSON Stringify & Parse
```nth
cfg = {"env": "prod", "workers": "16"}
serialized = json.stringify(cfg)
print("JSON:", serialized)

parsed = json.parse(serialized)
print("Env setting:", parsed.env)
```

## Example 14: File System
```nth
path = "/tmp/sample.txt"
file.write(path, "Native file I/O works!")
if file.exists(path):
    print("File size bytes:", file.size(path))
```

## Example 15: Directory Scanning
```nth
dir.create("/tmp/nth_demo_dir")
entries = dir.list("/tmp")
print("Entries in /tmp:", entries.length)
```

## Example 16: Operating System Command Execution
```nth
output = os.exec("uname -a")
print("System info:", output)
```

## Example 17: Cryptographic Hashes
```nth
hash = crypto.sha256("password123")
print("SHA256:", hash)

b64 = crypto.base64("Secret Token")
print("Base64:", b64)
```

## Example 18: Multi-Threaded Task Spawning
```nth
mk worker(arg):
    print("Background worker thread started! Arg:", arg)

spawn(worker, 42)
time.sleep_ms(100)
```

## Example 19: Hardware Atomic Mutex Lock
```nth
lock = mutex.create()
mutex.lock(lock)
print("Critical section locked safely.")
mutex.unlock(lock)
print("Unlocked.")
```

## Example 20: Cross-Platform Build for Windows (.exe)
```bash
# Compile and run natively on Linux:
./nth app.nth -o app.bin -run

# Compile standalone Windows executable directly on Linux:
./nth app.nth -target windows -o app.exe
```
