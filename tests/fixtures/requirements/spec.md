# Export visible inventory

Approved requirements from the inventory owner.

## Outcome

An inventory operator can download the items visible under the active filter.

## Required behavior

- R-01 Export the current filtered rows as CSV.
- R-02 Return a header row when the filter matches no items.
- R-03 Make the download available from the inventory view.

## Optional enhancements

- Export to spreadsheets is deferred.

## Acceptance criteria

- AC-01 With three items and an active filter matching two, the CSV contains the header and exactly the two matching items (R-01).
- AC-02 With no matching items, the CSV contains exactly one header row (R-02).
- AC-03 From the filtered inventory view, selecting Export downloads the CSV for that filter (R-03).

## Verification

Check the export interface with seeded rows. Use the inventory view for the download check.
