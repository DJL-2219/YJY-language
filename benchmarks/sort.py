n = int(input())
a = []
i = n
while i > 0:
    a.append(i)
    i = i - 1
end = n - 1
while end > 0:
    j = 0
    while j < end:
        if a[j] > a[j + 1]:
            tmp = a[j]
            a[j] = a[j + 1]
            a[j + 1] = tmp
        j = j + 1
    end = end - 1
for value in a:
    print(value)
