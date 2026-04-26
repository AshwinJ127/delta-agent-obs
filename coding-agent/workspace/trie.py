class TrieNode:
    """Represents a single node in the Trie."""

    def __init__(self):
        self.children: dict[str, "TrieNode"] = {}
        self.is_end_of_word: bool = False


class Trie:
    """
    A Trie (prefix tree) data structure supporting insert, search,
    and prefix matching.

    Time Complexity:
        insert      : O(n) — n = length of word
        search      : O(n) — n = length of word
        starts_with : O(n) — n = length of prefix

    Space Complexity:
        O(t) total — t = total characters stored across all words
    """

    def __init__(self):
        self._root = TrieNode()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def insert(self, word: str) -> None:
        """
        Insert *word* into the trie.

        Args:
            word: The word to insert. Must be a non-empty string.

        Raises:
            TypeError:  If *word* is not a string.
            ValueError: If *word* is an empty string.
        """
        self._validate(word, label="word")

        node = self._root
        for char in word:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
        node.is_end_of_word = True

    def search(self, word: str) -> bool:
        """
        Return *True* if *word* exists in the trie (exact match).

        Args:
            word: The word to search for.

        Returns:
            True if the exact word was previously inserted, False otherwise.

        Raises:
            TypeError:  If *word* is not a string.
            ValueError: If *word* is an empty string.
        """
        self._validate(word, label="word")

        node = self._traverse(word)
        return node is not None and node.is_end_of_word

    def starts_with(self, prefix: str) -> bool:
        """
        Return *True* if any word in the trie starts with *prefix*.

        Args:
            prefix: The prefix to look for.

        Returns:
            True if at least one inserted word begins with *prefix*.

        Raises:
            TypeError:  If *prefix* is not a string.
            ValueError: If *prefix* is an empty string.
        """
        self._validate(prefix, label="prefix")

        return self._traverse(prefix) is not None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _traverse(self, text: str) -> TrieNode | None:
        """
        Walk the trie following the characters in *text*.

        Returns:
            The node reached after consuming all characters, or *None* if
            any character is missing from the trie.
        """
        node = self._root
        for char in text:
            if char not in node.children:
                return None
            node = node.children[char]
        return node

    @staticmethod
    def _validate(value: str, *, label: str) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{label} must be a str, got {type(value).__name__!r}")
        if not value:
            raise ValueError(f"{label} must not be empty")
