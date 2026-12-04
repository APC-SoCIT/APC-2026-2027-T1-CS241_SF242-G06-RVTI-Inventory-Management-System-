import frappe
from frappe.model.document import Document
from datetime import datetime


class RVTIAIRecommendation(Document):
	"""
	RVTI AI Recommendation — stores a Human-in-the-Loop material suggestion.

	Lifecycle:
	  Draft → (AI generates items) → Pending Review → (Human edits) → Approved → Executed
	                                                                 → Rejected
	"""

	def before_save(self):
		"""Recalculate summary fields whenever the document is saved."""
		self.recalculate_summary()

	def recalculate_summary(self):
		"""Aggregate line-item data into the summary section."""
		if not self.items:
			self.total_items = 0
			self.total_estimated_cost = 0
			self.items_in_stock = 0
			self.items_shortage = 0
			return

		total_cost = 0
		in_stock = 0
		shortage = 0

		for row in self.items:
			# Preserve explicit 0 approved_qty (skipped line) instead of falling back to suggested_qty
			qty = float(row.approved_qty) if row.approved_qty is not None else float(row.suggested_qty or 0)
			if qty <= 0:
				row.estimated_cost = 0
				continue
			price = row.unit_price or 0
			row.estimated_cost = qty * price

			total_cost += row.estimated_cost

			if row.stock_status == "Sufficient":
				in_stock += 1
			elif row.stock_status in ("Partial", "Shortage"):
				shortage += 1

		self.total_items = len(self.items)
		self.total_estimated_cost = total_cost
		self.items_in_stock = in_stock
		self.items_shortage = shortage

