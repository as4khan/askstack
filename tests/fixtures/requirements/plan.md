# Plan filtered inventory export

Source: [Export visible inventory](spec.md).

## T01 Export the currently visible rows

- Depends on: none
- Covers: AC-01
- Verify: Export a fixture with three rows and a filter matching two. Check for a header and the two matching rows.

Use the existing inventory query and the CSV encoder.

## T02 Handle an empty filtered result

- Depends on: T01
- Covers: AC-02
- Verify: Export with a filter matching no rows. Check that only the header is present.

## T03 Download from the inventory view

- Depends on: T01, T02
- Covers: AC-03
- Verify: Select Export in the filtered inventory view and compare the downloaded CSV with the visible rows.
