#!/bin/bash
# Run the coding agent on a batch of tasks to populate Track 2 signal layers.
# Baselines activate at 5 runs, fatigue at 10, conformance at 15.

TASKS=(
  "Write a function that checks if a string is a palindrome, handling spaces and punctuation. Write tests and run them."
  "Implement a binary search function in Python. Write tests covering edge cases and run them."
  "Write a function that flattens a nested list to arbitrary depth. Write tests and run them."
  "Implement a simple LRU cache class with get and put methods. Write tests and run them."
  "Write a function that computes the nth Fibonacci number using memoization. Write tests and run them."
  "Implement a stack class with push, pop, peek, and is_empty. Write tests and run them."
  "Write a function that counts word frequency in a string. Write tests and run them."
  "Implement merge sort in Python. Write tests verifying correctness on various inputs and run them."
  "Write a function that validates an email address using regex. Write tests and run them."
  "Implement a queue using two stacks. Write tests and run them."
  "Write a function that finds the longest common subsequence of two strings. Write tests and run them."
  "Implement a binary tree with insert and in-order traversal. Write tests and run them."
  "Write a function that groups anagrams together from a list of strings. Write tests and run them."
)

for i in "${!TASKS[@]}"; do
  echo ""
  echo "========================================="
  echo "Task $((i+1))/${#TASKS[@]}"
  echo "========================================="
  python coding-agent/agent.py "${TASKS[$i]}"
  echo "Sleeping 3s..."
  sleep 3
done

echo ""
echo "Done. Check http://localhost:8000/agents for signal layer activation."
