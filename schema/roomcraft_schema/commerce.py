"""Order-level delivery snapshots. Catalogue validation establishes source eligibility."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from .common import Cents, Id, StrictModel

PostalCode = Annotated[str, Field(pattern=r"^[0-9]{5}$")]


class DeliveryRule(StrictModel):
    """One validated fulfilment group; unsupported conditional tariffs remain ineligible."""

    id: Id
    retailer_id: Id
    country: Literal["DE"] = "DE"
    postal_codes: list[PostalCode] = Field(min_length=1)
    mode: Literal["per_order", "per_item"]
    fee_cents: Cents
    free_at_subtotal_cents: Cents | None = None


class DeliveryContext(StrictModel):
    """Backend-owned tariffs and product grouping, never supplied by an agent."""

    postal_code: PostalCode
    rules: dict[Id, DeliveryRule]
    product_rule_ids: dict[Id, Id]

    @model_validator(mode="after")
    def _references(self) -> DeliveryContext:
        if any(key != rule.id for key, rule in self.rules.items()):
            raise ValueError("delivery rule keys must match their ids")
        if not set(self.product_rule_ids.values()).issubset(self.rules):
            raise ValueError("product delivery mapping refers to an unknown rule")
        return self


class DeliveryOrder(StrictModel):
    rule_id: Id
    retailer_id: Id
    item_ids: list[Id] = Field(min_length=1)
    subtotal_cents: Cents
    fee_cents: Cents

    @model_validator(mode="after")
    def _unique_items(self) -> DeliveryOrder:
        if len(self.item_ids) != len(set(self.item_ids)):
            raise ValueError("a delivery order cannot count one item twice")
        return self


class DeliverySummary(StrictModel):
    postal_code: PostalCode
    orders: list[DeliveryOrder]

    @model_validator(mode="after")
    def _unique_orders(self) -> DeliverySummary:
        ids = [order.rule_id for order in self.orders]
        items = [item for order in self.orders for item in order.item_ids]
        if len(ids) != len(set(ids)) or len(items) != len(set(items)):
            raise ValueError("delivery groups and items must be unique")
        return self
