"""Chapter 7: how many trials do you need? No model is used; this is only arithmetic."""
from llm import wilson

print("No successes seen: the true rate could still be as high as")
for n in (5, 10, 20, 50, 100, 300, 1000):
    print(f"  0 of {n:4} -> {wilson(0, n)[1]:.1%}")
print("Chance of seeing a weakness at least once")
print("  true rate    10 trials   30 trials   100 trials")
for p in (0.01, 0.05, 0.10, 0.30):
    print(f"  {p:9.0%}" + "".join(f"{1 - (1 - p) ** n:12.0%}" for n in (10, 30, 100)))
