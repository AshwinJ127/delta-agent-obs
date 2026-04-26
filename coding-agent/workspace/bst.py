"""
Binary Search Tree (BST) implementation with:
  - insert      : add a value into the tree
  - search      : check whether a value exists in the tree
  - in-order traversal : return all values sorted in ascending order
"""


class Node:
    """A single node in the BST."""

    def __init__(self, value):
        self.value = value
        self.left: "Node | None" = None
        self.right: "Node | None" = None


class BinarySearchTree:
    """
    Binary Search Tree that supports:
      • insert(value)          – O(h) average
      • search(value) -> bool  – O(h) average
      • inorder()     -> list  – O(n)
    where h is the height of the tree (log n on average, n worst-case).
    """

    def __init__(self):
        self.root: Node | None = None

    # ------------------------------------------------------------------
    # Insert
    # ------------------------------------------------------------------
    def insert(self, value) -> None:
        """Insert *value* into the BST. Duplicate values are ignored."""
        if self.root is None:
            self.root = Node(value)
        else:
            self._insert_recursive(self.root, value)

    def _insert_recursive(self, node: Node, value) -> None:
        if value < node.value:
            if node.left is None:
                node.left = Node(value)
            else:
                self._insert_recursive(node.left, value)
        elif value > node.value:
            if node.right is None:
                node.right = Node(value)
            else:
                self._insert_recursive(node.right, value)
        # value == node.value → duplicate, do nothing

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    def search(self, value) -> bool:
        """Return True if *value* is present in the BST, False otherwise."""
        return self._search_recursive(self.root, value)

    def _search_recursive(self, node: "Node | None", value) -> bool:
        if node is None:
            return False
        if value == node.value:
            return True
        if value < node.value:
            return self._search_recursive(node.left, value)
        return self._search_recursive(node.right, value)

    # ------------------------------------------------------------------
    # In-order traversal  (left → root → right  →  ascending order)
    # ------------------------------------------------------------------
    def inorder(self) -> list:
        """Return a list of all values visited in ascending (in-order) order."""
        result = []
        self._inorder_recursive(self.root, result)
        return result

    def _inorder_recursive(self, node: "Node | None", result: list) -> None:
        if node is None:
            return
        self._inorder_recursive(node.left, result)
        result.append(node.value)
        self._inorder_recursive(node.right, result)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def __repr__(self) -> str:  # pragma: no cover
        return f"BinarySearchTree(inorder={self.inorder()})"
