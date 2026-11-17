import sys

def generate_stress_file(filename, num_functions=50):
    with open(filename, "w") as f:
        for fn in range(num_functions):
            f.write(f"mk func_{fn}(arg1, arg2):\n")
            f.write(f"    v0 = arg1 + arg2\n")
            f.write(f"    v1 = 100 + 200\n")
            f.write(f"    v2 = v0 * 2\n")
            f.write(f"    if v2 > 50:\n")
            f.write(f"        v2 = v2 + 10\n")
            f.write(f"    give v2\n\n")
        
        f.write("mk main():\n")
        f.write("    acc = 0\n")
        for fn in range(num_functions):
            f.write(f"    acc = acc + func_{fn}(10, 20)\n")
        f.write("    print(\"Stress test finished successfully!\")\n")
        f.write("    give acc\n\n")
        f.write("main()\n")

if __name__ == "__main__":
    generate_stress_file("tests/generated_ir_stress.nth", num_functions=100)
    print("Generated tests/generated_ir_stress.nth with 100 functions.")
