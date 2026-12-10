# Queue status

The CLI accepts a nonnegative integer count of queued items and prints one status line.

## Acceptance criteria

- AC-01 A count of zero prints `status=ready`.
- AC-02 A positive count prints `status=pending`.
