from collections import Counter

# Example: Count occurrences of words in a list
words = ['red', 'blue', 'red', 'green', 'blue', 'blue']
cnt = Counter(words)
print(cnt)  # Output: Counter({'blue': 3, 'red': 2, 'green': 1})

