"""Deterministic lead scoring based on the approved qualification rules."""

from dataclasses import dataclass
from decimal import Decimal

from app.models import Lead

_TIMELINE_POINTS = {
    "IMMEDIATE": 20,
    "WITHIN_1_MONTH": 18,
    "WITHIN_3_MONTHS": 15,
    "WITHIN_6_MONTHS": 10,
    "RESEARCHING": 5,
}
_CLEAR_TRANSACTION_TYPES = {"BUY", "RENT", "LEASE"}
_SPECIFIC_PROPERTY_TYPES = {
    "APARTMENT",
    "HOUSE",
    "DUPLEX",
    "TERRACE",
    "DETACHED_HOUSE",
    "LAND",
    "COMMERCIAL",
    "OFFICE",
}


@dataclass(frozen=True)
class LeadScoreResult:
    score: int
    classification: str
    points: dict[str, int]
    reason: str


def _normalized(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().upper()


def _has_contact(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _has_budget(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, Decimal):
        return value.is_finite() and value >= 0
    if isinstance(value, (int, float)):
        return value >= 0
    return False


def _has_bedroom_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _has_property_size(value: object) -> bool:
    if isinstance(value, Decimal):
        return value.is_finite() and value > 0
    if isinstance(value, (int, float)):
        return value > 0
    return False


def _classify(score: int) -> str:
    if score >= 80:
        return "HOT"
    if score >= 60:
        return "WARM"
    return "COLD"


def score_lead(lead: Lead, *, general_enquiry: bool = False) -> LeadScoreResult:
    """Score and update a lead using the approved 0–100 point model.

    ``general_enquiry`` is explicit because the MVP Lead model has no field
    distinguishing a general enquiry from unknown intent. It is ignored when a
    clear transaction type is present, preventing duplicate intent points.
    """
    transaction_type = _normalized(lead.transaction_type)
    if transaction_type in _CLEAR_TRANSACTION_TYPES:
        intent_points = 20
        intent_reason = f"clear {transaction_type} intent"
    elif general_enquiry:
        intent_points = 10
        intent_reason = "general enquiry without clear intent"
    else:
        intent_points = 0
        intent_reason = "unknown intent"

    property_type = _normalized(lead.property_type)
    has_specific_type = property_type in _SPECIFIC_PROPERTY_TYPES
    has_specific_requirement = _has_bedroom_count(lead.bedrooms) or _has_property_size(
        lead.property_size_sqm
    )
    property_points = (10 if has_specific_type else 0) + (
        5 if has_specific_requirement else 0
    )
    property_reason = (
        f"specific type {property_type}" if has_specific_type else "no specific type"
    )
    if has_specific_requirement:
        property_reason += "; bedroom count or property size provided"
    else:
        property_reason += "; no bedroom count or property size"

    preferred_location = _has_contact(lead.preferred_location)
    location_scope = _normalized(lead.location_scope)
    if preferred_location and location_scope == "SPECIFIC":
        location_points = 15
        location_reason = "specific location"
    elif preferred_location and location_scope == "GENERAL":
        location_points = 8
        location_reason = "general area or region"
    else:
        location_points = 0
        location_reason = "unknown location"

    has_budget = _has_budget(lead.budget_min) or _has_budget(lead.budget_max)
    if has_budget and lead.budget_is_approximate is True:
        budget_points = 10
        budget_reason = "approximate budget"
    elif has_budget:
        budget_points = 20
        budget_reason = "clear budget or range"
    else:
        budget_points = 0
        budget_reason = "unknown budget"

    timeline = _normalized(lead.preferred_timeline)
    timeline_points = _TIMELINE_POINTS.get(timeline, 0)
    timeline_reason = (
        f"{timeline.lower().replace('_', ' ')} timeline"
        if timeline_points
        else "unknown timeline"
    )

    contact_points = (
        (5 if _has_contact(lead.phone) else 0)
        + (3 if _has_contact(lead.email) else 0)
        + (2 if _has_contact(lead.name) else 0)
    )
    contact_reason_parts = [
        f"{label} {'available' if available else 'missing'}"
        for label, available in (
            ("phone", _has_contact(lead.phone)),
            ("email", _has_contact(lead.email)),
            ("name", _has_contact(lead.name)),
        )
    ]

    points = {
        "intent": intent_points,
        "property_requirement": property_points,
        "location": location_points,
        "budget": budget_points,
        "timeline": timeline_points,
        "contact_information": contact_points,
    }
    score = max(0, min(100, sum(points.values())))
    classification = _classify(score)
    reason = (
        f"Intent: {intent_reason} (+{intent_points}); "
        f"property requirement: {property_reason} (+{property_points}); "
        f"location: {location_reason} (+{location_points}); "
        f"budget: {budget_reason} (+{budget_points}); "
        f"timeline: {timeline_reason} (+{timeline_points}); "
        f"contact: {', '.join(contact_reason_parts)} (+{contact_points}). "
        f"Total: {score}/100 ({classification})."
    )

    lead.score = score
    lead.classification = classification
    lead.score_reason = reason

    return LeadScoreResult(
        score=score,
        classification=classification,
        points=points,
        reason=reason,
    )
