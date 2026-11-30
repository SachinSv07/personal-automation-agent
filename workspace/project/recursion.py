def fibonacci(n):
    """Return first n Fibonacci numbers."""
    if n <= 0:
        return []
    fibs = [0, 1]
    while len(fibs) < n:
        fibs.append(fibs[-1] + fibs[-2])
    return fibs[:n]


def main():
    try:
        n = int(input("Enter number of Fibonacci terms: "))
        print(fibonacci(n))
    except ValueError:
        print("Please enter a valid integer.")


if __name__ == "__main__":
    main()
