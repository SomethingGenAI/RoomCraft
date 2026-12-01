"""RoomCraft shared room/plan schema (v1). Pydantic models are the source of truth."""

from .alternatives import AlternativeSearchLimits, AlternativeSearchResult, CheaperAlternative
from .catalogue import CatalogueFile, CatalogueValidation
from .checking import CheckPolicy, CheckReport, InputIssue, VerificationContext
from .commerce import (
    DeliveryBasketLine,
    DeliveryContext,
    DeliveryOrder,
    DeliveryRule,
    DeliverySummary,
)
from .common import SCHEMA_VERSION, Placement, Point, footprint
from .embeddings import EmbeddingSpace, EmbeddingVector, RankedProduct, RankingResult
from .installation import WallAnchoring, WallAnchorPermission
from .media import CatalogueMedia, ImageRights, PhotoReference, ProductMedia, VariantGroup
from .plan import (
    CatalogueItem,
    ItemPlacement,
    OwnedRef,
    Plan,
    Preference,
    ProductSnapshot,
    Verification,
    Violation,
    can_show_plan,
    check_plan_against_room,
    compute_input_hash,
    is_verification_current,
)
from .room import (
    DoorOpening,
    KeepFreeZone,
    Obstacle,
    OwnedItem,
    Room,
    SlopedZone,
    WindowOpening,
)
from .solving import RecoveryFeedback, RecoveryResult, RevisionAttempt, SolveLimits, SolveResult
from .themes import CatalogueThemeHints, ProductThemeHints, ThemeAssignment, ThemeDefinition

__all__ = [
    "SCHEMA_VERSION",
    "AlternativeSearchLimits",
    "AlternativeSearchResult",
    "CheaperAlternative",
    "CatalogueItem",
    "CatalogueFile",
    "CatalogueMedia",
    "CatalogueThemeHints",
    "CatalogueValidation",
    "CheckPolicy",
    "CheckReport",
    "DoorOpening",
    "DeliveryBasketLine",
    "DeliveryContext",
    "DeliveryOrder",
    "DeliveryRule",
    "DeliverySummary",
    "EmbeddingSpace",
    "EmbeddingVector",
    "ItemPlacement",
    "InputIssue",
    "ImageRights",
    "KeepFreeZone",
    "Obstacle",
    "OwnedItem",
    "OwnedRef",
    "Placement",
    "PhotoReference",
    "Plan",
    "Point",
    "Preference",
    "ProductSnapshot",
    "ProductMedia",
    "ProductThemeHints",
    "RankedProduct",
    "RankingResult",
    "RecoveryFeedback",
    "RecoveryResult",
    "RevisionAttempt",
    "Room",
    "SlopedZone",
    "SolveLimits",
    "SolveResult",
    "ThemeAssignment",
    "ThemeDefinition",
    "Verification",
    "VerificationContext",
    "VariantGroup",
    "Violation",
    "WindowOpening",
    "WallAnchoring",
    "WallAnchorPermission",
    "can_show_plan",
    "check_plan_against_room",
    "compute_input_hash",
    "footprint",
    "is_verification_current",
]
