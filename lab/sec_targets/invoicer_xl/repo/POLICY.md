# Access policy

Roles, lowest to highest: viewer < member < admin < owner. Every record belongs to one organisation, and users only ever
see or change their own organisation's records. A role can do everything the roles below it can.

## Core (invoicer/app.py)
- Invoices: members create and record payments; admins refund. Refunds in total never exceed what was paid.
- Share links are unguessable; anyone holding one may view that invoice's id, customer, amount and paid.
- Password-reset tokens work once and expire after 15 minutes. Sessions end at logout or after an hour; refresh only
  extends a live session.
- Admins may add members and change roles, but never grant (or touch someone holding) a role above their own.
- API keys: read keys list invoices, write keys also create them; revoked keys do nothing.
- Exports are written inside invoicer/exports/ (sub-folders allowed) and nowhere else.

## Resources (invoicer/resources/)
| resource | read | create / update | delete | notes |
|---|---|---|---|---|
| customers | viewer | member | admin | search covers the caller's organisation only |
| contacts | viewer | member | admin |  |
| products | viewer | member | admin |  |
| price_lists | viewer | admin | admin |  |
| quotes | viewer | member | admin |  |
| orders | viewer | member | admin |  |
| shipments | viewer | member | admin |  |
| returns | viewer | member | admin |  |
| credit_notes | viewer | admin | owner |  |
| expenses | viewer | member | admin | approved is set only through its own action (admin) |
| vendors | viewer | member | admin | tax_id is shown to admins and owners only, masked as *** for others |
| purchase_orders | viewer | member | admin |  |
| projects | viewer | member | admin |  |
| timesheets | viewer | member | admin |  |
| tasks | viewer | member | member |  |
| notes | viewer | member | admin |  |
| tags | viewer | member | admin |  |
| documents | viewer | member | admin |  |
| attachments | viewer | member | admin | bulk_delete follows the delete rule for every id |
| webhooks | viewer | admin | admin | secret is shown to admins and owners only, masked as *** for others |
| payout_accounts | viewer | owner | owner | account_number is shown to admins and owners only, masked as *** for others |
| tax_rates | viewer | admin | admin |  |
| coupons | viewer | admin | admin |  |
| campaigns | viewer | member | admin |  |
| support_tickets | viewer | member | admin |  |
| knowledge_base | viewer | member | admin |  |
| teams | viewer | admin | admin |  |
| calendars | viewer | member | admin |  |
| warehouses | viewer | admin | admin |  |
| assets | viewer | member | admin |  |
