def f(x):
    return x**3 - 2*x - 5

a, b = 2, 3
for adim in range(1, 15):
    c = (a + b) / 2
    print(f"{adim:2}. adım: a = {a:.6f}  b = {b:.6f}  c = {c:.6f}  f(c) = {f(c):+.6f}")
    if f(a) * f(c) < 0:
        b = c
    else:
        a = c
print("\n--- NEWTON ---")

def turev(x):
    return 3*x**2 - 2

x = 2
for adim in range(1, 6):
    x_yeni = x - f(x) / turev(x)
    print(f"{adim}. adım: x = {x:.10f}  f(x) = {f(x):+.10f}  f'(x) = {turev(x):.4f}  →  x_yeni = {x_yeni:.10f}")
    x = x_yeni