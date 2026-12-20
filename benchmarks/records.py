n = int(input())
rows = []
i = 0
while i < n:
    rows.append({"score": i % 101, "weight": i % 5 + 1})
    i = i + 1
total = 0
for row in rows:
    total = total + row["score"] * row["weight"]
print(total)
