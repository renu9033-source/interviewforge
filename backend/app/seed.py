from app.models import CodingProblem

PROBLEMS = [
    {
        "slug": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topic": "hashing",
        "statement": "Given a list of integers nums and an integer target, return the indices of the two numbers that add up to target. Return the indices in ascending order. Exactly one solution exists.",
        "function_name": "two_sum",
        "starter_code": "def two_sum(nums, target):\n    # your code here\n    pass\n",
        "tests": [
            {"args": [[2, 7, 11, 15], 9], "expected": [0, 1]},
            {"args": [[3, 2, 4], 6], "expected": [1, 2]},
            {"args": [[3, 3], 6], "expected": [0, 1]},
            {"args": [[1, 2, 4, 9], 11], "expected": [1, 3]},
        ],
        "hints": [
            "Scan the list once and remember what you have already seen.",
            "A dictionary maps a value to its index in constant time.",
            "For each number, check whether target minus that number is already in the dictionary.",
        ],
    },
    {
        "slug": "valid-parentheses", "title": "Valid Parentheses", "difficulty": "Easy", "topic": "stack",
        "statement": "Given a string s containing only ()[]{} characters, return True if the brackets are closed in the correct order, otherwise False.",
        "function_name": "is_valid",
        "starter_code": "def is_valid(s):\n    # your code here\n    pass\n",
        "tests": [
            {"args": ["()[]{}"], "expected": True},
            {"args": ["(]"], "expected": False},
            {"args": ["([{}])"], "expected": True},
            {"args": ["(("], "expected": False},
        ],
        "hints": [
            "Think about which bracket must close first when you see a closing one.",
            "A stack is the natural structure: push openers, pop when you meet a closer.",
            "Check that the popped opener matches the current closer, and that the stack is empty at the end.",
        ],
    },
    {
        "slug": "max-subarray", "title": "Maximum Subarray", "difficulty": "Medium", "topic": "dynamic programming",
        "statement": "Given an integer list nums, return the largest possible sum of a contiguous subarray. The subarray must contain at least one element.",
        "function_name": "max_subarray",
        "starter_code": "def max_subarray(nums):\n    # your code here\n    pass\n",
        "tests": [
            {"args": [[-2, 1, -3, 4, -1, 2, 1, -5, 4]], "expected": 6},
            {"args": [[1]], "expected": 1},
            {"args": [[-1]], "expected": -1},
            {"args": [[5, 4, -1, 7, 8]], "expected": 23},
        ],
        "hints": [
            "Ask yourself: what is the best sum of a subarray that ends at this index?",
            "Kadane's algorithm: keep a running sum and restart it when it becomes worse than the current number alone.",
            "Keep a separate variable for the best sum seen so far.",
        ],
    },
    {
        "slug": "first-unique-char", "title": "First Unique Character", "difficulty": "Easy", "topic": "strings",
        "statement": "Given a string s, return the index of the first character that appears exactly once. If no such character exists, return -1.",
        "function_name": "first_unique",
        "starter_code": "def first_unique(s):\n    # your code here\n    pass\n",
        "tests": [
            {"args": ["leetcode"], "expected": 0},
            {"args": ["loveleetcode"], "expected": 2},
            {"args": ["aabb"], "expected": -1},
            {"args": ["z"], "expected": 0},
        ],
        "hints": [
            "Counting how often each character appears is the first pass.",
            "A Counter or a dictionary of counts works well.",
            "Make a second pass over the string in order and return the first index whose count is 1.",
        ],
    },
    {
        "slug": "merge-intervals", "title": "Merge Intervals", "difficulty": "Medium", "topic": "sorting",
        "statement": "Given a list of intervals [start, end], merge all overlapping intervals and return the merged list sorted by start.",
        "function_name": "merge",
        "starter_code": "def merge(intervals):\n    # your code here\n    pass\n",
        "tests": [
            {"args": [[[1, 3], [2, 6], [8, 10], [15, 18]]], "expected": [[1, 6], [8, 10], [15, 18]]},
            {"args": [[[1, 4], [4, 5]]], "expected": [[1, 5]]},
            {"args": [[[1, 4], [0, 4]]], "expected": [[0, 4]]},
        ],
        "hints": [
            "What would make overlapping intervals easy to spot next to each other?",
            "Sort the intervals by their start value first.",
            "Compare each interval's start with the end of the last merged interval, and extend the end when they overlap.",
        ],
    },
    {
        "slug": "climbing-stairs", "title": "Climbing Stairs", "difficulty": "Easy", "topic": "dynamic programming",
        "statement": "You can climb a staircase of n steps taking 1 or 2 steps at a time. Return the number of distinct ways to reach the top.",
        "function_name": "climb_stairs",
        "starter_code": "def climb_stairs(n):\n    # your code here\n    pass\n",
        "tests": [
            {"args": [1], "expected": 1},
            {"args": [2], "expected": 2},
            {"args": [3], "expected": 3},
            {"args": [5], "expected": 8},
        ],
        "hints": [
            "The ways to reach step k are the ways to reach step k-1 plus the ways to reach step k-2.",
            "You do not need a full array; two variables are enough.",
            "Start with a=1, b=2 and move them forward n-1 times.",
        ],
    },
]


def seed_problems(db) -> None:
    if db.query(CodingProblem).count() > 0:
        return
    for p in PROBLEMS:
        db.add(CodingProblem(**p))
    db.commit()
