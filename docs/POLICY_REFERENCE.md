## Policy & Settings Reference

Every Sungas policy screen, each setting with its **current value on the live site**, what it does and who may change it. Values were read from the live site when this manual was built; check the screen itself before relying on a value. Changing a policy takes effect immediately for new documents.

Each row says what the setting does at the plant, which process it drives (with the manual section) and who it affects. **Not in use** means nothing in the system reads the setting today: changing it has no effect until a patch uses it.

### H.0 Which settings control each process

| Process | Manual section | Settings that control it |
|---|---|---|
| Till close | J.6 | Close Policy: Warn / Block / Critical thresholds (shortage and overage), Percent-Block Minimum Expected, Require Remarks, Approver roles, Cash Variance Pending Account; open-till alerts L1 / L2 / L3. |
| Variance Case | J.7 | Close Policy: Waiting for Cashier / Plant Manager / Head of Operations / Head of Finance (hours), Open-case digest time, Cashier Recovery / Overage Suspense / Shortage Write-Off accounts, Critical thresholds. |
| Cash handover and Bank Deposit | M.1 | Close Policy: Most Cash a Plant May Hold Back, Working Days to Resubmit a Rejected Slip. |
| Receipt cancellations | M.4 | Close Policy: Finance Response Time, Deputy for Cancellation Requests, Weekly Finance Review Day. |
| Missing daily stock check | M.6 | Close Policy: Missing Stock Check Cases From, Missing Stock Check: Hours Before Head of Operations. |
| Plant readings and daily stock check | Part N | Close Policy: Tolerance (kg per plant per day), or % of kg dispensed; Missing Stock Check settings. |
| Supplier receipts, inter-outlet transfers and their cases | Part A | Company: Transit Variance Threshold %, Auto-Approve Bulk, Emergency Override Cap, cutoff hours. Close Policy: IT Variance and Transit-Loss accounts. Procurement Policy: PO ladder, GIT Stale Threshold. |
| Prices | Part B | Pricing Policy: master switch (tier price at the till), Flag-threshold % on bulk uploads, new-item price gate. Fixed rules H.7 (zero-price block, approved price routes). |
| Trip costing | Part D | Logistics Costing Policy: master switch, settlement before close, accounts, route rates. |

### H.1 Sungas Close Policy

Month-end close gates: what must be clean before a period can be closed and how POS cash differences are tiered.

**Who may change it:** Accounts Manager, System Manager. **Read-only:** Accounts User.

| Setting | Live value | What it does at the plant | Process (manual section) | Who it affects |
|---|---|---|---|---|
| Warn Threshold (Absolute, NGN) | NGN 5,000.00 | A shortage of this much or more: the cashier must type a reason before the close saves. | Till close (J.6) | Cashier |
| Warn Threshold (Percent of Expected) | 0.5% | Same, measured as % of the shift's expected total (only on shifts at or above the Percent-Block Minimum). | Till close (J.6) | Cashier |
| Block Threshold (Absolute, NGN) | NGN 50,000.00 | A shortage of this much or more: the close still saves, the difference is held in Cash Variance Pending and a Variance Case opens (Cashier -> Plant Manager -> Head of Operations). | Till close (J.6) -> Variance Case (J.7) | Cashier, Plant Manager, Head of Operations |
| Block Threshold (Percent of Expected) | 2% | Same as the Block amount, measured as % of expected (only on shifts at or above the Percent-Block Minimum). | Till close (J.6) -> Variance Case (J.7) | Cashier, Plant Manager, Head of Operations |
| Percent-Block Minimum Expected (NGN) | NGN 50,000.00 | The % limits (reason, case, Head of Finance) only apply to shifts whose expected total is at least this; smaller shifts use the NGN limits only. 0 = % limits apply to every shift. | Till close (J.6) | Cashier |
| Critical Threshold (Shortage Absolute, NGN) | NGN 100,000.00 | A shortage of this much or more: the Variance Case also needs the Head of Finance after the Head of Operations. | Variance Case (J.7) | Head of Finance |
| Critical Threshold (Percent of Expected) | 2% | Same, as % of expected (with the same minimum-expected floor). | Variance Case (J.7) | Head of Finance |
| Critical Threshold (Overage Absolute, NGN) | NGN 50,000.00 | An overage of this much or more also goes to the Head of Finance. | Variance Case (J.7) | Head of Finance |
| Require COO Sign-off on Critical Variance | Off | **Not in use** -- not read today (only named in an e-mail text). Critical cases stop at the Head of Finance; switching this on does not add the COO. | Variance Case (J.7) | COO |
| Overage Warn Threshold (Absolute, NGN) | NGN 5,000.00 | An overage of this much or more: the cashier must type a reason. | Till close (J.6) | Cashier |
| Overage Block Threshold (Absolute, NGN) | NGN 50,000.00 | An overage of this much or more: a Variance Case opens. | Till close (J.6) -> Variance Case (J.7) | Cashier, Plant Manager, Head of Operations |
| Require Remarks When Variance Exceeds Warn Threshold | On | On = the reason at the warn level is compulsory. Off = optional. | Till close (J.6) | Cashier |
| Cashier Recovery Account (Shortage) | 2608 - Cash Suspense - Cashier Recovery - SCL | Case outcome 'Charge the cashier' posts here -- the cashier owes this amount. | Variance Case (J.7) | Cashier, Finance |
| Overage Suspense Account | 6224 - Cash Overage Suspense - SCL | Case outcome 'Keep as overage' posts here. | Variance Case (J.7) | Finance |
| Shortage Write-Off Account | 9246 - Cash Shortage - Written Off - SCL | Case outcome 'Write off' (note required) posts here as an expense. | Variance Case (J.7) | Finance |
| Overage Time-Barred Income Account | 7205 - Cash Overage - Time-Barred Income - SCL | **Not in use** -- not read today -- no job yet moves old overages to income. | Variance Case (J.7) | Finance |
| Days Before Overage is Time-Barred | 30 | **Not in use** -- not read today (goes with the account above). | Variance Case (J.7) | Finance |
| Primary Approver Role | Accounts Manager | Only users with this role (or the secondary role) are offered in the 'Variance Approved By' box on the close form. The Variance Case itself uses fixed roles (Plant Manager, LPG Head of Operations, LPG Head of Finance). | Till close (J.6) | Approvers |
| Secondary Approver Role | LPG Head of Operations | Second role offered in 'Variance Approved By' (see above). | Till close (J.6) | Approvers |
| IT Variance Suspense Account | 2609 - Stock Variance In Transit Recovery - SCL | A plant receives an inter-outlet transfer short above the Transit Variance Threshold: the missing value is parked here until the Inter-Outlet Variance Case is resolved. | Inter-outlet transfer + IOVC (Part A) | Plant Managers, Head of Operations |
| IT Variance Write-Off Account | 8600 - COS - Transit Loss (LPG) - SCL | IOVC resolved as transit loss posts here (must be an expense account; the system moves it to 8600 if not). | Inter-outlet transfer + IOVC (Part A) | Head of Operations, Finance |
| IT Variance Employee Recoverable Account | 2610 - Staff Variance Recovery - SCL | IOVC or Transit Loss Case resolved as 'recover from staff': the named employee owes this. | Inter-outlet transfer + IOVC (Part A); Transit Loss Case (Part A) | Staff, HR, Finance |
| Transit-Loss Suspense Account | 1609 - GIT - Transit Loss - SCL | A supplier delivery arrives short at the plant: the missing value moves here and a Transit Loss Case opens. | Transit Loss Case (Part A) | Plant Manager, Head of Operations |
| Transit-Loss Write-off Account | 8600 - COS - Transit Loss (LPG) - SCL | Transit Loss Case resolved as Written Off posts here. | Transit Loss Case (Part A) | Head of Operations, Finance |
| Max Open Shift Age (Hours) Before Stale | 48 | **Not in use** -- not read today. Open-till alerts use L1 / L2 / L3 below. | Open till alerts (J.6) | - |
| Waiting for Cashier | 4 | The cashier has this many hours to give their statement on a Variance Case; then the cashier is reminded and the Plant Manager alerted. | Variance Case (J.7) | Cashier, Plant Manager |
| Waiting for Plant Manager | 24 | The Plant Manager has this many hours for the finding and outcome; then the Head of Operations is alerted. | Variance Case (J.7) | Plant Manager, Head of Operations |
| Waiting for Head of Operations | 24 | The Head of Operations has this many hours to approve; then the Head of Finance is alerted. | Variance Case (J.7) | Head of Operations, Head of Finance |
| Waiting for Head of Finance | 48 | The Head of Finance has this many hours on critical cases; then the COO is alerted. | Variance Case (J.7) | Head of Finance, COO |
| Open-case digest time (site time) | *(not set)* | Time the morning list of open Variance Cases (whose turn, how long, amounts held) goes to the Heads and COO. Not set = 08:00. | Variance Case (J.7); Morning briefing (Part G) | Heads, COO |
| Tolerance (kg per plant per day) | 2 | Daily stock check: a difference within the larger of this kg and the % below is OK; above it a stock difference case opens. | Daily stock check (N.2, N.3) | Plant Manager, Head of Operations |
| or % of kg dispensed (whichever is larger) | 0.1 | % of the kg dispensed that day (see the kg tolerance above). | Daily stock check (N.2, N.3) | Plant Manager, Head of Operations |
| Enable Stale Open Shift Escalation | On | On = a till left open (shift not closed) is chased by email at L1 / L2 / L3. Off = no chasing. | Open till alerts (J.6) | Plant Manager, Heads |
| L1 — Outlet Manager Threshold (hours) | 24 | Shift still open after this many hours: email to the Plant Manager. | Open till alerts (J.6) | Plant Manager |
| L2 — HOD Operations Threshold (hours) | 48 | ... after this many hours: Head of Operations added. | Open till alerts (J.6) | Head of Operations |
| L3 — HOD Finance Threshold (hours) | 168 | ... after this many hours: Head of Finance added. | Open till alerts (J.6) | Head of Finance |
| Enable Variance Approval SLA Escalation | On | **Not in use** -- belonged to the old close approval (removed in 0053). The Variance Case time limits above replace it. | Variance Case (J.7) | - |
| L1 — SLA Warning (hours) | 48 | **Not in use** -- see above. | Variance Case (J.7) | - |
| L2 — SLA Breach (hours) | 72 | **Not in use** -- see above. | Variance Case (J.7) | - |
| Cash Variance Pending Account (provisional suspense) | 2611 - Cash Variance Pending - SCL | At a Block or Critical close each payment type's difference is held here (cashier as party) until the Variance Case closes with one clearing entry. | Till close (J.6) -> Variance Case (J.7) | Finance |
| Weekly Finance Review Day | Monday | Day the weekly report of receipt cancellations by cashier goes to Finance (bank-matching exceptions will be added when R2 is built). | Receipt cancellations (M.4) | Finance, Heads |
| Finance Response Time for Cancellation Requests (Hours) | 0.5 | A cancellation request not answered by Finance in this many hours (checked 07:00-21:00) goes to the deputy and the Head of Finance. BA Rev 8 decision: 2 h. | Receipt cancellations (M.4) | Finance desk, deputy, Head of Finance |
| Deputy for Cancellation Requests | rasheed.obi@sungas.org | Who gets overdue cancellation requests together with the Head of Finance. | Receipt cancellations (M.4) | Deputy |
| Most Cash a Plant May Hold Back (NGN) | NGN 50,000.00 | Most a Plant Manager may leave in the safe when making a Bank Deposit; a reason is required and Finance + Heads are told. 0 = nothing may be held. | Cash handover / Bank Deposit (M.1, M.2) | Plant Manager, Finance |
| Working Days to Resubmit a Rejected Slip | 1 | After Finance rejects an unclear deposit slip, the Plant Manager must attach a clearer one within this many working days. | Cash handover / Bank Deposit (M.1, M.2) | Plant Manager, Finance |
| Missing Stock Check Cases From | *(not set)* | From this date, a plant that traded without a daily stock check gets a case. Empty = switched off (until plants record readings every day). | Missing stock check (M.6, N.2) | Plant Manager |
| Missing Stock Check: Hours Before Head of Operations | 12 | Hours before a missing-stock-check case goes to the Head of Operations. BA Rev 8 decision: 24 h. | Missing stock check (M.6) | Head of Operations |

### H.2 Sungas Procurement Policy

Purchase approval ladder: value thresholds for each approver and emergency rules.

**Who may change it:** System Manager. **Read-only:** LPG Head of Finance, LPG Head of Operations.

| Setting | Live value | What it does at the plant | Process (manual section) | Who it affects |
|---|---|---|---|---|
| Enable Procurement Policy | On | Master switch for the PO approval ladder and the GIT ageing check. Off = POs need no tier approval. | Purchase Order approval (Part A); Supplier receipt / GIT (Part A) | Purchasing, Heads |
| LPG Item Groups (comma-separated) | LPG | Item groups that count as LPG. A PO whose lines are all LPG uses the LPG ladder; anything else the Non-LPG ladder. | Purchase Order approval (Part A) | Purchasing |
| LPG Tier 2 Value Trigger (NGN) | NGN 16,000,000.00 | LPG PO of this value or more: Head of Operations + Head of Finance approve. 0 = tier off. | Purchase Order approval (Part A) | Head of Operations, Head of Finance |
| LPG Tier 2 Volume Trigger (kg) | 25000 | LPG PO of this many kg or more: Tier 2 (as above), even if the value is lower. | Purchase Order approval (Part A) | Head of Operations, Head of Finance |
| LPG Tier 3 Value Trigger (NGN) | NGN 100,000,000.00 | LPG PO above this value: Head of Operations + Head of Finance + COO. | Purchase Order approval (Part A) | COO |
| LPG Tier 3 Volume Trigger (kg) | 100000 | LPG PO above this many kg: Tier 3. | Purchase Order approval (Part A) | COO |
| Non-LPG Tier 2 Value Trigger (NGN) | NGN 1,000,000.00 | Non-LPG PO of this value or more: Central Procurement Lead + Head of Finance. | Purchase Order approval (Part A) | Purchase Manager, Head of Finance |
| Non-LPG Tier 3 Value Trigger (NGN) | NGN 15,000,000.00 | Non-LPG PO above this value: + COO. | Purchase Order approval (Part A) | COO |
| Head of Operations Role | LPG Head of Operations | Role that acts as Head of Operations in the ladder. | Purchase Order approval (Part A) | - |
| Head of Finance Role | LPG Head of Finance | Role that acts as Head of Finance in the ladder. | Purchase Order approval (Part A) | - |
| COO Role | COO | Role that acts as COO in the ladder. | Purchase Order approval (Part A) | - |
| Central Procurement Lead Role | Purchase Manager | Role that acts as Central Procurement Lead (Non-LPG ladder). | Purchase Order approval (Part A) | - |
| GIT Stale Threshold (Hours) | 72 | A supplier delivery still sitting in Goods in Transit (draft move to the plant not submitted) after this many hours opens a review task. 0 = off. | Supplier receipt / GIT (Part A) | Plant Manager, reviewer below |
| GIT Ageing Reviewer Role | LPG Head of Operations | Who gets that review task. | Supplier receipt / GIT (Part A) | Head of Operations |
| HO Procurement Cost Center | 70003 - Procurement - SCL | Cost centre put on supplier receipts into GIT and on the automatic move to the plant. | Supplier receipt / GIT (Part A) | Finance |
| PR Variance Threshold (%) | 5 | **Not in use** -- not read today -- a supplier receipt that differs from its PO is not flagged by this %. Short deliveries are caught at the plant by the Transit Loss Case. | Supplier receipt / GIT (Part A) | - |

### H.3 Sungas Pricing Policy

Price governance: master switch, change-request rules, bulk-upload limits and below-cost protection.

**Who may change it:** Accounts Manager, LPG Head of Finance, System Manager. **Read-only:** none.

| Setting | Live value | What it does at the plant | Process (manual section) | Who it affects |
|---|---|---|---|---|
| Pricing Policy Enabled | On | Master switch. Off = the till stops applying the approved tier price (LPG sells at the price-list rate) and the new-item price gate is off. The till zero-price block (H.7) stays on regardless. Keep On. | Price changes (Part B); Make a sale (J.3) | Cashiers, Pricing, Stock |
| Flag-threshold (% change vs current rate) | 15% | Bulk Price Upload: a row whose new price differs from the current price by more than this % is marked Flagged and cannot go for approval without a written justification. The Head of Finance approves or rejects. | Price changes (Part B) | Pricing, Head of Finance |
| Block-threshold (% change vs current rate) | 30% | **Not in use** -- kept on the screen by design but no longer used -- there is no second approval level above the Head of Finance. | Price changes (Part B) | - |
| Require Consultation Record on every bulk upload | On | **Not in use** -- the consultation requirement was removed by decision (Pricing-B, Feb 2026); switching it on demands nothing. | Price changes (Part B) | - |
| Block Item enablement until an approved tier row exists | On | On = an item cannot be switched on until an approved price tier exists for it (no unpriced items at the till). | Price changes (Part B); Stock available now (Part K) | Stock / Item master, Pricing |
| Minimum acceptable margin % | 5% | **Not in use** -- not read today (margin check not built). | Price changes (Part B) | - |
| Maximum acceptable margin % | 60% | **Not in use** -- not read today (margin check not built). | Price changes (Part B) | - |
| Enable daily Margin Band Exception cron (P-9) | Off | **Not in use** -- the daily margin check is not built. | Price changes (Part B) | - |
| LPG PCR SLA (minutes during trading hours) | 30 | **Not in use** -- not read today -- pending price change requests are not escalated by time. | Price changes (Part B) | - |
| Trading hours start (WAT) | 13:50:32.949141 | **Not in use** -- not read today. The value on screen is wrong (a time stamp, not a trading hour) -- correct it before it is used. | Price changes (Part B) | - |
| Trading hours end (WAT) | 13:50:32.949383 | **Not in use** -- not read today. Same wrong value as above. | Price changes (Part B) | - |
| Expected captures per day for LPG market price | 4 | **Not in use** -- not read today (no pricing KPI report uses it). | Price changes (Part B) | - |

### H.4 Sungas Logistics Costing Policy

IAS 2 freight in stock cost: trip costing, inbound freight, own-truck rate cards and fleet cost accounts.

**Who may change it:** LPG Head of Finance, System Manager. **Read-only:** Accounts Manager, LPG Head of Operations.

| Setting | Live value | What it does at the plant | Process (manual section) | Who it affects |
|---|---|---|---|---|
| Enable Logistics Cost Capitalisation | On | Master switch. On = standard haulage is added to stock moves and trips need cost settlement. Configure the accounts first. | Trip costing (Part D) | Logistics, Finance |
| Require Cost Settlement Before Trip Close | On | On = a dispatched trip cannot be force-closed until Finance has settled its costs. | Trip costing (Part D); Trip closing (Part E) | Logistics, Finance |
| Logistics Cost Clearing Account | 2990 - Logistics Cost Clearing - SCL | Every trip cost (hauler invoice, driver claim, diesel) is coded here first, never straight to P&L. | Trip costing (Part D) | Finance |
| Freight Accrued (Hauliers) Account | 6225 - Freight Accrued - Hauliers - SCL | Hauler freight not yet invoiced is credited here at settlement; the hauler's invoice clears it. | Trip costing (Part D) | Finance |
| Unproductive Haulage Account | 9003 - Unproductive Haulage - SCL | Cost share of kg returned, retained on board or lost. | Trip costing (Part D) | Finance |
| Haulage Variance Account | 9004 - Haulage Variance - SCL | Actual delivered cost minus standard haulage, charged to the source plant. | Trip costing (Part D) | Finance, source Plant Manager |
| Fallback Standard Haulage Rate (per kg) | NGN 0.00 | Rate used when a route is not in Route Rates and the trip has no agreed rate. 0 = no haulage on unlisted routes. | Trip costing (Part D) | Finance |
| HQ Operations Cost Center | 70004 - Operations - SCL | Unproductive haulage caused by an HQ dispatch decision is charged here. | Trip costing (Part D) | Head of Operations |
| Inbound Freight Enabled | Off | On = supplier freight on Purchase Receipts is added to stock cost. Off = freight fields ignored. | Trip costing (Part D); Supplier receipt / GIT (Part A) | Purchasing, Finance |

**Route Rates** (19 row(s)) -- Standard haulage per kg for each plant-to-plant route. Process: Trip costing (Part D); Inter-outlet transfer + IOVC (Part A).

| From Outlet | To Outlet | Rate per kg | Distance (km) |
|---|---|---|---|
| Aseese - SCL | Osi-Otta - SCL | NGN 10.68 | 0 |
| Aseese - SCL | Pedro - SCL | NGN 9.39 | 0 |
| Aseese - SCL | Bolade - SCL | NGN 8.36 | 0 |
| Aseese - SCL | Ikeja - SCL | NGN 6.57 | 0 |
| Aseese - SCL | Oworo - SCL | NGN 7.59 | 0 |
| Aseese - SCL | Mafoluku - SCL | NGN 6.42 | 0 |
| Ikeja - SCL | Bolade - SCL | NGN 2.03 | 0 |
| Aseese - SCL | Maba - SCL | NGN 5.43 | 0 |
| Aseese - SCL | Sefu - SCL | NGN 2.31 | 0 |
| Aseese - SCL | Iju-Otta - SCL | NGN 13.91 | 0 |
| Aseese - SCL | Ebutte - SCL | NGN 3.57 | 0 |
| Aseese - SCL | Ijoko - SCL | NGN 10.89 | 0 |
| Aseese - SCL | Itele - SCL | NGN 10.43 | 0 |
| Ekehuan - SCL | Upper Mission - SCL | NGN 3.80 | 0 |
| Ekehuan - SCL | Okhuoromi - SCL | NGN 3.51 | 0 |
| Ekehuan - SCL | Idokpa - SCL | NGN 6.72 | 0 |
| Ekehuan - SCL | Idowina - SCL | NGN 9.12 | 0 |
| Ekehuan - SCL | Asaba - SCL | NGN 41.80 | 0 |
| Ekehuan - SCL | Bulk Sales Benin - SCL | NGN 25.00 | 0 |


**Own-Truck Market Rates** (0 row(s)) -- Market freight rates for own trucks on inbound trips. Process: Trip costing (Part D).

*(no rows yet)*


**Fleet Cost Accounts** (0 row(s)) -- Accounts used to cost own-fleet trips. Process: Trip costing (Part D).

*(no rows yet)*


### H.5 Sungas Settings

General app settings (delivery stop types).

**Who may change it:** System Manager. **Read-only:** none.

| Setting | Live value | What it does at the plant | Process (manual section) | Who it affects |
|---|---|---|---|---|
| Default Pick Up Item | *(not set)* | **Not in use** -- not read today. | - | - |
| Default Pick Up Item Name | *(not set)* | **Not in use** -- not read today. | - | - |

**Delivery Stop Type** (0 row(s)) -- When a Delivery Trip is made from a Delivery Note or Sales Order, each stop gets the stop type listed here for that document type. No rows today = stops get no type. Process: Delivery Trips (ERPNext).

*(no rows yet)*


### H.6 Company-level thresholds (SUNGAS COMPANY LIMITED)

Approval and automation thresholds stored on the Company record. **Who may change it:** System Manager, Accounts Manager.

| Setting | Live value | What it does at the plant | Process (manual section) | Who it affects |
|---|---|---|---|---|
| Auto-Approve Bulk (kg) | 2000 | A plant stock request (inter-outlet) up to this many kg is approved automatically; above it the Head of Operations approves. | Plant stock requests + loading schedule (Part A, Stage 4) | Plant Managers, Head of Operations |
| Emergency Override Cap /PM /month | 3 | How many emergency requests a Plant Manager may self-approve per month (each needs a reason and Head of Operations sign-off within 24 h). | Plant stock requests + loading schedule (Part A, Stage 4) | Plant Managers, Head of Operations |
| Preliminary Cutoff Hour | 15 | Approved requests before this hour go on today's loading schedule; after it, tomorrow's. | Plant stock requests + loading schedule (Part A, Stage 4) | Plant Managers, Logistics |
| Hard Lock Hour | 17 | Hour the loading schedule locks. | Plant stock requests + loading schedule (Part A, Stage 4) | Logistics |
| Truck Roll Hour (FIXED) | 20 | **Not in use** -- not read today. | Plant stock requests + loading schedule (Part A, Stage 4) | - |
| Escalation After (min) | 30 | **Not in use** -- not read today. | Plant stock requests + loading schedule (Part A, Stage 4) | - |
| Auto Create Referral For New Customers | Off | On = POS Awesome creates a referral code for each new customer. | POS Awesome customers (Part C) | Cashiers |
| Final Customer Offer | *(not set)* | Offer given to the customer who was referred (POS Awesome referral). | POS Awesome customers (Part C) | Cashiers |
| Primary Customer Offer | *(not set)* | Offer given to the customer who referred. | POS Awesome customers (Part C) | Cashiers |
| Referral Campaign | *(not set)* | Campaign the referral offers belong to. | POS Awesome customers (Part C) | Cashiers |
| Transit Variance Threshold % | 0.5% | Inter-outlet transfer received short by more than this %: the receipt needs Head of Operations sign-off and an Inter-Outlet Variance Case opens. At or below: the loss posts to 1609 automatically. | Inter-outlet transfer + IOVC (Part A) | Plant Managers, Head of Operations |

### H.7 Built-in rules (fixed in the system)

These are not on a settings screen; changing them needs a patch.

| Rule | Setting | What it does | How to change |
|---|---|---|---|
| Zero-price block at the till | Always on (Patch 0026) | Any POS sale line at price 0 is refused. Returns are allowed. | Code change only |
| Transit-loss cases | System-opened only (Patch 0024) | A case can only come from a short outlet receipt with its stock clearing; nobody can create one by hand. | Code change only |
| Variance case overdue alert | 13 days (Patch 0023) | Open transit-loss / branch-transfer cases older than 13 days alert Head of Ops and Head of Finance daily. | Code change only |
| Branch-transfer write-off account | 8600 - COS - Transit Loss (LPG) | IOVC write-offs must post to an expense account (P&L), never to 1609. | Code change only |
| Selling price changes | Approved routes only (Patch 0028) | Price tiers and selling prices can only change via an approved Price Change Request or Bulk Price Upload; direct edits, imports and deletions are refused; automatic price creation from typed rates is off. | Code change only |
| Policy change log | Last 24 hours, heads only (Patch 0028) | Every change to a policy screen is recorded (who, when, old -> new) and listed in the heads' morning briefing. | Code change only |
| Morning briefing | 07:00 Africa/Lagos daily | Managers get a bell + email: approvals, tasks, Yesterday / MTD / same days last month / YTD sales and losses, items in stock with no price. | Code change; untick per user with 'No morning briefing' |
| Losses % of sales alert | 2% (red) | Plants at or above 2% losses-to-sales show red in the briefing; losses with no sales are always red. | Code change only |
| Briefing recipients | HoO, HoF, Plant Mgr, Purchase Mgr, Accounts Mgr, Stock Mgr, COO | Plant managers see their own plant; everyone else sees every plant plus the company total. | Code change only |
