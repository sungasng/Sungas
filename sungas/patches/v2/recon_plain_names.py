"""Patch 0087f: reconciliation case exceptions get plain names on screen (R1-R9 codes retired)."""
import frappe

RENAME = {'R1 Card sales differ': 'Card sales check: card sales differ', 'R2 Payout missing or short': 'Card payout check: payout missing or short', 'R2 Charge differs from agreed rate': 'Card payout check: charge differs from agreed rate', 'R3 Transfer with no bank credit': 'Transfer check: transfer with no bank credit', 'R3 Bank credit with no sale': 'Transfer check: bank credit with no sale', 'R4 Cash deposit missing or differs': 'Cash deposit check: deposit missing or differs', 'R5 Statement gap or balance jump': 'Statement gap check: gap or balance jump', 'R6 Own-account transfer not received': 'Own-transfer check: transfer not received', 'R6 Plant sweep missing': 'Own-transfer check: plant sweep missing', 'R7 Payment out not in ERPNext': 'Payment posting check: payment out not in ERPNext', 'R8 Bank and ledger balances differ': 'Bank balance check: bank and ledger differ', 'R9 Own account not in register': 'Unknown account check: own account not in register'}


def execute():
    for old, new in RENAME.items():
        frappe.db.sql("update `tabSungas Reconciliation Case` set rule=%s where rule=%s", (new, old))
