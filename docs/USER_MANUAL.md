# Sungas ERPNext Operations Manual

> **Version:** v1.3.1 — December 2026 (adds §12.7 LMD receipt price, §12.8 draft invoices)
> **Audience:** Cashiers, Outlet Managers, Sales Managers, Approvers (Plant Manager / Head of Sales / Head of Operations / Head of Finance), Accountants, Inventory Officers, System Administrators.
> **Scope:** Daily operations, POS Awesome, pricing tier engine + price change request workflow, sequential variance approval workflow (Wave D-1), variance JE handling, FIRS receipt compliance, role-based access. Covers everything live in production as of the date above. Roadmap items are explicitly flagged in §13.

> **UAT scripts and task lists:** [UAT_END_TO_END.md](UAT_END_TO_END.md), [UAT_PAYROLL.md](UAT_PAYROLL.md), [ROLE_TASK_LISTS.md](ROLE_TASK_LISTS.md).

> **Bank & POS reconciliation:** the complete guide (who does what, daily timeline, R1–R4, cases, Plant Day Close, tracking, Monday pack) is in **[RECONCILIATION.md](RECONCILIATION.md)**. §12.15–12.20 below are the patch-by-patch notes.

---

## 1. Roles & What They Can Do

| Role | Outlet Scope | POS | Closing Shift | Approve Variance | Notes |
|---|---|---|---|---|---|
| **LPG POS User** (Cashier) | Own outlet only | Sell, open shift, attempt close | Can edit own draft; can submit only if variance is below block threshold OR an approver has signed off | ❌ | E.g. Peace @ Ikeja |
| **LPG Plant Manager** | Own outlet only | View own outlet | Can review draft (Wave D will gate this formally) | ❌ (Wave D will add: first signoff for hard variance) | 21 users currently |
| **LPG Head of Operations** | All outlets | Read across | Approve hard-variance shifts | ✅ | E.g. Femi |
| **LPG Head of Finance** | All outlets | Read across | Approve hard-variance shifts | ✅ | 3 users |
| **LPG Head of Sales** | All outlets | Read across | View only | ❌ | |
| **Accounts Manager** | All outlets | — | Approve + create/cancel | ✅ | |
| **System Manager** | All | All | Anything | ✅ | Emergency override |

> **Outlet scoping** is enforced via `permission_query_conditions` + a `has_permission` hook on POS Opening Shift, POS Closing Shift, POS Invoice, and Sales Invoice. The hook resolves a cashier's outlet from User Permissions; if none are set, it falls back to the `POS Profile User` child table assignments. Owners of a document always retain access to it (so a cashier never loses access to her own shift).

---

## 2. POS Awesome — How to Use

POS Awesome is the front-of-house selling tool. It replaces the standard ERPNext POS screen with a tablet-friendly interface tuned for high-throughput LPG retail.

### 2.1 Logging In

1. Open `https://sungasmis.v.frappe.cloud/posawesome` (mobile/tablet friendly).
2. Sign in with your work email.
3. You'll be taken to the POS Profile selector. **You only see POS Profiles you're assigned to** (your outlet only; see §6 for the scoping logic).
4. Pick a POS Profile (e.g. `POS - Ikeja`) → click **Open Shift** if you don't have one open already.

### 2.2 Opening Cash Voucher

1. Enter the cash balance you start the day with (in the **Balance Detail** table — Cash, POS, Transfer rows pre-populated from the POS Profile).
2. Click **Submit Opening Voucher**.
3. POS Awesome flips to the selling screen.

> **Important:** A user can have **multiple opening shifts** open simultaneously if they cover more than one POS Profile (e.g. an Outlet Manager covering two registers at the same outlet). The variance/closing rules apply independently to each shift.

### 2.3 Selling Workflow

**A. Pick the customer**

- Top right has the Customer selector. Start typing the customer name or phone number — POS Awesome searches across name, phone, email, and tax ID.
- If the customer is new: click **+ New Customer**, fill name + phone + Customer Group (Retail / Commercial / Distributor / Bulk) + Territory (the outlet's territory). Customer Group + Territory determine the price tier (see §3).
- Walk-in retail customers default to the configured "Walk-In Customer" record on the POS Profile.

**B. Add items**

- Search box: type item name, item code, or scan a barcode. Click an item card to add to the cart.
- Item categories are shown as tabs (LPG Cylinder Filled, LPG Cylinder Empty, LPG Bulk, Accessories).
- **Quantity** can be edited inline in the cart. Press the input → tap up/down arrows or type directly.
- **Rate** is auto-populated from the LPG Outlet Price Tier matrix (see §3) based on the customer's Customer Group + Territory. **Cashiers cannot override rates** unless the POS Profile has "Allow Rate Change" enabled.

**C. Discounts**

- Two discount mechanisms are available, depending on POS Profile config:
  - **Line-level discount** (per item): click the percentage icon next to the item in the cart.
  - **Invoice-level discount**: in the cart summary at the bottom, expand "Additional Discount" → choose Percentage or Amount.
- All discount lines are logged on the POS Invoice for audit. Roles without discount permission see the field disabled.

**D. Payment**

- Click **Pay** at the bottom of the cart.
- Choose Mode of Payment (Cash / POS / Transfer / cheque if enabled on the profile).
- **Partial payments / split tender** are enabled across all 22 POS profiles — you can split a single invoice across multiple MoPs. Just enter the amount paid in each row; the dialog shows the remaining balance live.
- Click **Submit Payment** → invoice generates → FIRS-compliant receipt prints (see §5).

**E. Held / Saved Carts**

- During selling: click the **Hold** icon to park the current cart and start a new one (useful when a customer steps away to fetch their cylinder).
- Held carts are listed in the left side panel. Click to resume.
- Held carts persist across browser refresh but are user-scoped to your session.

**F. Returns / Refunds**

- Click **Search Invoice** (top toolbar) → find the original invoice by number or customer.
- Click **Return** → enter quantities to return → submit.
- Returns are created as a separate POS Invoice with negative quantities, linked to the original. Cash is refunded via the original Mode of Payment.
- **Authority:** Returns above the configured threshold (default ₦20,000) require Outlet Manager approval — the dialog will block the cashier and prompt for a manager PIN. *(This is roadmap — currently any LPG POS User can process a return; will be tightened in Wave D-6.)*

**G. Closing the shift** — see §4.

### 2.4 Keyboard Shortcuts (Desktop POS)

| Shortcut | Action |
|---|---|
| `Ctrl+P` | Open Pay dialog |
| `Ctrl+H` | Hold current cart |
| `Ctrl+N` | New customer |
| `Ctrl+F` | Focus item search |
| `Esc` | Close any open dialog |

### 2.5 Offline Behaviour

POS Awesome assumes a live connection. There is **no offline mode** in the current deployment — outlets must have working internet. If the connection drops:

1. Don't refresh. The cart in memory is preserved.
2. Once internet returns, click **Sync** (cloud icon at the top right) to flush any queued invoices.
3. If a sale was rung up during the outage and never reached the server, retry once. If still failing, fall back to the Manual Sales Book *(roadmap — Phase 5.9)* and key it in later.

---

## 3. Pricing — LPG Outlet Price Tier Engine

LPG selling rates in Sungas are NOT set on the standard ERPNext Item Price doctype. They live in a **custom matrix** keyed on `(Item × Customer Group × Territory × Quantity Window)`.

### 3.1 Why a custom tier engine

The official Sungas price list (Pricelist.xlsx, 2026-02 revision) is structured as a matrix:

| Outlet group | Retail | Commercial | Distributor | Bulk |
|---|---|---|---|---|
| OGUN 1 (Maba / Sefu / Ebute / Aseese) | 1,350 | 1,300 | 1,160 | — |
| OGUN 2 (Itele / Iju-Ota / Osi-Ota / Ijoko) | 1,350 | 1,300 | 1,150 | — |
| LAGOS 1 (Ikeja / Oworo / Pedro / Bolade / Mafoluku) | 1,360 | 1,300 | 1,140 | — |
| RIVERS 1 (Eleme / Reclamation) | 1,380 | 1,350 | 1,180 | — |
| EDO 1 (Ekehuan / Upper Mission / Idowina / Idokpa / Okhuoromi) | 1,320 | 1,305 | 1,170 | — (Ekehuan: Bulk 1,200) |
| DELTA 1 (Asaba) | 1,365 | 1,365 | 1,180 | — |

Standard ERPNext Item Price (single rate per item or per Price List) can't express the territory dimension cleanly. The custom **LPG Outlet Price Tier** doctype does.

### 3.2 How the engine picks a rate

When a cashier adds an item to the cart, POS Awesome calls the tier resolver with:

- `item_code` (e.g. `LPG-REFILL`)
- `customer.customer_group`
- `customer.territory`
- `quantity` (for tier-bucketed pricing)

The resolver finds the **most specific enabled row** in `LPG Outlet Price Tier` that matches and whose `min_qty` ≤ quantity ≤ `max_qty` and whose `valid_from` … `valid_to` window covers today. If multiple rows match, the most recently modified wins.

If no tier row matches, the system falls back to the standard ERPNext Item Price (default Price List on the POS Profile) — but in practice every (item × customer_group × territory) combo in the matrix above has a seeded tier row.

### 3.3 Where to view / manage tier rows

- Desk URL: `/app/lpg-outlet-price-tier`
- Filter by Item, Customer Group, or Territory to find specific rates.
- Each row has: `enabled`, `min_qty`, `max_qty`, `rate`, `currency`, `valid_from`, `valid_to`, `notes`.
- **Do not edit tier rows directly in production.** Use the Price Change Request workflow (§3.5) so the approval chain captures the decision.

### 3.4 Bulk seeding / one-shot upload

Two paths exist for bulk loading:

**A. Script-based (used during initial rollout):**

The seed script lives at `apps/posawesome/scripts/seed_all_lpg_tier_rates.py` on the bench. It encodes the price matrix above in Python and idempotently upserts each row. Run with:

```bash
bench --site sungasmis.v.frappe.cloud execute \
  "exec(open('apps/posawesome/scripts/seed_all_lpg_tier_rates.py').read())"
```

The script:
- Diagnoses available Customer Groups + Territories first
- Honours alias mappings (e.g. "Ebute" = "Ebutte")
- Reports skipped / created / updated rows per combo
- Preserves the protected `(LPG-REFILL, Retail, Pedro) = NGN 3,000` test row unless `PROTECT_PEDRO_RETAIL_TEST = False`
- Commits + clears the cache at the end

**B. ERPNext Data Import (ad-hoc):**

- Go to `/app/data-import/new`
- DocType = `LPG Outlet Price Tier`
- Action = Insert New Records *or* Update Existing Records
- Download the template, fill in `item_code`, `customer_group`, `territory`, `min_qty`, `max_qty`, `rate`, `currency`, `valid_from`, `valid_to`, `enabled`
- Upload → click **Start Import**.

> Either method bypasses the Price Change Request approval flow. Use them only for the **initial load** or for bulk corrections approved out-of-band (e.g. company-wide reprice signed off by the MD). Day-to-day price moves should go through §3.5.

### 3.5 Price Change Request (PCR) Workflow

For ongoing price changes, use the **LPG Price Change Request** doctype (`/app/lpg-price-change-request`). It enforces a 3-step approval before any tier row is touched.

**Workflow states:**

```
Draft  →  Pending Head of Sales  →  Pending Head of Finance  →  Approved  →  (auto-upserts tier)
```

**Naming:** `PCR-####` (auto-incremented).

**Step-by-step:**

1. **Requester** (typically Plant Manager or Sales rep) creates a new PCR:
   - `item_code` (e.g. `LPG-REFILL`)
   - `customer_group` (Retail / Commercial / Distributor / Bulk)
   - `territory` (specific outlet, e.g. Ikeja)
   - `current_rate` (auto-filled from the existing tier row, if any)
   - `proposed_rate`
   - `min_qty` / `max_qty` (quantity tier window — defaults 0 / 0 means "any qty")
   - `valid_from` / `valid_to` (date window the new rate is active)
   - `reason` (text justification — required)
   - `supporting_docs` (attach LPG supplier price update, market survey, board memo, etc.)
2. Set workflow state to **Pending Head of Sales** → Save. The system stamps `plant_manager = <you>` and `plant_manager_approved_on = now`.
3. **Head of Sales** reviews the request in their inbox notifications. If approved, advance to **Pending Head of Finance**. The system stamps `head_of_sales = <user>` and timestamp.
4. **Head of Finance** reviews. If approved, advance to **Approved**. The system stamps `head_of_finance = <user>` and timestamp.
5. On submit (state = Approved), the controller **automatically upserts the matching LPG Outlet Price Tier row** with the new rate + qty window + validity dates. The new tier name is back-linked on the PCR via `created_tier` for audit.
6. POS Awesome picks up the new rate on the next cart add (cache TTL ≈ 30 s).

**Rejection / re-loop:**

- At any stage the reviewer can set state back to **Draft** with a comment. The requester revises and re-submits.

**Audit trail:**

- The doc captures who approved at each stage with a timestamp — see the **Workflow** section of the PCR record.
- The created tier row's `notes` field contains: `Updated by PCR PCR-XXXX on YYYY-MM-DD (was NGN X,XXX.XX)`.

### 3.6 Removing / disabling a tier

To stop using a tier row (e.g. discontinue a discount):

1. Either open the **LPG Outlet Price Tier** row directly (System Manager only) and untick `enabled`, **OR**
2. Raise a PCR with `proposed_rate` = the new "back to standard" rate and let the workflow run.

The recommended path is (2) — keeps the audit chain intact.

---

## 4. Cashier Daily Operations (Variance Handling)

### 4.1 Opening a Shift

1. Log into POS Awesome at `https://sungasmis.v.frappe.cloud/posawesome`.
2. Select your POS Profile (e.g. `POS - Ikeja`). You will only see profiles you are assigned to.
3. Enter opening cash → **Submit Opening Voucher**.
4. Begin selling.

### 4.2 Selling (Cash, POS, Transfer, Partial Payments)

- Add items, set quantities, choose customer.
- **Rates are auto-applied from the LPG Outlet Price Tier matrix** (see §3). Cashiers cannot manually override rates unless the POS Profile permits it.
- **Partial payments (split tender) are enabled** across all 22 POS profiles. You can split a single invoice across Cash + POS + Transfer in any combination.
- Submit invoice. A FIRS-compliant receipt is generated.

### 4.3 Closing a Shift

1. Click **Close Shift**.
2. Enter the closing cash, POS, and transfer amounts as counted.
3. Fill **Variance Remarks** if you observe any difference between expected and counted. **Remarks are required** if your variance is at warn level or higher (≥ ₦5,000 for shortages, ≥ ₦10,000 for overages by default).
4. Click **Submit Closing Shift**.

**What happens depending on the variance size** (defaults; thresholds are configurable in *Sungas Close Policy*):

| Variance Band | Shortage Trigger | Overage Trigger | What happens |
|---|---|---|---|
| **None** | < ₦5,000 | < ₦10,000 | Shift submits, no remarks required |
| **Warn (soft)** | ₦5,000 – ₦49,999 | ₦10,000 – ₦99,999 | Shift submits with **mandatory remarks**. Variance JE auto-posted |
| **Block (hard)** | ₦50,000 – ₦99,999 OR ≥ 2 % when shift ≥ ₦500,000 | ₦100,000 – ₦199,999 OR ≥ 2 % when shift ≥ ₦500,000 | Submit is **blocked**. Draft is saved, awaiting approver. See §5 |
| **Critical** | ≥ ₦100,000 OR ≥ 3 % when shift ≥ ₦500,000 | ≥ ₦200,000 OR ≥ 3 % when shift ≥ ₦500,000 | Same as Block today; Wave D-1 will route this through HOD Finance + optional COO sign-off |

> The percentage rules only kick in for shifts whose expected total is ≥ ₦500,000 (the `block_pct_min_expected` floor). This prevents tiny shifts from getting blocked over a 4 % variance that is immaterial in absolute terms.
>
> **All four threshold sets are editable** in `/app/sungas-close-policy` — including the new `variance_critical_abs`, `variance_critical_pct`, and `variance_critical_abs_overage` fields.

### 4.4 Shift Sealing After a Blocked Close (Path B)

When the close hits the block or critical tier, the variance approval workflow starts AND **the opening shift is sealed**. The cashier on that shift **cannot ring up any more sales** until the variance is approved (or rejected). The Path B protocol from the operations spec requires:

> *"The shift is sealed pending investigation. Outlet remains operational through one of three mechanisms..."*

When the sealed cashier tries to make a sale, they get a hard error:

> *"This opening shift is SEALED pending variance approval (closing shift POSA-CS-26-XXXXXX is currently in workflow state 'Pending Plant Manager', severity 'block'). No further sales can be rung up on this till until the variance is approved (or rejected) by the relevant manager."*

The till stays sealed until the workflow reaches **Approved** (auto-submits the closing shift) or **Rejected** (cashier can Reopen and revise).

### 4.5 Outlet Continuity Options (Path B fallbacks)

When a till is sealed, the outlet keeps trading via one of:

- **B.1 Different cashier login (preferred, available today):** another cashier on the same outlet opens a fresh shift under their OWN login. POS Awesome supports multiple opening shifts per POS Profile from different users.
- **B.2 Regional Backup POS Profile (Phase 5.8 — not yet built):** a shared `POS - Backup - <Region>` profile that points to the same warehouse but ledgers separately. Used when the dedicated cashier is unavailable.
- **B.3 Manual Sales Book (Phase 5.9 — not yet built):** pre-numbered triplicate receipts, batch-keyed within 24 hours.

Until B.2 and B.3 ship, the only operational fallback is B.1.

---

## 5. Hard-Variance Approval Workflow (Path B — Sequential)

When variance crosses the block or critical threshold, the shift enters the **Variance Approval Workflow** — a sequential, role-based pipeline visible at the top of every draft shift.

### 5.1 Workflow states

```
Draft → Pending Plant Manager → Pending HOD Operations → [Pending HOD Finance] → [Pending COO] → Approved → Submitted
                                                                              ↓
                                                                          Rejected (back to cashier)
```

- **Block (Hard)** variance routes: Plant Manager → HOD Operations → Approved
- **Critical** variance routes: Plant Manager → HOD Operations → HOD Finance → Approved

Every state stamps a signature audit row (`plant_manager_signed_by`/`signed_on`, `hod_ops_signed_by`/`signed_on`, etc.) — visible in the **Variance Approval Workflow** section of the form (collapsible, permlevel 1 — read-only for cashiers).

### 5.2 What the cashier sees

When submit is blocked, two messages appear in sequence:

1. **Block message:** *"Variance of NGN X,XXX.XX exceeds the block/critical threshold and requires approval via the sequential workflow (Plant Manager → HOD Operations → …). Save the draft and have the approvers act on it from /app/pos-closing-shift/POSA-CS-26-XXXXXX before re-submitting."*
2. **Draft confirmation** from POS Awesome.

The opening shift stays open; the cashier resumes sales.

### 5.3 What each approver does

Each approver gets the draft in their **Pending Workflow** inbox.

1. Open the draft from `/app/pos-closing-shift?workflow_state=Pending%20Plant%20Manager` (or filter by your role's state).
2. Review variance + cashier's remarks at the top.
3. Click the workflow button at the top of the form:
   - **Plant Manager:** Approve → advances to *Pending HOD Operations*
   - **HOD Operations:** Approve (block) → advances to *Approved* ; or Escalate to Finance (critical) → advances to *Pending HOD Finance*
   - **HOD Finance:** Approve → advances to *Approved* ; or Escalate to COO (if policy flag set) → advances to *Pending COO*
   - **COO (System Manager):** Approve → advances to *Approved*
4. **Or click Reject** at any stage — fills `rejection_reason`, returns the doc to *Rejected* state. The cashier can **Reopen** it from *Rejected* → *Draft* to edit and resubmit.

When the workflow reaches **Approved**, the doc auto-submits (Frappe Workflow's `doc_status=1` mapping). `on_submit` then fires `post_variance_journal`, which auto-creates the variance Journal Entry (see §6).

### 5.4 Override path (legacy single-approver)

For backwards compatibility / admin override, the legacy single-approver path still works: if a user holding any of the configured `approver_roles` populates `variance_approved_by` directly on the draft and submits, the workflow is bypassed. **Use this only for emergencies** — the audit trail is weaker.

### 5.5 Warn-band (Path A — soft variance)

Warn-band shifts do NOT enter the workflow. They submit directly **with mandatory remarks**. The Outlet Manager signature (`outlet_manager_signed_by`) can be captured but is not enforced today (Wave D-4 will tighten this).

---

## 6. Variance Journal Entries (Auto-Posted)

Whenever a closing shift submits with non-zero variance, a Journal Entry is automatically posted with the following structure:

### 6.1 Shortage (cash short)

| Account | Dr | Cr | Party |
|---|---|---|---|
| **Cashier Recovery (e.g. 2608)** | abs(variance) | — | Employee = cashier's Employee record |
| Cash – \<Outlet\> – SCL | — | abs(variance) | — |

The party tag means the unrecovered cash is tracked against the specific cashier and can be deducted from payroll (or formally written off) by HR.

### 6.2 Overage (cash over)

| Account | Dr | Cr | Party |
|---|---|---|---|
| Cash – \<Outlet\> – SCL | abs(variance) | — | — |
| **Overage Suspense (e.g. 6224)** | — | abs(variance) | — |

### 6.3 JE Remark

Every auto-posted JE includes a full audit trail in `user_remark`:

```
Cash Shortage JE auto-posted by Sungas Close Policy hook.
POS Closing Shift: POSA-CS-26-0000011
Outlet: POS - Ikeja    Cashier: peace.effiong@sungas.org
Variance: NGN -69,000.00
Approved by: femi.lee@sungas.org
Cashier remarks: missing cash
```

The JE name is back-linked to the Closing Shift via the read-only `variance_je` field, so the auditor can pivot either direction.

### 6.4 Configuration

The accounts and policy are stored on the **Sungas Close Policy** single doctype:

- Navigate to `/app/sungas-close-policy`.
- Set `cashier_recovery_account` and `overage_suspense_account` (per-company defaults — currently mapped to SCL).
- Set `approver_roles` (one role per line).
- Tune thresholds (`warn_abs`, `block_abs`, `warn_abs_overage`, `block_abs_overage`, `warn_pct`, `block_pct`, `block_pct_min_expected`).
- Toggle `require_remarks_on_variance` (default ON).

> **Only System Managers should edit this doctype.** It is the single source of truth for all variance enforcement.

---

## 7. FIRS-Compliant Receipts

### 7.1 What's printed

Every POS receipt produced from POS Awesome includes:

1. The mandatory **`RECEIPT`** label above the invoice number (FIRS requirement).
2. **Company TIN** (printed once, in the header).
3. A dedicated **0 % VAT** tax line, rendered explicitly even when the amount is ₦0.00. This is a FIRS-2025 requirement: zero-rated supplies must show the tax line, not omit it.
4. Items list with quantities and totals.
5. Mode-of-payment breakdown with partial-payment support.
6. Cashier and outlet at the footer.

### 7.2 Brand overrides

| Outlet | Brand | TIN | Notes |
|---|---|---|---|
| All Sungas LPG outlets (Ikeja, Ebute, Lekki, etc.) | **Sungas** logo + HQ address | SCL TIN | Default print format |
| **Itele** | **Bobo Gas** wordmark, no Sungas logo, Itele address | Bobo Gas TIN | Custom print format override applied automatically when POS Profile = Itele |

### 7.3 0 % VAT Item Tax Templates

The following Item Group hierarchies have a 0 % VAT Item Tax Template attached (so the FIRS line renders correctly):

- LPG Cylinder (Empty)
- LPG Cylinder (Filled)
- LPG Gas (Bulk)
- LPG Accessories

The same template is attached to all POS Profiles via the `taxes` child table, so it applies automatically to all POS invoices.

> If you add a **new** LPG-related Item Group, attach the existing 0 % VAT Item Tax Template manually (or re-run the `attach_zero_vat_tax_templates.py` script).

---

## 9. Inventory Operations — Purchase, Transfer, GIT, Stock Adjustment

> **⚠️ Status: NOT YET BUILT — on roadmap.** The team is currently operating these flows manually (either via standard ERPNext stock doctypes without Sungas-specific controls, or out-of-system). The customisations listed below are scheduled for Wave D-7 onward. This section documents the **target design** so finance + ops can review and confirm before build.

### 9.1 Inventory Purchase (Goods Receipt from Supplier)

**Target flow:**

1. Procurement creates **Purchase Order** (PO) — standard ERPNext.
2. When goods arrive at the outlet, the Inventory Officer creates a **Purchase Receipt** referencing the PO.
3. Purchase Receipt requires:
   - Plant Manager signature (count + condition confirmation)
   - Auto-comparison vs PO quantity → flag any shortfall
4. On submit → stock is increased in the outlet warehouse + a stock ledger entry posts.
5. Supplier Invoice is matched later (3-way match: PO ↔ Receipt ↔ Invoice).

**Approval gate (planned):** Receipts with >5 % qty variance vs PO require HOD Operations sign-off before submit.

**Status:** Standard ERPNext Purchase Receipt is usable today. Sungas-specific approval gate + variance flag = **roadmap (Wave D-7)**.

### 9.2 Inventory Transfer (Inter-Outlet, Single-Step)

**Target flow:**

1. Sending outlet creates **Stock Entry** of type **Material Transfer**.
2. Source warehouse + target warehouse selected (both must belong to same Company).
3. On submit → stock moves immediately from source to target.

**Approval gate (planned):** Transfers above a configurable value/qty threshold (e.g. 50 cylinders) require Plant Manager + HOD Operations approval before submit.

**Use case:** Short-distance same-day transfers where physical receipt at the target outlet is immediate (e.g. one Lagos outlet to another).

**Status:** Standard ERPNext Stock Entry is usable today. Approval gate = **roadmap (Wave D-7)**.

### 9.3 Goods in Transit (GIT — Two-Step Transfer)

**Target flow:**

GIT is required when a transfer spans more than a few hours (e.g. Lagos → Ogun, or any cross-state move). Stock should NOT count in the destination outlet until physically received.

1. Sending outlet creates **Stock Entry** of type **Material Transfer (In Transit)**.
   - Source warehouse: e.g. `Stores - Ikeja`
   - **In-Transit warehouse:** a dedicated warehouse per region (e.g. `GIT - Lagos`) — created during initial setup.
   - Target warehouse: e.g. `Stores - Itele`
2. On submit → stock moves Source → In-Transit. The destination outlet does **not** see it in their stock yet.
3. When the truck arrives at the destination outlet, the Inventory Officer there creates a follow-up **Stock Entry** of type **Material Receipt** referencing the first Stock Entry.
4. On submit of the receipt entry → stock moves In-Transit → Target. Destination outlet now sees the stock.

**Reconciliation:** Stock sitting in any `GIT - <region>` warehouse for > 48 hours flags an audit item. *(Planned automation: Wave D-7.)*

**Status:** ERPNext supports In-Transit warehouse natively — needs initial setup (creating GIT warehouses per region) + Sungas wrapper for the audit-trail and 48h flag = **roadmap (Wave D-7)**.

### 9.4 Stock Adjustment (Reconciliation / Damaged / Missing)

**Target flow:**

For inventory differences discovered during count (cylinders missing, damaged, expired, found):

1. **Routine cycle counts:** create a **Stock Reconciliation** entry — list items + actual counted qty per warehouse. ERPNext computes the difference and posts a JE to the Stock Adjustment account.
2. **Damaged / write-off:** create a **Stock Entry** of type **Material Issue** against the damage/scrap warehouse. Requires photographic evidence attached.
3. **Found / overage on count:** **Material Receipt** entry against the original outlet warehouse, with explanation.

**Approval gate (planned):**
- Stock variance ≤ configured threshold (e.g. 2 cylinders or NGN 30k): Plant Manager + Outlet Manager.
- Stock variance > threshold: HOD Operations + HOD Finance (per spec). Above critical threshold (e.g. 10 cylinders): COO sign-off.

**Status:** Standard ERPNext Stock Reconciliation + Stock Entry are usable today. Sungas-specific routing per the spec = **roadmap (Wave D-8)**.

### 9.5 Stock Custodian Tagging (recommended even pre-Wave D)

For every outlet warehouse, configure:

- **Default Cost Center** (so stock GL entries hit the outlet's P&L)
- **Allow to be edited only by:** Plant Manager + Inventory Officer of that outlet (use Custom DocPerm)

This guardrail prevents accidental cross-outlet stock entries even while the full approval workflow is being built.

---

### 9.6 Stock Available Now — no overselling across channels (patches 0067 / 0068, posa-0048)

A till receipt moves no stock until the till closes (the receipts are then posted as one Sales Invoice). So during the day:

> **Available now = recorded stock − till sales not yet closed** (returns are not counted back until the close).

Every channel now uses this one figure:

| Where | What it checks | What the user sees when short |
|---|---|---|
| **Till (POS Awesome)** — item tile and quantity limit | Available now (refreshes after each receipt) | Quantity is capped at what is available |
| **Till receipt save** (server) | Available now; two tills selling the last kg at once wait for each other | *"Not enough LPG Refill: 100 available now (1,000 recorded less 900 sold today and not yet closed). Reduce the quantity."* |
| **Delivery Note, Sales Invoice that moves stock, Stock Entry** (incl. LMD deliveries and transfers) | Available now at the source plant | *"LPG-REFILL at Ikeja - SCL: 400 needed, 300 available now (1,000 recorded less 700 sold at the till and not yet closed)"* |
| **Till close** | Recorded stock must cover the shift's sales | Close stops with *"Till close stopped: stock short"*; Plant Manager + Finance get a bell. Fix the stock (receive the truck / correct the count), then close again. |

**Not checked (by design):** returns; plants where *Allow Negative Stock* is on; a receipt made **offline** and sent more than 10 minutes later (the sale has happened — the till close check and the daily stock check catch any gap).

**Where to look**

- Report **Stock Available Now** (Plant, Item, Recorded, Sold at Till Not Yet Closed, Available Now) — My Plant and Ops Command shortcuts. Plant Managers see only their own plants.
- Card **LPG Available Now** (kg, LPG-REFILL) on My Plant and Ops Command.
- The Ops Command cards *Network Tank Volume*, *GIT Inter-Outlet*, *GIT Supplier to Outlet* and the *Tank Volume by Outlet* chart now read the real LPG item (`LPG-REFILL`); before 0067 they read `BULK-LPG`, which does not exist, and showed 0.

## 10. Outlet Scoping (Who Sees What)

### 10.1 Cashiers

A cashier (LPG POS User) sees, in any list view (POS Opening Shift, POS Closing Shift, POS Invoice, Sales Invoice):

- Only documents whose POS Profile matches one of their assigned profiles.
- Documents they themselves authored (owner-bypass), even if profile isn't in their scope.

Scope is resolved in this order:

1. Explicit **User Permission** rows (`allow = POS Profile`).
2. Implicit via **POS Profile User** child table (if no explicit User Permission exists). This safety net prevents fail-closed denials for cashiers whose User Permission rows were never seeded.

### 10.2 Cross-outlet roles (exempt from scoping)

The following roles see ALL outlets:

- System Manager
- Accounts Manager
- LPG Head of Operations
- LPG Head of Sales
- LPG Head of Finance
- HR Manager
- POS Manager / Sales Manager / Auditor

### 6.3 Adding a new cashier to an outlet

1. Create the User in Desk.
2. Assign the role **LPG POS User**.
3. Open the relevant POS Profile (e.g. `POS - Ikeja`) → **Applicable Users** child table → add the user.
4. (Recommended) Also seed an explicit User Permission row: User Permission → New → user=…, allow=POS Profile, for_value=POS - Ikeja, apply_to_all_doctypes=1.
5. User logs out and back in.

> Steps 3 and 4 are belt-and-braces. Either alone is sufficient under current scoping; both together is the cleanest setup.

---

## 11. Configuration Reference

### 11.1 Sungas Close Policy (Single)

`/app/sungas-close-policy`

| Field | Default | Purpose |
|---|---|---|
| `warn_abs` | 5,000 | Shortage warn threshold (NGN) |
| `block_abs` | 50,000 | Shortage block threshold (NGN) |
| `critical_abs` | 100,000 | Shortage critical threshold (NGN) — escalates to HOD Finance + optional COO |
| `warn_abs_overage` | 10,000 | Overage warn threshold (NGN) |
| `block_abs_overage` | 100,000 | Overage block threshold (NGN) |
| `critical_abs_overage` | 200,000 | Overage critical threshold (NGN) |
| `warn_pct` | 0.5 % | Soft variance pct |
| `block_pct` | 2 % | Hard variance pct |
| `critical_pct` | 3 % | Critical variance pct |
| `block_pct_min_expected` | 500,000 | Min shift size before pct rules apply |
| `require_remarks_on_variance` | ON | Force remarks at warn band+ |
| `approver_roles` | LPG Head of Operations, Accounts Manager, LPG Head of Finance, System Manager | Who can unblock |
| `cashier_recovery_account` | 2608 | Where shortages debit |
| `overage_suspense_account` | 6224 | Where overages credit |

### 11.2 Custom DocPerm rows (POS Closing Shift)

| Role | permlevel | Read | Write | Create | Submit |
|---|---|---|---|---|---|
| LPG Head of Operations | 0 | ✅ | ✅ | ❌ | ❌ |
| LPG Head of Operations | 1 | ✅ | ✅ | ❌ | ❌ |

Permlevel-1 wraps the `variance_approved_by` and `variance_je` fields so only approvers can edit/clear them.

### 11.3 Custom fields on POS Closing Shift

| Field | Type | Permlevel | Purpose |
|---|---|---|---|
| `variance_remarks` | Long Text | 0 | Cashier's explanation |
| `variance_approved_by` | Link (User) | 1 | Set by approver |
| `variance_je` | Link (Journal Entry) | 1 | Back-link to auto-posted JE |

---

## 12. Troubleshooting

### 12.1 Cashier sees "Not allowed via controller permission check"

**Cause:** Their POS Profile assignment is missing from both User Permission and POS Profile User child table.

**Fix:** Add them to the POS Profile's **Applicable Users** table. After the next page load (or logout/login), they have access via the implicit-scope fallback.

### 12.2 Cashier submits a shift with variance but no JE was posted

**Cause 1:** `cashier_recovery_account` (or `overage_suspense_account`) isn't set on Sungas Close Policy for the company in question.

**Fix:** Set it. Then either re-trigger submission or post the JE manually (one-off).

**Cause 2:** The Cash MoP on the POS Profile has no default account for the company.

**Fix:** Open Mode of Payment → Cash → Accounts table → ensure a row exists for the company with the right Cash GL account.

### 12.3 Approver dropdown shows all users (not just approver-role users)

**Cause:** Client script didn't load (browser cache).

**Fix:** Hard refresh (Ctrl+Shift+R). If still wrong, check `sungas/public/js/pos_closing_shift.js` is deployed.

### 12.4 Draft disappeared after a blocked submit

**Cause:** Custom `submit_closing_shift` override isn't being called — Frappe is hitting the upstream POS Awesome endpoint directly.

**Fix:** Verify `hooks.py` contains:
```python
override_whitelisted_methods = {
    "posawesome.posawesome.doctype.pos_closing_shift.pos_closing_shift.submit_closing_shift":
        "sungas.overrides.pos_closing_shift_api.submit_closing_shift",
}
```
Then `bench restart` and try again.

### 12.5 "Not enough stock" on a delivery, invoice or transfer, but the stock report shows plenty

**Cause:** The till has sold that stock today and has not closed yet. Recorded stock still includes it.

**Fix:** Open **Stock Available Now** for the plant. Reduce the quantity, or post the delivery after the truck is received / the till closes.

### 12.6 "Till close stopped: stock short"

**Cause:** The shift's sales are more than the recorded stock — usually a supply truck not yet received in the system, or a back-dated count that lowered stock.

**Fix:** The Plant Manager receives the outstanding Stock Entry / Purchase Receipt (or Finance corrects the count). The cashier then closes again. Nothing is lost: the receipts stay as they are until the close goes through.

### 12.7 LMD till receipts (POS Profiles "LMD - Ikeja", "LMD - Oworo") — patches 0069, posa-0049

**What it is:** Last-Mile Delivery posts here. Each rider trip is a POS Opening Shift (user `lmd-bot@sungas.org`), each delivery a POS Invoice (PO No = LMD order code; rider and trip in Remarks), each trip close one POS Closing Shift → one consolidated Sales Invoice. Squad pays into **1442 - GTBank Squad Holding**, ALAT into **1443 - Wema ALAT Holding**.

**Differences from a shop till:** an LMD receipt is never refused for stock — the gas is already delivered and paid. If it is above stock available now, the Plant Manager and Finance get a bell "Stock case at Ikeja" and should receive the outstanding stock. LMD receipts show **Filled** (not Awaiting Fill): the cylinder was filled and QA/QC passed before dispatch, so they do not appear on the filler screen.

**Do not** cancel or edit LMD receipts by hand; LMD shows each one on **Admin → LMD till in ERPNext** and retries failed ones.

**Tills (Dec 2026):** `LMD - Ikeja` and `LMD - Oworo`. Only `lmd-bot@sungas.org` should sell on them — walk-in sales belong on the plant's own `POS - <plant>` till.

**Receipt price = the price the customer paid (posa-0049).** LMD quotes from the LPG Outlet Price Tier at the moment the customer is priced; that is the sale price, even if the tier changes before delivery. Each LMD line carries **LMD Paid Rate**, and the receipt carries **LMD Priced At (Territory)**, **LMD Priced From** and **LMD Paid At**. On an `LMD - ` till the line keeps the paid rate when that rate *was* the tier price of that territory at some moment between quote and payment (checked against the tier's change history). So:
- a price change after payment does not change the receipt — no discount line, no Finance case;
- a cross-plant delivery (e.g. Oworo-priced order delivered by an Ikeja rider) posts on the rider's trip till (`LMD - Ikeja`, the plant the cylinder left) at the Oworo price;
- only a paid rate ERPNext never had in that window prices at today's tier; LMD then balances the receipt to the amount paid (a Grand Total discount or uplift with the note "price paid honoured") and raises a Finance case **ERP price changed after payment** (LMD desk → Payment cases & refunds → **Mark reviewed**).

**One receipt per order.** A failed submit leaves one draft that LMD reuses on the next retry (since 28 Nov). A receipt the owner has replaced is listed on the LMD order; LMD will not post again until that receipt is cancelled in ERPNext.

### 12.8 Draft POS Invoices that never completed (patch 0070)

A **Draft** POS Invoice posts nothing — no sale, stock or money — and the till close ignores it. Typical sources: a sale parked/held at the counter and never finished; a double click that saved a draft just before the real receipt; an LMD receipt whose submit was refused (the draft stays until deleted).

**Who can delete drafts:** System Manager, LPG Head of Finance, Accounts Manager, LPG Plant Manager (patch 0070). ERPNext never deletes a submitted invoice — cancel it first (System Manager / Administrator). Before deleting a counter draft, the store confirms whether the customer paid; if so, complete the sale instead.

### 12.9 Variance cases: a Plant Manager sees only her plant's (patch 0071)

**Inter-Outlet Variance Case:** a Plant Manager sees a case when her plant is the source or the destination. **Transit Loss Variance Case:** when her plant is the destination. Cases assigned to her or raised by her stay visible. Heads of Operations, Finance and Sales, Accounts Manager, Stock Manager, COO, Internal Control and System Manager see all cases. The *Variance Cases* count on **Sungas My Plant** follows the same rule.

---

### 12.10 Reconciliation: Rev 8 decisions (patch 0072)

- **Cash handover (patch 0073):** each till close (shop, LMD rider, field officer) creates a *Cash Handover* (Sungas Cash Lodgement). The Plant Manager counts the cash handed to him, enters **Cash Received** and submits: the cash moves from the till to cash held. A shortfall is alerted as a **handover SHORTAGE** against the cashier (Heads, Plant Manager, cashier).
- **Bank Deposit (patch 0073):** the Plant Manager banks the cash he holds with one *Sungas Bank Deposit* -> **Get cash not yet banked** (any number of handovers and days). He may hold back up to **₦50,000** (Close Policy *Most Cash a Plant May Hold Back*) with a reason; Finance and the Heads are told, it shows in the 08:00 briefing and is carried into the next deposit. Finance matches the draft bank posting to the statement and submits it -> the deposit and its handovers show *Banked*.
- **Cash deposit agent:** on the Bank Deposit, *Lodged Through* = Cash deposit agent requires the agent's name, phone and deposit reference (no fee field).
- **Deposit slip:** on the Bank Deposit, up to 5 MB (else "Retake the photo"); larger than 1600 px is reduced. Finance presses **Reject slip** (status *Slip Rejected*); the Plant Manager presses **Attach new slip** within 1 working day, else the Heads are alerted.
- **Deadlines:** a handover not confirmed by the next working day reminds the Plant Manager; cash received but not banked: reminder after 1 working day, Heads after 2.
- **Cashier unavailable / refused to sign:** after 48 hours the Plant Manager, his deputy or the Treasury desk records it, with a witness; the lock (any till) lifts.
- **Cancellation requests:** pending past 2 hours (07:00-21:00) -> deputy + Head of Finance; shown on the till close (no block); POS terminal / transfer receipts need the reversal or refund reference to approve; weekly report by cashier on the review day.
- **Low tank:** trading-day average (sales, no supply received), last 14 checks; alert on the change from above to below the reorder level.
- **Missing stock check:** from *Missing Stock Check Cases From* (Close Policy), a plant that traded without a check gets a case (*Result: Missing*) for the Plant Manager; Head of Operations after 24 hours; listed in the 08:00 briefing. No block.
- **Settings (Sungas Close Policy):** Weekly Finance Review Day (Monday), cancellation response hours (2) and deputy, slip resubmit working days (1), missing-check start date and escalation hours (24).
- **Go-live checklist:** Finance confirms only till rounding posts to *7206 - Cash Rounding Income*; then switch the till rounding to it.

---

## 13. Known Gaps vs. Full Spec (Build Roadmap)

The following items from the agreed operations protocol are **not yet implemented** and are tracked for upcoming waves:

### Wave D (next sprint)
- **D-1: Sequential workflow doctype** for POS Closing Shift: Draft → Plant Manager → HOD Ops (Hard) → HOD Finance (Critical / Path B) → Submitted, with optional COO sign-off.
- **D-2: Open Shift Age escalation scheduler** — Brevo emails at 24h (cashier + Outlet Manager), 48h (HOD Ops + HOD Finance, with audit comment on shift doc), 7d (MD + Internal Audit, suspend shift creation on profile).
- **D-3: 48h SLA timer** from variance detection — auto-escalate to Path C investigation track if HOD Finance hasn't acted.
- **D-4: Outlet Manager signature field** on Path A (soft variance), and **COO sign-off field** at the top of the approval chain.
- **D-5: Annex T-07 worksheet doctype** — structured variance documentation (replaces free-text `variance_remarks` for hard variances).
- **D-6: Returns / refund approval gate** in POS Awesome — manager PIN above configurable threshold (currently no enforcement; any cashier can refund).
- **D-7: Inventory Purchase / Transfer / GIT routing** — Sungas-specific approval gates on Purchase Receipt, Stock Entry (Material Transfer + In-Transit). See §9.
- **D-8: Stock Adjustment routing** — Plant Manager / HOD Ops / HOD Finance / COO gates per variance band on Stock Reconciliation + Stock Entry (Material Issue). See §9.4.

### Wave E (Path C — Suspected Fraud)
- HOD Finance freezes Outlet Bank Deposit privilege (flag on outlet record).
- HR removes cashier POS access automatically.
- COO email ping within 4h.
- Internal Audit case auto-opened.

### Phase 5.8 / 5.9 (Continuity)
- **POS - Backup profile per region** (B.2 fallback selling channel).
- **Manual Sales Book doctype** with pre-numbered serial entries (B.3 last-resort selling channel).

### Phase 9 (Period Close)
- **Month Close Pack workflow**: Draft → HOD Finance → Head of Internal Control (review) → COO (approved) → Locked.

### Other
- **Stock Recon Unit Variance** routing → HOD Operations + HOD Finance approval gate (covered by D-8 above).
- **Customer Facing Screen** (dual-screen display for POS Awesome).
- **GIT 48h audit flag** — automated email if any region's In-Transit warehouse holds stock for > 48 hours.

---

## 14. Quick Reference — URLs

| Purpose | URL |
|---|---|
| POS Awesome (cashier UI) | `/posawesome` |
| Pending closing shifts (approvers) | `/app/pos-closing-shift?docstatus=0` |
| Close Policy configuration | `/app/sungas-close-policy` |
| LPG Outlet Price Tier matrix | `/app/lpg-outlet-price-tier` |
| Price Change Requests (PCR) | `/app/lpg-price-change-request` |
| Stock Entries | `/app/stock-entry` |
| Stock Reconciliation | `/app/stock-reconciliation` |
| Purchase Receipts | `/app/purchase-receipt` |
| Recently posted variance JEs | `/app/journal-entry?title=%25Cash%20Sho%25` |
| User Permissions (scoping admin) | `/app/user-permission` |
| Role list | `/app/role` |

---

## 15. Support & Escalation

- **POS / variance issues:** Contact your Plant Manager first. If unresolved within 4 hours, escalate to HOD Ops (Femi).
- **Pricing issues / tier disputes:** Head of Sales first, then HOD Finance.
- **Stock / inventory issues:** Plant Manager → HOD Operations.
- **Account / ledger issues:** HOD Finance.
- **System / config issues:** System Administrator.
- **Suspected fraud:** Follow Path C protocol — COO must be informed within 4 hours.

---

*End of Manual v1.1. Generated from the current Sungas deployment state. Sections 1–8 and 10–12 document live functionality; §9 documents the inventory operations design (not yet built); §13 lists the roadmap. Next revision (v1.2) will land with Wave D-1 (sequential workflow + escalation scheduler).*

## 12.12 Approvals: how you are told (Patch 0078)
- Anything waiting for you appears first on your home page: **Waiting for My Approval** (count card + report, oldest first: what, document, status, how long it has waited).
- When something needs you, you get a **bell**, an **e-mail** and a **WhatsApp** message (WhatsApp only if your mobile number is on your Employee record). This covers price uploads / requests, leave, expense claims, payroll, purchase receipts, variance and stock check cases, cash handovers to confirm, cash to bank, bank deposits to match, rejected deposit slips and receipt cancellation requests.
- Routine alerts (unfilled receipts expired / escalated, missing plant readings) come as **one summary per day** listing every receipt or plant, so approvals are not pushed out of the bell.
- **08:00 briefing (Patch 0079):** starts with *Waiting on you over 24 hours*. Heads of Operations, Finance, Sales and HR and the COO also get *All approvals waiting over 24 hours, and who holds them*.

## 12.13 Payroll: duplicate-staff check and payslip e-mails (Patch 0080)

- When a Payroll Entry has its staff loaded, the system checks every person in the run against all active staff.
  If two records share a **mobile number, NIN, BVN or bank account**, the form shows a **red banner**, a pop-up
  listing the records (numbers masked to the last 4 digits) and a comment. **Finance** (LPG Head of Finance,
  Accounts Manager) gets one bell + e-mail + WhatsApp per set of findings.
- It is a warning, not a block: HR merges the duplicate (Employee > Rename > Merge with existing) or removes it
  from the run, then Internal Control and the COO approve as usual.
- **Payslip e-mails: on/off switch.** Sungas Settings > *Payroll* > **Email payslips to staff** (OFF at start).
  ON: when payroll is approved and the salary slips are submitted, each staff member is e-mailed their payslip PDF
  (*Sungas Payslip* format, bank number masked) at their preferred e-mail. OFF: no payslip e-mails.
  Staff without an e-mail receive nothing. (The switch sets ERPNext's own Payroll Settings option.)

## 12.14 LMD delivery rates: LMD Delivery Pricing Rule (Patch 0081)

- Search **LMD Delivery Pricing Rule**. One rule per change, per plant (e.g. *Ikeja - SCL*), with *Effective from*.
- Rate card rows per vehicle (Bike = MDS, Tricycle = TDS): base fare, per road km, per traffic minute, minimum,
  each extra cylinder, ceiling (inside the coverage radius), payload and maximum cylinders, coverage km, and the
  floor costs (cost per km, wear per trip, purchase cost, depreciation) used on approved trips beyond the radius.
- Operations or Finance save the draft with a reason; the **Head of Finance** gets an approval alert and **submits**
  to approve (approver and date are stamped). Within 15 minutes LMD applies it as a new rule version
  (Desk > Plant & rules > Rule versions shows "ERPNext DPR-xxxxx approved by … on …"); *Applied in LMD on* is filled.
- To change rates: **Amend** the approved rule (or create a new one), set *Effective from*, and submit again.
  To go back, submit a rule with the earlier numbers, or switch back to an earlier version in LMD.
- A draft for Ikeja with the seed rates (effective 25 Dec 2026) is created by the update — check *Max cylinders*
  and *Payload* with the Head of Operations, then submit.



## 12.15 Bank & POS reconciliation registers (Patch 0082, Stage 1)

Finance workspace > Collection Accounts, Payment Channels, Payment Providers, Account Officers.

- **Collection Account**: every Sungas bank account, its type (Plant, Multi-plant, Central sweep, Non-plant), status (Active, Legacy, Retired) and plants. Loaded from Treasury's register **unconfirmed**; an orange note shows any query. Treasury checks bank, number, name and plants, then presses **Confirm account**. Changing the bank, number or name later clears the confirmation. Only the Head of Finance can set **Retired**, after writing what the last 90 days of credits showed.
- **Payment Channel**: every POS terminal and virtual account with its plant, provider, the account it settles into and the till (POS Profile). Pilot rule: one terminal per till; fill **Till** for each terminal.
- **Payment Provider**: agreed charge rate, settlement day (T+n), how and when the daily report arrives.
- **Account Officer**: one per plant, linked to the Employee record (the phone must be on the Employee record). Where it is blank, the desk role and the covering officer take the plant's cases.
- Role **Treasury and Plant Cash Control** works these registers and (from Stage 3) the reconciliation cases.


## 12.16 Importing statements and the card match (Patch 0083, Stage 2)

1. Finance workspace > **Statement Imports** > New. Choose **Bank statement** and the bank account, or **Provider report** and the provider (Squad for now). Attach the bank's export as .csv, .xlsx or .xls, save and press **Import**. Large statements run in the background; the form refreshes itself.
2. The result shows the first and last dates, the new lines and the lines already in the log. Importing the same or an overlapping file again adds nothing twice.
3. **Bank Events** lists every statement line with its kind (plant sweep, card settlement, Squad payout, transfer in, charge, …), the plant where it can be told, and the Session ID, terminal, virtual account and payer name read from the narration.
4. **Card Sales vs Provider** (R1) compares each till's ERPNext card payments per day with the provider's report for the terminal(s) linked to that till. Anything other than *Matched* needs attention: a difference, a terminal with no till linked, a till with no terminal, or a terminal not in the register.
5. For R1 to work: link each terminal to its till in **Payment Channels**, and set the card **Mode of Payment** on each provider in **Payment Providers**.


## 12.17 Reconciliation cases, refunds and unknown codes (Patch 0084, Stage 3)

**Matching runs every night** for the last 10 days, and on demand: Reconciliation Cases > **Run matching now**.

| Match | What is compared | A case opens when | Owner | Clear by | Escalates to |
|---|---|---|---|---|---|
| R1 | Till card sales vs provider report | Totals differ | Account officer | 2 working days | Head of Finance |
| R2 | Provider sales − agreed charges − logged refunds vs payout on the settlement day | Payout missing or short, or charge differs (1 working day after the settlement day) | Account officer | 3 / 5 working days | Head of Finance |
| R3 | Plant transfers in ERPNext vs credits (virtual accounts, provider report, Session ID digits or payer name) | Transfer with no credit / credit with no sale | Plant Manager / account officer | 1 / 5 working days | Head of Finance |
| R4 | Bank Deposit vs bank credit (teller number or agent reference, else the single credit of that amount within 3 days) | No credit or amount differs | Plant Manager | 1 working day | Head of Finance + Internal Control |

- Working a case: **I'm on it** → investigate → **Put up for approval** with a resolution and explanation. **A different Finance person approves** (or sends it back). Nobody can close a case they put up. A case clears itself when a later run finds the match.
- Cases appear in **Waiting for My Approval** and the morning briefing.
- **Provider Refunds**: log every refund released through a gateway (provider, amount, reference, released by, signed off by). R2 deducts it from the settlement. Refunds released and signed by the same person are flagged.
- **Transfer references**: on a POS Invoice paid by transfer, enter **Transfer: last 6 digits of Session ID** (from the customer's receipt) or the payer name. Both can be added after submit.
- **Codes Not in Register**: every terminal, virtual account and merchant number seen on statements or provider reports that is not in Payment Channels. Tick a row > **Add to register** with its plant (and till); past lines take the plant.
- Before R2 works for a provider: fill **settlement day** and **agreed charge rate**. R4 needs each collection account's **Bank account (GL)**. R3 uses each provider's **Transfer Mode of Payment**.


## 12.18 Reconciliation dashboard, legacy accounts and the Monday pack (Patch 0085, Stage 4)

- **Reconciliation Daily** (Finance workspace): one row per plant — open cases, overdue, awaiting approval, the oldest
  open case in days, open cases by match (R1 card, R2 payout, R3 transfer, R4 cash), total open differences, and
  unmatched bank credits. The note above the table lists any bank account or provider report **not imported up to the
  last working day**. Buttons: *Open cases*, *Send Monday pack now*.
- **Legacy Account Use**: transfers into Legacy or Multi-plant accounts in the chosen week, by payer, with the plants on
  the account. Customer Service uses it to ask frequent payers to switch to their plant's own virtual account.
- **Monday pack** (e-mail, Monday 08:00, to the Head of Finance, the Treasury and Plant Cash Control desk and Internal
  Control): 1 open cases by age (0-2, 3-5, 6-10, over 10 days) per exception; 2 overdue cases and who holds them;
  3 cases closed last week and every write-off with who put it up and who approved; 4 legacy / shared account use;
  5 refunds released and signed off by the same person; 6 statements or reports not yet imported.
- **Cashiers (POS Awesome posa-0054):** when a payment line is a transfer with an amount, the payment screen shows
  **Transfer: last 6 digits of Session ID** and **Transfer: payer name**. Type the last 6 digits from the customer's
  transfer receipt (or the payer's name if there is no Session ID). Optional; it lets the system match the bank credit.

- **Bank Balance chart (0085b):** the Finance page now shows **Sungas · Bank Balance** (all Naira bank accounts) instead
  of ERPNext's standard chart, which had no account and could not be edited. Collection Accounts are linked to their
  ERPNext bank ledger automatically where the ledger name carries the account number, or its last four digits when only
  one account ends with them; link the rest by hand (field *Bank account (GL)*) so cash deposits (R4) can be matched.

## 12.19 Who can see employee records (Patch 0086)
- Only **HR User**, **HR Manager** and **System Manager** can list, open or export other employees' records.
- Everyone else with the Employee role sees only **their own** Employee record (the one whose User ID is their login). The Employee list and report show just that one row.
- **Plant Managers** can still pick any employee by name in a dropdown (for example on a form). The dropdown shows only the ID and name, and they cannot open the record.
- Leave, attendance, expense claims and salary slips keep their existing per-person rules.
- If a staff member sees nothing under Employee, HR must set their login in the Employee record's **User ID** field.

## 12.20 Plant Day Close, import alert and Plant Manager scope (Patch 0087)
- **Plant Day Close:** each Plant Manager confirms yesterday from My Plant → **Close My Day**. Tick the confirmation, and add a note if you have an overdue reconciliation case. There is one close per plant per day, and it cannot be changed afterwards.
- **11:00:** Plant Managers who have not closed yesterday get a reminder. On working days, the Treasury desk and the Head of Finance get a list of bank accounts and provider reports not imported up to the last working day (including accounts never imported).
- **15:00:** if a Plant Manager still has not done Close My Day for yesterday, the Treasury desk and the Head of Finance get the list of those plants.
- **Reconciliation Daily** has a new **Day closed by PM** column, and Plant Managers can open the report (own plants only). The Monday pack has a new section: **6. Plant days not closed by the Plant Manager**.
- **Plant Managers now see only their own plants' reconciliation cases** (plus any case assigned to them) and day closes. Finance, Internal Control and the COO still see all.
- Full guide: [RECONCILIATION.md](RECONCILIATION.md).

## 12.21 Day Close Scorecard (Patch 0087a)
- Finance workspace → **Day Close Scorecard**. For any month it shows, per plant: the Plant Manager, the **on-time rate %**, days due, closed on time, late, not closed, closed by cover (Treasury / Head of Finance) and the average close time.
- **On time** means closed before **15:00 the next day**, the moment missing closes go to Finance. Counting starts from the first day close recorded on the system, so days before Plant Day Close went live are not counted as missed.
- The worst plants are listed first, with a bar chart. The **Plant Day Closes** button opens the individual closes.

## 12.22 Statement readers checked on real exports (Patch 0087b)
- Checked on December 2026 exports: Stanbic 0019677175, GTBank 0001830144 and Fidelity 5610049710. Every line is read and the running balance agrees line by line.
- Fidelity files have no account number, so pick the Collection Account carefully. Their month-first dates are handled. "REV/BT" reversals are no longer treated as sales credits.
- If a Stanbic or GTBank file shows a different account number from the one picked, the import fails and tells you which account the file belongs to.
- See RECONCILIATION.md §2a.

## 12.23 Own-account checks, tiers and e-mailed statements (Patch 0087c)
- Six new Treasury case types: **R5** statement gap, **R6** own-account transfer not received / plant sweep missing, **R7** payment out not in ERPNext, **R8** bank and ledger balances differ (weekly), **R9** own account not in register. Details: RECONCILIATION.md §3a.
- **Post every payment in ERPNext before or on the day it leaves the bank.** Otherwise R7 opens a case after 2 working days.
- Collection Accounts have **How often checked** (A Daily / B Weekly / C Monthly) and, for e-mailed statements, **Statement e-mail sender / subject**.
- Bank statements e-mailed to the **Bank Statements** mailbox are imported by themselves every 15 minutes.
- Plant sweeps no longer show as unmatched credits; they are paired with the plant account's debit when both statements are in.

## 12.24 WhatsApp alerts and approvals (Patches 0032, 0033, 0078 + LMD Direct Send)
- Every approval in ERPNext sends a bell, an e-mail and a **WhatsApp** message to the approver, if their mobile number is on their Employee record. This covers leave, expense claims, payroll, purchase receipts, POs, prices, variance and stock check cases, cash handovers, bank deposits and cancellations.
- From 22 Dec 2026 these go by WhatsApp **Direct Send**, so they arrive even if the approver has not messaged Sungas in the last 24 hours. Each has an **Open to approve** / **View details** button.
- **One-tap approval without logging in** works for **Purchase Orders, Price Change Requests and Bulk Price Uploads**. The link is personal, works once, expires after 24 hours and dies if the document moves on.
- Everything else (leave, expense, payroll, cases, deposits) opens the document in ERPNext, where the approver must log in.
- Status updates to the requester go by WhatsApp for prices, variance cases, POs and customer group requests.

## 12.25 Payment posting nudge (Patch 0087d)
- At **12:00 on working days**, Accounts Users and Accounts Managers get a bell and an e-mail. It lists every bank payment out (from imported statements) that has no Payment Entry or Journal Entry on the bank GL yet.
- Each line shows the account, the date paid, the amount, the narration and **the date it becomes an R7 case** (2 working days after payment).
- Post each one with the same amount and date. It drops off the list by the next day and never becomes a case.

## 12.26 The plant day: readings, stock check, cash handover and deposit (summary)
- **Day open reading** (Sungas Plant Reading, type *Day open*) before the first sale: every tank and every dispenser totaliser. Taken by the staff member on duty, **confirmed** by the Plant Manager (or the supervisor deputising).
- **Day close reading** (type *Day close*) after the last sale, in the same way.
- **Daily Stock Check** (Sungas Stock Check) compares the readings:
  - dispenser gap = kg dispensed by the meters vs kg sold on the tills;
  - tank gap = opening tank kg + kg received − kg out vs closing tank kg;
  - overnight gap = yesterday's close vs today's open.
  - The result is **OK** within the tolerance. Otherwise it is **Variance**, a case for the Plant Manager that goes to the Head of Operations if not resolved. A plant that traded with no check gets **Missing** (§12.10).
- **Cash handover** after each till close; the Plant Manager confirms the cash received (§12.10).
- **Sungas Bank Deposit** for the cash held, with the teller or agent reference and the slip (§12.10). The cash deposit check then matches it to the bank (Reconciliation Guide §3).
- **Close My Day** the next morning by 11:00 (§12.20).

## 12.27 Reconciliation case names on screen (patch 0087f)
Case screens, the Reconciliation Daily report, the Monday pack and alerts now show each check by its plain name instead of R1–R9:
- Card sales check
- Card payout check
- Transfer check
- Cash deposit check
- Statement gap check
- Own-transfer check
- Payment posting check
- Bank balance check
- Unknown account check

Each case reads *check: what is wrong*, for example "Cash deposit check: deposit missing or differs". When you run the migration, existing cases are renamed automatically. The list of all names is in the Reconciliation Guide §0.

## 12.28 Sungas Academy: training inside ERPNext (patch 0088)
The User Manual is now a set of courses in the **Frappe Learning** app, which is installed on the same site and uses the same login. Open it at **/lms/courses**.

**Courses:**
- ERP Basics for Everyone
- Cashier at the Till (POS Awesome)
- Plant Operations
- Pricing
- Finance and Reconciliation
- Last-Mile Delivery (LMD)
- HR and Payroll

Each course has chapters and lessons. Every lesson points to its section in this manual.

**Adding a video (kept inside ERPNext, private):**
1. Open the lesson and click **Edit**.
2. Click **+**, choose **Upload** and pick the video file.
3. Save.

The upload goes in pieces, so large files work, and it is stored as a **private** file: only signed-in staff can watch it. A copied link opens nothing for anyone who is not signed in.

**Recording tips:**
- MP4, 720p, 3–8 minutes per lesson, under 300 MB. The site limit is set to 500 MB.
- Record on a test customer, not a real one.
- Do not show bank details or staff pay in general lessons.

**Storage:** videos use the site's Frappe Cloud storage. Check *Site → Overview → Storage* each month. Move to an S3 / Cloudflare R2 add-on if it gets close to the plan limit.

The structure is created once and is never overwritten, so your edits and videos are kept. New courses, for example Safety, HSE or Customer Service, can be added under any category.

**How to button:** each lesson has a field **Show on screens**, for example `Stock Entry, posapp`. Any screen listed there gets a **How to** button that opens the lesson; on the POS page it is a round button at the bottom right.

**Installing the app (once, on Frappe Cloud):**
1. Bench → **Apps** → **Add App** → **Learning** (frappe/lms).
2. **Deploy**.
3. Site → **Apps** → **Install App** → **Learning**.

The next update builds the courses.

## 12.29 Stock transfer alerts between plants (patch 0089)
Each alert goes out three ways: the ERPNext bell, email and WhatsApp.
- **When stock is dispatched** (plant → Goods In Transit), the **receiving plant's** Plant Manager and secondary manager are told: *"Stock on the way to Itele: 3,000 Kg from Aseese"*. The alert links to the draft receipt they must count and Submit.
- **When it is received**, the **sending plant's** managers and the person who dispatched it are told how much arrived: *"Stock received at Itele: 2,950 of 3,000 sent from Aseese -- 50 short, a variance case is open"*.
- **Who gets them:** the managers are taken from the Warehouse fields *Outlet Plant Manager* and *Outlet Secondary Manager*. If a plant has neither, the Head of Operations is told instead.
- **WhatsApp** reaches only people whose Employee record has a mobile number.

Once the trip is fully received, Finance is told to settle the trip costs. This goes to users holding *LPG Head of Finance* or *Accounts Manager* (§12.24).

## 12.30 Receiving from another plant: own plant only, and the receipt time limit (patch 0090)
- **Own plant only:** a receipt from Goods In Transit can only be Submitted by the receiving plant's *Outlet Plant Manager* or *Outlet Secondary Manager*, as set on its Warehouse. Anyone else is refused with "Only Itele's Plant Manager or secondary manager can receive this stock", and the Head of Operations gets a bell, email and WhatsApp saying who tried.
  - The Head of Operations or COO can still receive on a plant's behalf; the Head of Operations is told.
  - Supplier deliveries (Purchase Receipt discharge) are not affected.
- **Receipt time limit:** set *Inter-Plant Receipt SLA (Hours)* on Sungas Procurement Policy. The default is 4 hours.
  - Past the limit, the receiving plant's managers get one reminder by bell, email and WhatsApp.
  - Past twice the limit, the Head of Operations is told.
  - This is checked every hour. Set the limit to 0 to turn it off.
- **Training:** Sungas Academy → Plant Operations → *Receiving stock from other plants* has the full steps (Aseese → Itele example).

## 12.31 Payroll: creating slips before approval, and bank upload only after (patch 0091)
- **Create Salary Slips on a draft payroll.** The approval workflow (HR → Internal Control → COO) hides ERPNext's own button, because that button would also submit the payroll. In Draft (or after a Rejection), HR now sees a blue **Create Salary Slips** button.
  1. Click Get Employees, then Save.
  2. Click **Create Salary Slips**. For more than 30 staff, the slips are made in the background; refresh after a minute.
  3. Click **Run Accuracy Check**, then forward.
- **Bank upload.** The **Bank Upload** menu appears only once the COO has approved, which submits the payroll, and only for the Head of Finance, an Accounts Manager or a System Manager. The server refuses anyone else, and any payroll not yet approved.
- **"Active with a salary structure but no slip" warnings:**
  - Before slips exist, every staff member shows this warning.
  - After the slips are made, the warnings that remain are staff who are left out of the payroll. Usually that is because they have a **Relieving Date** before the month but are still marked **Active**.
  - Set their Status to **Left** and the warning clears.

## 12.32 Payroll review sheet for Internal Control (patch 0092)
On a Payroll Entry that has salary slips, click **Review → Download Review Sheet**. It is available to HR, Internal Control, the COO and Finance, at any stage of approval. The Excel file has two sheets.
- **Slips:** one row per staff member.
  - Columns: branch, department, designation, joining and relieving dates, working and payment days, **every earning and deduction as its own column**, gross pay, total deductions, net pay, **last month's net, change and change %**, and **Flags**.
  - Flags are shaded:
    - Joiner;
    - Leaver;
    - Pro-rated;
    - Pay change of more than 10%;
    - No previous slip;
    - No bank account.
  - The header row is frozen and has filters. The TOTAL row recalculates when you filter.
- **Summary:** staff paid, gross, deductions and net; totals per earning and per deduction; staff, gross and net per branch and per department.

The file is saved privately on the Payroll Entry (Attachments), so the review has a record.

## 12.33 13th month: discretionary, off for 2026 (patch 0093a)
The 13th month is not mandatory, and it is **not being paid for 2026**. The *13th Month* line on the salary structure now has the formula **0**, so December slips show nothing for it.

The original rule is saved in a comment on the Salary Structure (Sungas Standard). It paid 1× base in December to eligible staff with 12 months' service who joined before August.

In a year the 13th month is approved:
1. The HR Manager pastes that formula back on the 13th Month row, which needs an amendment or a support patch.
2. Use *Eligible for 13th Month* on the Employee record to leave out individual staff.

## 12.34 Leave Allowance rules (patches 0093b, 0093c; staff handbooks)
- **When it is paid:** in the month of the employee's anniversary start date, from the first anniversary. Someone who joined on 3 Nov 2025 is paid in November 2026.
- **How much:**
  - **Junior staff (G4–G7):** 10% of annual basic.
  - **Senior staff (G1–G3):** ₦27,000 or 10% of annual basic, whichever is higher.
  - **No grade** (service providers): no allowance.
- **Annual leave days:** G1 20 days, G2 15 days, G3–G7 10 days. Leave is granted after 12 months' continuous service.

## 12.35 COO approval with draft slips (patch 0094)
Normally ERPNext only makes salary slips when the payroll is submitted. It refuses to submit if slips already exist ("Duplicate Entry: Salary Slip already exists for …"). With patch 0091, HR makes the draft slips before approval.

From 0094:
- Slips that belong to **this** payroll no longer block the COO's **Approve**.
- On approval the payroll is submitted and the existing slips are kept; they are not made again.
- Slips for the same dates in **another** payroll still block, as before, so no one is paid twice.

## 12.36 Rebuild Salary Slips and Leave Allowance Due (patch 0095)
**Rebuild Salary Slips.** On a payroll that is **Draft** or **Rejected**, HR can use **Review → Rebuild Salary Slips** after a fix, for example a salary rule, an assignment or a joining date.
- It deletes this payroll's draft slips and makes them again with the current rules, then leaves a note on the payroll.
- It is refused once the payroll is with Internal Control or the COO, or once any slip is submitted.
- Outside Draft and Rejected, **Get Employees** is hidden, so the staff list cannot change during review.

**Leave Allowance Due** (report, HR → Reports).
- Pick any date in a month. The report lists who has a Leave Allowance that month, with grade, junior or senior, anniversary date, years of service, monthly basic and the amount (§12.34), plus the total.
- On the **20th of each month**, HR Managers get next month's list by bell and email, so dates of joining and grades can be checked before payroll.

## 12.37 How Internal Control and the COO review draft payslips (patch 0096)
Internal Control and the COO can now open the payroll and every draft salary slip; they cannot change the slips.

To review:
1. Open the Payroll Entry from the bell, the email or the WhatsApp link, or from **Payroll → Payroll Entry**.
2. **Review → Download Review Sheet** gives one row per slip in Excel (§12.32). This is the quickest way to review.
3. Open **Connections → Salary Slip** for the list of slips. Click a slip to see its earnings and deductions, or use **Print** to see the payslip as staff will get it.
4. Use the **Salary Register** report (Payroll → Reports) with *Document Status = Draft* for an on-screen table of all slips.
5. Then **Actions → Approve** (COO) / **Forward** (Internal Control), or **Reject** with a reason.

Reviewers are no longer limited to their own payslip. Their link to their own employee record now only applies to the Employee list, which stays private (§12.19).

## 12.38 How payroll posts to the accounts (patch 0097; Requirements Brief 7.4A)
**One journal per payroll run**, made when the COO approves. It names no employee. Finance cannot edit it; a correction is a reversal and a new run.

| Dr / Cr | Account | What | Cost centre, Branch, Region |
|---|---|---|---|
| Dr | 9101 Salary and wages | Basic, allowances, leave allowance | the person's plant |
| Dr | 9107 Bonus | 13th month (nil for 2026) | the person's plant |
| Dr | 9247 Employer's Contribution – Pension | 10% of basic + housing + transport | the person's plant |
| Dr | 9108 NSITF – Exp | 1% of monthly pay | the person's plant |
| Dr | 9102 Medical insurance | company-paid HMO, if any | the person's plant |
| Dr | 9248 ITF – Exp | 1% of monthly pay (patch 0098) | the person's plant |
| Cr | 6212 PAYE (with **Tax State**) · 6211 Pension (staff 8% + company 10%) · 6209 NSITF · 6226 ITF – Payable · 6221 HMO · 6222/6223 Co-op · 2605 Staff Loan | amounts owed | head office (Main), no plant |
| Cr | 6207 Salary Control Account | net pay | head office (Main) |

**Bank payment:** Dr 6207, Cr 1408 Fidelity. After every run, 6207 must be back to zero, apart from payments the bank rejects.
**Paying an agency:** Dr 6212 / 6211 / 6209 / 6221, Cr the bank.

**Rules the system now enforces:**
- **Posting Date** must be inside the payroll month, normally its last day. November's payroll posts on 30 Nov.
- **Cost centre follows Branch.** Plant staff use their plant's Operations (xx004) centre, or Sales (xx002) for sales and customer-service staff. Head-office staff use their department's 70xxx centre. Oshodi counts as Bolade and Ebute as Ebutte. Every update re-applies this to the staff record and salary assignment, with a note on the staff record.
- **No Account Type** on the payroll accounts (6207, 6209–6212, 6221–6223). ERPNext otherwise asks for an employee on each line, and refuses a typed Salary Control Account.
- **Leave Allowance** is 10% of annual basic (basic = 40% of monthly pay). Senior staff (G1–G3) get at least ₦27,000.

**PAYE by state (patch 0098).** Each PAYE line carries the **Tax State** reporting tag, taken from *Employee → State of Residence*. A state with fewer than 5 staff in the run (setting: *Sungas Settings → Payroll journal: fewest staff per state*), or staff with no state recorded, posts under **Other**. That way no single person's tax can be read from the ledger. The Head of Finance pays each state from the per-state schedule and clears **Other** against it. To see the 6212 balance per state, run General Ledger or Trial Balance grouped by Tax State.

**ITF (patch 0098).** The update creates 9248 ITF – Exp (under 9200–9499) and 6226 ITF – Payable (under 6200). Each run accrues 1% of monthly pay. The annual payment to ITF clears 6226 (Dr 6226, Cr bank).

**Leave allowance** is costed in the month it is paid, as Finance decided on 23 Dec. It is not spread over the year.

**Not yet built:** pension by PFA, waiting for the PFA list.

## 12.39 Is everyone on the payroll? (patch 0100)
After **Get Employees**, the payroll shows a coloured note at the top:
- **Green:** all *N* qualifying staff for the period are on this payroll. Qualifying means Active, a salary structure in place by the end of the month, and not left before the month.
- **Red:** some qualifying staff are NOT on the payroll. Their IDs are listed. Click **Get Employees** again.
- **Orange:** some staff left before this period (they have a relieving date) but are still marked **Active**. They are rightly left off the payroll. HR should set their status to **Left**.
- **Blue:** active staff with no salary structure, such as vigilantes, interns and freelancers. They are paid outside payroll (the off-payroll memo).

The table's top tick-box only selects the rows on the page you are viewing. You never need it to include everyone, because **Get Employees** and **Rebuild Salary Slips** always cover the whole list.

The accuracy check now shows leavers who are still marked Active as a *note*, not a warning.

## 12.40 Overtime and deductions from pay (patch 0101)
HR enters these each month as **Additional Salary** (*Payroll → Additional Salary → New*): Employee, Salary Component, Amount, and Payroll Date (any date inside the payroll month). Save and **Submit**, then click **Rebuild Salary Slips** on the payroll. For many people at once, use *Data Import → Additional Salary → Insert New Records*.

| Salary Component | Use it for | Accounts |
|---|---|---|
| **Overtime Allowance** | overtime worked | Dr 9101 Salaries, at the person's plant. It is part of gross pay, so PAYE and ITF apply. |
| **Shortage Recovery** | cash or stock shortage the person must repay | Cr 2610 Staff Variance Recovery **against that person**, clearing what the reconciliation recorded as owed |
| **Other Deductions** | a penalty under the handbook | Cr 7207 Staff Fines and Penalties (other income) |
| **Unearned Pay Recovery** | pay received for days not worked | Cr 9101 Salaries at the person's plant, which reduces that plant's salary cost |

Internal Control sees every amount as its own column on the **Review Sheet** (§12.32) before the COO approves. Every Additional Salary needs the HR approver's submit, and each record shows who entered it.

## 12.41 Staff paid in cash (patch 0103)
- **HR:** set *Employee → Salary → Salary Mode* to **Cash**. Bank details are not needed for these staff.
- **Accuracy check:** cash staff show as a *note* ("Paid in cash"), not a missing-bank error.
- **Finance, after COO approval:**
  - **Bank Upload → Generate Bank Upload** leaves cash staff out.
  - **Bank Upload → Cash Pay List** gives a sheet with each cash staff member's net pay, plus columns for signature, date paid and paid by. Pay against it and keep the signed copy.
- **Accounts:** the cash is withdrawn from the salary account (1408 Fidelity). So the normal **Make Bank Entry** (Dr 6207, Cr 1408) covers bank-paid and cash-paid staff together. The bank statement shows the transfers plus one cash withdrawal for the cash list total.
- **Moving someone from cash to bank:** enter their bank details, set Salary Mode to **Bank**, then click **Rebuild Salary Slips**.

**Sending a rejected payroll again (patch 0104).** Once the payroll is **Rejected**, HR fixes the issue, clicks **Review → Rebuild Salary Slips**, runs the accuracy check, and then uses **Actions → Forward to Internal Control**. The payroll then goes through Internal Control and the COO again.

## 12.42 After the COO approves: Finance's steps (patch 0105)
1. Open the payroll and click **Submit Salary Slip**. This finalises all slips and posts the payroll journal (§12.38). Approval alone does not do this.
2. Click **Bank Upload → Generate Bank Upload** and pick the **paying bank's** file layout (Fidelity or Stanbic). Every staff member paid by bank is in the file, whatever bank they hold their own account with. Bank names typed differently ("UBA", "GTB", "FIRST BANK") are matched to the right bank automatically.
3. Click **Bank Upload → Cash Pay List** for the staff paid in cash.
4. Once the bank has paid, click **Make Bank Entry** (Dr 6207, Cr 1408).

Head of Finance and Accounts Manager can now open the payroll and salary slips to do this.

**One bank entry per payroll (patch 0106).** **Make Bank Entry** is for Finance only. If a bank entry for the payroll already exists, even as a draft, the system refuses to make another and names the existing one. Finance submits that one, with the bank's real transfer reference and date. A *Release Withheld Salaries* entry is still allowed separately.

**PAYE and pension schedules (patch 0107).** Once the slips are submitted, Finance opens the payroll and clicks **Statutory**:
- **PAYE Schedule:** one sheet per state tax office (Lagos, Edo, Delta, Rivers, Ogun, Oyo, Other), each listing S/N, TIN, Staff ID, Name, Gross pay and PAYE deducted. The Summary sheet's state totals equal the PAYE Payable (6212) credits in the payroll journal for each Tax State.
- **Pension Schedule:** one sheet per Pension Fund Administrator, each listing RSA PIN, names, Staff ID, and the employee, employer and total contribution. The grand total equals the Pension Payable (6211) credit. Staff with no PFA on record get their own sheet.
- Staff with no TIN or RSA PIN are still included, and are also listed on a **Missing details** sheet. HR completes them on the Employee record, using the import file *staff-tin-pension-import.csv* (Data Import > Employee > Update Existing Records).
- The pension layout is the standard PenCom schedule until each PFA's own template is set up.

**Training videos and manuals in the LMS (patches 0108 / 0108a).** When you upload a video (MP4) or a manual (PDF) to a lesson, it is saved as a private file. Before this fix, only the person who uploaded it could open it: everyone else saw "Forbidden" or a black player stuck at 0:00. Now any signed-in staff member can open a private MP4, WebM, MOV or PDF that is used in a Course Lesson. Anyone who is not signed in still cannot, and other private files (payroll, bank) are not affected.
To add a manual to a lesson:
1. Open the lesson in Desk (LMS > Course Lesson).
2. Click **+** next to **Attachments** in the left sidebar and upload the PDF.
3. Click the attachment and copy its File URL.
4. Add this line to **Body**: `**HR Manual** {{ PDF("/private/files/Sungas_HR_Manual_v2.pdf") }}`, using the URL you copied.
5. Click **Save**. Videos work the same way with `{{ Video("...") }}`.

**Pension schedule in the Sungas PenCom layout (patch 0107a).** The **Statutory > Pension Schedule** file now matches Sungas' PenCom schedule:
- The first sheet is named after the month (e.g. *DEC 2026*) and carries the 13 PenCom columns: Employer Code PR0008880900, month, year, Staff ID (HR/EMP/00002), RSA PIN, name, employee and employer contributions, voluntary and other contributions, total, and PFA Code.
- Rows are grouped under a title row for each PFA. The PFA code comes from the PenCom PFA code list.
- Staff with no RSA PIN or PFA are left out of the upload sheet and listed on **Missing details**. The **Summary** sheet still adds them back, so its total equals Pension Payable (6211).
- RSA PINs and PFAs come from the Employee record. Load them with *staff-rsa-pin-pfa-import.xlsx* (Data Import > Employee > Update Existing Records).

**Payroll change controls (patch 0109).**
- **Salary slips:** a slip can only be submitted through its approved payroll (**Submit Salary Slip**), and only for staff who were on that payroll when the COO approved it. A slip created by hand from the Employee or Salary Structure page can be saved, but it cannot be submitted.
- **Cancelling slips:** only the COO can cancel an approved slip. Corrections and arrears go into the next payroll as Additional Salary. Cancelling a whole payroll still cancels its slips.
- **Pay changes:** HR saves a new Salary Structure Assignment as a **draft** and attaches the approval memo. The **COO submits it** (one at a time, or from the list: tick them and use Actions > Submit). It does not count for payroll until submitted. HR cannot submit or cancel one.
- **Changes sheet:** the payroll review sheet has a **Changes** tab listing every change since the last payroll, with who made it and when. It covers bank, account number, salary mode, RSA PIN, PFA, TIN, status, joining and relieving dates, branch, designation, name, and submitted or cancelled pay assignments. Account numbers, PINs and TINs show only their last 4 digits. Internal Control signs off this tab before forwarding to the COO.
- **Bank-detail changes:** these are accepted only on a form signed by the staff member. Internal Control confirms each one by phone, on the number already on file, before the payroll is forwarded.

**PAYE rent relief presumed at ₦500,000 (patch 0110).** Sungas policy: every staff member gets the maximum ₦500,000 rent relief unless they have given the company evidence of rent paid.
- **No evidence (default):** relief is ₦500,000, and the **Rent evidence received** box on the Employee record stays unticked.
- **Evidence received:** HR enters **Annual Rent Paid** and ticks the box. Relief is then 20% of that rent, capped at ₦500,000.
- Staff are responsible for updating HR when their rent position changes; this is covered by the declaration they sign.
- There is no minimum tax: staff whose taxable income is at or below ₦800,000 a year pay no PAYE (Nigeria Tax Act 2025).

**Bulk overtime and deductions (patch 0111).** HR can load many Additional Salary lines in one go:
1. Go to **Data Import > New**.
2. Set Document Type to **Additional Salary** and Import Type to **Insert New Records**, then tick **Submit After Import**.
3. Upload the template *additional-salary-import-template.xlsx*, which has columns for Employee, Salary Component, Amount, Payroll Date, Company, Is Recurring, From Date and To Date.
4. Delete the example rows before importing. Use **Is Recurring = 1** with From and To dates for monthly co-op or loan deductions.
5. Run the import **before** building the month's slips. Internal Control sees every line on the review sheet.

HR can only import into Additional Salary, not into Employee or salary records, and sees only its own imports.

**Clearing a test payroll (patch 0112, System Manager only).** Use this during testing only.
1. Open the payroll and click **Test > Clear Test Payroll**.
2. Type the payroll number exactly, for example HR-PRUN-2026-00002, and click **Clear**.
3. The system works in the background. It cancels and deletes the bank entry first, then the payroll journal, then every salary slip, then the payroll itself.
4. A message appears when it is done. If any step fails, nothing is changed and the reason is written to the Error Log.

Additional Salary, salary assignments and employee records are kept, so the month can be rerun straight away.

**"Other Deductions" (patch 0113).** The payroll deduction formerly named *Disciplinary Fine* is now **Other Deductions** on payslips, the import template and reports. It still posts to *7207 Staff Fines and Penalties*. Existing entries, including December's, were renamed automatically.
