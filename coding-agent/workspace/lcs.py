def longest_common_subsequence(s1: str, s2: str) -> str:
    """
    Find the longest common subsequence (LCS) of two strings.

    A subsequence is a sequence that appears in the same relative order
    but not necessarily contiguously. For example, "ace" is a subsequence
    of "abcde".

    Uses a bottom-up dynamic programming approach:
      - Build an (m+1) x (n+1) table where dp[i][j] holds the length of
        the LCS of s1[:i] and s2[:j].
      - Backtrack through the table to reconstruct the actual subsequence.

    Time  complexity : O(m * n)
    Space complexity : O(m * n)

    Args:
        s1: First input string.
        s2: Second input string.

    Returns:
        The longest common subsequence string.
        If there are multiple LCS of the same length the one produced by
        the standard top-left backtracking is returned.
        Returns "" when either string is empty or they share no characters.
    """
    m, n = len(s1), len(s2)

    # ── Build DP table ────────────────────────────────────────────────────
    # dp[i][j] = length of LCS of s1[:i] and s2[:j]
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i - 1] == s2[j - 1]:          # characters match
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:                                 # take the better of skipping one char
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    # ── Backtrack to reconstruct the LCS string ───────────────────────────
    lcs_chars = []
    i, j = m, n
    while i > 0 and j > 0:
        if s1[i - 1] == s2[j - 1]:   # this character is part of the LCS
            lcs_chars.append(s1[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:  # move in the direction of the larger value
            i -= 1
        else:
            j -= 1

    return "".join(reversed(lcs_chars))
