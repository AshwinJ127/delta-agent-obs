"""
Binary Search Tree (BST) implementation with insert and in-order traversal.
"""


class Node:
    """Represents a single node in the binary search tree."""

    def __init__(self, value):
        self.value = value
        self.left = None   # Left child (values less than current node)
        self.right = None  # Right child (values greater than current node)

    def __repr__(self):
        return f"Node({self.value})"


class BinarySearchTree:
    """
    A Binary Search Tree (BST) that supports:
      - insert(value)         : Insert a new value into the tree.
      - inorder_traversal()   : Return a sorted list of all values (Left → Root → Right).
      - inorder_recursive()   : Recursive version of in-order traversal.
      - search(value)         : Check whether a value exists in the tree.
      - height()              : Return the height (max depth) of the tree.
    """

    def __init__(self):
        self.root = None

    # ------------------------------------------------------------------ #
    #  Insert                                                              #
    # ------------------------------------------------------------------ #

    def insert(self, value):
        """
        Insert *value* into the BST.

        - If the tree is empty, the value becomes the root.
        - Duplicate values are ignored (standard BST behaviour).
        - Time complexity : O(h)  where h is the height of the tree
                            O(log n) average, O(n) worst-case (skewed tree).
        - Space complexity: O(1)  iterative implementation.
        """
        new_node = Node(value)

        if self.root is None:
            self.root = new_node
            return

        current = self.root
        while True:
            if value < current.value:
                if current.left is None:
                    current.left = new_node
                    return
                current = current.left
            elif value > current.value:
                if current.right is None:
                    current.right = new_node
                    return
                current = current.right
            else:
                # Duplicate – do nothing
                return

    # ------------------------------------------------------------------ #
    #  In-order Traversal (iterative)                                      #
    # ------------------------------------------------------------------ #

    def inorder_traversal(self):
        """
        Iterative in-order traversal: Left → Root → Right.

        Returns a list of values in ascending (sorted) order.
        Time complexity : O(n)
        Space complexity: O(h)  for the explicit stack.
        """
        result = []
        stack = []
        current = self.root

        while current is not None or stack:
            # Reach the leftmost node
            while current is not None:
                stack.append(current)
                current = current.left

            # Process node
            current = stack.pop()
            result.append(current.value)

            # Move to right subtree
            current = current.right

        return result

    # ------------------------------------------------------------------ #
    #  In-order Traversal (recursive)                                      #
    # ------------------------------------------------------------------ #

    def inorder_recursive(self):
        """
        Recursive in-order traversal: Left → Root → Right.

        Returns a list of values in ascending (sorted) order.
        Time complexity : O(n)
        Space complexity: O(h)  for the call stack.
        """
        result = []
        self._inorder_recursive_helper(self.root, result)
        return result

    def _inorder_recursive_helper(self, node, result):
        if node is None:
            return
        self._inorder_recursive_helper(node.left, result)
        result.append(node.value)
        self._inorder_recursive_helper(node.right, result)

    # ------------------------------------------------------------------ #
    #  Search                                                              #
    # ------------------------------------------------------------------ #

    def search(self, value):
        """
        Return True if *value* exists in the tree, False otherwise.
        Time complexity : O(h)
        """
        current = self.root
        while current is not None:
            if value == current.value:
                return True
            elif value < current.value:
                current = current.left
            else:
                current = current.right
        return False

    # ------------------------------------------------------------------ #
    #  Height                                                              #
    # ------------------------------------------------------------------ #

    def height(self):
        """
        Return the height of the tree (number of edges on the longest path
        from root to a leaf).  An empty tree has height -1; a single-node
        tree has height 0.
        Time complexity : O(n)
        """
        return self._height_helper(self.root)

    def _height_helper(self, node):
        if node is None:
            return -1
        return 1 + max(self._height_helper(node.left),
                       self._height_helper(node.right))

    # ------------------------------------------------------------------ #
    #  Dunder helpers                                                      #
    # ------------------------------------------------------------------ #

    def __len__(self):
        """Return the number of nodes in the tree."""
        return len(self.inorder_traversal())

    def __contains__(self, value):
        """Support the ``in`` operator: ``5 in bst``."""
        return self.search(value)

    def __repr__(self):
        return f"BinarySearchTree(inorder={self.inorder_traversal()})"
