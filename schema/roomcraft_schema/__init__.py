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
from .intake import CatalogueTerms, IntakeRequest, IntakeResponse, WishProfile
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

__all__ = [
    "SCHEMA_VERSION",
    "AlternativeSearchLimits",
    "AlternativeSearchResult",
    "CheaperAlternative",
    "CatalogueItem",
    "CatalogueTerms",
    "IntakeRequest",
    "IntakeResponse",
    "WishProfile",
    "CatalogueFile",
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
    "KeepFreeZone",
    "Obstacle",
    "OwnedItem",
    "OwnedRef",
    "Placement",
    "Plan",
    "Point",
    "Preference",
    "ProductSnapshot",
    "RankedProduct",
    "RankingResult",
    "RecoveryFeedback",
    "RecoveryResult",
    "RevisionAttempt",
    "Room",
    "SlopedZone",
    "SolveLimits",
    "SolveResult",
    "Verification",
    "VerificationContext",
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
