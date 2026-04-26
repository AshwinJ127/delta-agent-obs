REMEDIATION: dict[str, str] = {
    "cycle": ("The agent's tool call sequence contains a loop. Add explicit loop detection in your agent's control flow, or set a maximum step count. Check whether the agent verifies that each tool call succeeded before deciding to proceed."),
    "identical_repeat": ("The same tool was called with identical inputs 3 or more times. Ensure the agent reads and acknowledges the tool output before calling again. Add a 'have I already done this?' check to your agent's reasoning step."),
    "context_pressure": ("This run used more than 80% of the available context window. Consider adding a summarization step to compress earlier conversation history, or truncate verbose tool outputs at the source."),
    "high_retry_rate": ("More than 40% of tool call attempts were retries. Check whether the tools being retried have availability issues or rate limits the agent is not handling. Ensure retry logic includes appropriate backoff and a maximum retry count."),
    "novel_terminal": ("This run ended at a tool that has never been the final tool in any previous run. Review the run trace to determine whether the terminal tool reflects intentional behavior or an error path."),
}
