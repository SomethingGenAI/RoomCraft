"""Order-level delivery snapshots. Catalogue validation establishes source eligibility."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import (
    Field,
    HttpUrl,
    SerializerFunctionWrapHandler,
    StrictBool,
    StrictInt,
    model_serializer,
    model_validator,
)

from .common import Cents, Id, StrictModel

PostalCode = Annotated[str, Field(pattern=r"^[0-9]{5}$")]
PositiveInt = Annotated[StrictInt, Field(ge=1)]
FulfilmentMode = Literal["delivery", "self_transport"]
StoreId = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]


class DeliveryBand(StrictModel):
    """An explicit half-open price interval; a gap means no supported quote."""

    min_subtotal_cents: Cents
    max_subtotal_cents: Cents | None = None
    fee_cents: Cents

    @model_validator(mode="after")
    def _interval(self) -> DeliveryBand:
        if (
            self.max_subtotal_cents is not None
            and self.max_subtotal_cents <= self.min_subtotal_cents
        ):
            raise ValueError("delivery band must have positive width")
        return self


class DeliveryLimits(StrictModel):
    """Inclusive ceilings, all enforced simultaneously against packed goods."""

    max_order_weight_g: PositiveInt | None = None
    max_order_volume_cm3: PositiveInt | None = None
    max_package_weight_g: PositiveInt | None = None
    max_package_volume_cm3: PositiveInt | None = None
    max_package_length_cm: PositiveInt | None = None
    max_package_dimensions_cm: tuple[PositiveInt, PositiveInt, PositiveInt] | None = None

    @model_validator(mode="after")
    def _nonempty(self) -> DeliveryLimits:
        if all(value is None for value in self.model_dump().values()):
            raise ValueError("delivery limits must specify at least one ceiling")
        return self


class DeliveryPackage(StrictModel):
    w_cm: PositiveInt
    d_cm: PositiveInt
    h_cm: PositiveInt
    weight_g: PositiveInt
    quantity: PositiveInt = 1


class DeliveryProductTerms(StrictModel):
    """Trusted sourced terms for one sellable unit, including all of its packages."""

    reference_price_cents: Cents | None = None
    surcharge_cents: Cents | None = None
    packages: list[DeliveryPackage] = Field(default_factory=list, max_length=100)


class PurchaseIdentity(StrictModel):
    """Original SKU and quantity bound to a user-pinned assembly, independent of prices."""

    product_id: Id
    quantity: Annotated[StrictInt, Field(ge=1, le=100)]


class PurchaseLine(PurchaseIdentity):
    """One exact SKU in an indivisible, reviewed furniture assembly."""

    title: str = Field(min_length=1, max_length=240)
    product_url: HttpUrl
    unit_price_cents: Cents
    price_checked_at: date
    delivery_terms: DeliveryProductTerms | None = None


class DeliveryBasketLine(PurchaseIdentity):
    """One purchased SKU in an exact retailer basket quote; money is EUR cents."""

    unit_price_cents: Cents


class DeliveryRule(StrictModel):
    """One validated fulfilment group; unsupported conditional tariffs remain ineligible."""

    id: Id
    retailer_id: Id
    country: Literal["DE"] = "DE"
    postal_codes: list[PostalCode] = Field(
        default_factory=list, description="Listed destinations; empty only with country_scope."
    )
    country_scope: Literal["DE"] | None = Field(
        default=None, description="Explicit Germany-wide tariff scope instead of listed postcodes."
    )
    postal_code_surcharges: dict[PostalCode, Cents] = Field(
        default_factory=dict,
        description="Additional EUR cents charged once per order at a listed postcode, "
        "on top of the base tariff and any per-unit product surcharges.",
    )
    mode: Literal["per_order", "per_item"]
    fee_cents: Cents | None = None
    free_at_subtotal_cents: Cents | None = None
    subtotal_bands: list[DeliveryBand] = Field(default_factory=list, max_length=100)
    subtotal_basis: Literal["purchase", "reference"] = "purchase"
    regular_price_only: StrictBool = Field(
        default=False,
        description="Require each purchase price to equal its sourced regular/reference price; "
        "discounted or second-chance purchases cannot inherit this tariff.",
    )
    product_surcharges: StrictBool = False
    limits: DeliveryLimits | None = None
    exact_basket: list[DeliveryBasketLine] | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Exact purchased SKU quantities and unit prices for this retailer's entire "
        "selected basket, after expanding assemblies. None means a general sourced tariff. "
        "An exact quote cannot cover subsets, supersets, changed prices or split service groups.",
    )

    @model_validator(mode="after")
    def _tariff(self) -> DeliveryRule:
        if self.regular_price_only and self.subtotal_basis != "reference":
            raise ValueError("regular-price-only delivery requires sourced reference prices")
        if self.country_scope is None and not self.postal_codes:
            raise ValueError("delivery requires listed postal codes or explicit country scope")
        if self.country_scope is not None and self.postal_codes:
            raise ValueError(
                "country scope and a restricted postal-code list are mutually exclusive"
            )
        if len(self.postal_codes) != len(set(self.postal_codes)):
            raise ValueError("delivery postal codes must be unique")
        if self.country_scope is None and not set(self.postal_code_surcharges).issubset(
            self.postal_codes
        ):
            raise ValueError("postal-code surcharges must lie within the delivery scope")
        if self.exact_basket is not None:
            ids = [line.product_id for line in self.exact_basket]
            if len(ids) != len(set(ids)):
                raise ValueError("exact delivery basket must aggregate each SKU once")
            if (
                self.mode != "per_order"
                or self.fee_cents is None
                or self.free_at_subtotal_cents is not None
                or self.subtotal_bands
                or self.subtotal_basis != "purchase"
                or self.product_surcharges
                or self.postal_code_surcharges
            ):
                raise ValueError("exact basket requires one complete flat per-order charge")
        if (self.fee_cents is None) != bool(self.subtotal_bands):
            raise ValueError("specify exactly one flat fee or band schedule")
        if self.subtotal_bands:
            if self.mode != "per_order" or self.free_at_subtotal_cents is not None:
                raise ValueError("bands are per-order and cannot also apply a free threshold")
            for previous, current in zip(
                self.subtotal_bands, self.subtotal_bands[1:], strict=False
            ):
                if (
                    previous.max_subtotal_cents is None
                    or previous.max_subtotal_cents > current.min_subtotal_cents
                ):
                    raise ValueError("delivery bands must be ordered and non-overlapping")
        return self

    @model_serializer(mode="wrap")
    def _preserve_listed_postcode_records(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("country_scope") is None:
            value.pop("country_scope", None)
        if not value.get("postal_code_surcharges"):
            value.pop("postal_code_surcharges", None)
        if not value.get("regular_price_only"):
            value.pop("regular_price_only", None)
        return value


class DeliveryContext(StrictModel):
    """Backend-owned tariffs and product grouping, never supplied by an agent."""

    postal_code: PostalCode
    rules: dict[Id, DeliveryRule]
    product_rule_ids: dict[Id, Id]
    product_terms: dict[Id, DeliveryProductTerms] = Field(default_factory=dict)
    fulfilment_mode: FulfilmentMode = "delivery"
    pickup_store_id: StoreId | None = None

    @model_validator(mode="after")
    def _references(self) -> DeliveryContext:
        if self.fulfilment_mode == "self_transport":
            if self.rules or self.product_rule_ids or self.product_terms:
                raise ValueError("self-transport planning cannot include retailer delivery tariffs")
        elif self.pickup_store_id is not None:
            raise ValueError("a pickup store belongs to self-transport planning")
        if any(key != rule.id for key, rule in self.rules.items()):
            raise ValueError("delivery rule keys must match their ids")
        if not set(self.product_rule_ids.values()).issubset(self.rules):
            raise ValueError("product delivery mapping refers to an unknown rule")
        if not set(self.product_terms).issubset(self.product_rule_ids):
            raise ValueError("delivery product terms require a mapped product")
        return self

    @model_serializer(mode="wrap")
    def _preserve_delivery_records(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("fulfilment_mode") == "delivery":
            value.pop("fulfilment_mode", None)
        if value.get("pickup_store_id") is None:
            value.pop("pickup_store_id", None)
        return value


class DeliveryOrder(StrictModel):
    rule_id: Id
    retailer_id: Id
    item_ids: list[Id] = Field(min_length=1)
    subtotal_cents: Cents
    fee_cents: Cents
    tariff_subtotal_cents: Cents | None = None
    surcharge_cents: Cents = 0

    @model_validator(mode="after")
    def _unique_items(self) -> DeliveryOrder:
        if len(self.item_ids) != len(set(self.item_ids)):
            raise ValueError("a delivery order cannot count one item twice")
        return self


class DeliverySummary(StrictModel):
    postal_code: PostalCode
    orders: list[DeliveryOrder]
    fulfilment_mode: FulfilmentMode = "delivery"
    product_subtotal_cents: Cents | None = None
    pickup_store_id: StoreId | None = None

    @model_validator(mode="after")
    def _unique_orders(self) -> DeliverySummary:
        if self.fulfilment_mode == "self_transport":
            if self.orders or self.product_subtotal_cents is None:
                raise ValueError(
                    "self-transport requires a product subtotal and no delivery orders"
                )
        elif self.product_subtotal_cents is not None or self.pickup_store_id is not None:
            raise ValueError("self-transport details cannot appear in a delivery quotation")
        ids = [order.rule_id for order in self.orders]
        items = [item for order in self.orders for item in order.item_ids]
        if len(ids) != len(set(ids)) or len(items) != len(set(items)):
            raise ValueError("delivery groups and items must be unique")
        return self

    @model_serializer(mode="wrap")
    def _preserve_delivery_records(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("fulfilment_mode") == "delivery":
            value.pop("fulfilment_mode", None)
        for field in ("product_subtotal_cents", "pickup_store_id"):
            if value.get(field) is None:
                value.pop(field, None)
        return value
