# Spec: Date Filter For Profile Page

## Overview
This feature adds date filtering capability to the profile page, allowing users to view their expenses within specific date ranges. Users can filter transactions and category breakdowns by selecting start and end dates, with defaults showing current month data. This enhances the usability of the profile page by enabling users to analyze their spending patterns over custom time periods.

## Depends on
- Step 1: Database setup (tables and `get_db()` exist)
- Step 2: Registration (users are stored in the database)
- Step 3: Login / Logout (`session["user_id"]` is set on login)
- Step 4: Profile page static UI (template already renders all sections)
- Step 5: Backend routes for profile page (real data queries are implemented)

## Routes
No new routes. The existing `GET /profile` route is modified to accept optional query parameters:
- `start_date` (YYYY-MM-DD format) - filters expenses from this date
- `end_date` (YYYY-MM-DD format) - filters expenses to this date

Both parameters are optional and default to showing current month data when not provided.

## Database changes
No database changes required. The existing `expenses` table already contains the `date` column needed for filtering.

## Templates
- **Modify:** `templates/profile.html`
  - Add date filter form with start and end date inputs
  - Add "Apply Filter" and "Reset" buttons
  - Display current filter active status
  - Ensure filtered data is used in transaction history and category breakdown sections

## Files to change
- `app.py` - Modify the `profile()` route to accept and process date filter parameters
- `database/queries.py` - Modify existing query functions to accept optional date parameters:
  - `get_recent_transactions(user_id, limit=10, start_date=None, end_date=None)`
  - `get_category_breakdown(user_id, start_date=None, end_date=None)`
  - `get_summary_stats(user_id, start_date=None, end_date=None)`
- `templates/profile.html` - Add date filter UI and adjust display logic

## Files to create
- No new files needed

## New dependencies
No new dependencies required.

## Rules for implementation
- No SQLAlchemy or ORMs - use raw sqlite3 only via `get_db()`
- Parameterised queries only - never string-format values into SQL
- Dates must be validated and sanitized before use in queries
- Default behavior when no dates provided: show current month data (consistent with current behavior)
- Invalid dates should gracefully fall back to default behavior
- All templates must extend `base.html`
- Use CSS variables for styling - never hardcode hex values
- Maintain backward compatibility - existing bookmarks and links should still work

## Definition of done
- [ ] User can visit `/profile` and see default view (current month data)
- [ ] User can enter start and end dates in YYYY-MM-DD format and click "Apply Filter"
- [ ] Filtered results show only transactions within the selected date range
- [ ] Category breakdown updates to reflect only filtered transactions
- [ ] Summary stats (total spent, transaction count, top category) reflect filtered data
- [ ] "Reset" button clears filters and returns to default view
- [ ] Invalid dates (malformed, future dates, etc.) gracefully fall back to default view
- [ ] URL updates with query parameters when filters are applied (e.g., `/profile?start_date=2026-08-01&end_date=2026-08-31`)
- [ ] Direct URL access with date parameters works correctly (e.g., visiting `/profile?start_date=2026-08-01&end_date=2026-08-31` shows filtered view)
- [ ] All existing functionality remains intact when no filters are applied
- [ ] Responsive design works on mobile and desktop