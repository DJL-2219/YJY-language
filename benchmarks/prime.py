n = int(input())
count = 0
x = 2
while x <= n:
    d = 2
    while d * d <= x and x % d != 0:
        d = d + 1
    if d * d > x:
        count = count + 1
    x = x + 1
print(count)
