from decimal import Decimal

import pytest

from app.models import Lead
from app.services.lead_scoring import score_lead


def make_lead(**overrides) -> Lead:
    values = {
        "transaction_type": None,
        "property_type": None,
        "bedrooms": None,
        "property_size_sqm": None,
        "preferred_location": None,
        "location_scope": None,
        "budget_min": None,
        "budget_max": None,
        "budget_is_approximate": None,
        "preferred_timeline": None,
        "phone": None,
        "email": None,
        "name": None,
        "score": 0,
        "classification": "COLD",
        "score_reason": None,
    }
    values.update(overrides)
    return Lead(**values)


def test_fully_qualified_lead_scores_hot_and_persists_result():
    lead = make_lead(
        transaction_type="BUY",
        property_type="APARTMENT",
        bedrooms=3,
        preferred_location="Lekki Phase 1",
        location_scope="SPECIFIC",
        budget_min=Decimal("70000000"),
        budget_max=Decimal("80000000"),
        budget_is_approximate=False,
        preferred_timeline="IMMEDIATE",
        phone="08000000000",
        email="customer@example.com",
        name="Customer",
    )

    result = score_lead(lead)

    assert result.score == 100
    assert result.classification == "HOT"
    assert sum(result.points.values()) == 100
    assert lead.score == result.score
    assert lead.classification == result.classification
    assert lead.score_reason == result.reason
    assert "Total: 100/100 (HOT)" in result.reason


def test_warm_lead():
    lead = make_lead(
        preferred_location="Lekki",
        location_scope="SPECIFIC",
        budget_max=Decimal("80000000"),
        budget_is_approximate=False,
        preferred_timeline="WITHIN_3_MONTHS",
        phone="08000000000",
        email="customer@example.com",
        name="Customer",
    )

    result = score_lead(lead)

    assert result.score == 60
    assert result.classification == "WARM"


def test_cold_lead():
    lead = make_lead(
        property_type="APARTMENT",
        location_scope="GENERAL",
        preferred_location="Lagos",
    )

    result = score_lead(lead)

    assert result.score == 18
    assert result.classification == "COLD"


def test_missing_information_scores_zero_and_explains_unknowns():
    lead = make_lead()

    result = score_lead(lead)

    assert result.score == 0
    assert result.classification == "COLD"
    assert all(points == 0 for points in result.points.values())
    assert "unknown intent" in result.reason
    assert "unknown location" in result.reason
    assert "unknown budget" in result.reason


@pytest.mark.parametrize("transaction_type", ["BUY", "RENT", "LEASE", "buy", " rent "])
def test_clear_transaction_intents_receive_twenty_points(transaction_type):
    result = score_lead(make_lead(transaction_type=transaction_type))

    assert result.points["intent"] == 20
    assert result.score == 20


def test_general_enquiry_scores_ten_but_clear_intent_is_not_double_counted():
    general_result = score_lead(make_lead(), general_enquiry=True)
    clear_result = score_lead(
        make_lead(transaction_type="LEASE"),
        general_enquiry=True,
    )

    assert general_result.points["intent"] == 10
    assert clear_result.points["intent"] == 20


@pytest.mark.parametrize(
    ("location_scope", "expected_points"),
    [("SPECIFIC", 15), ("GENERAL", 8), (None, 0)],
)
def test_location_specificity(location_scope, expected_points):
    lead = make_lead(preferred_location="Lagos", location_scope=location_scope)

    assert score_lead(lead).points["location"] == expected_points


def test_location_scope_without_a_location_does_not_score():
    lead = make_lead(location_scope="SPECIFIC")

    assert score_lead(lead).points["location"] == 0


@pytest.mark.parametrize(
    ("budget_min", "budget_max", "approximate", "expected_points"),
    [
        (Decimal("50000000"), Decimal("80000000"), False, 20),
        (None, Decimal("80000000"), False, 20),
        (Decimal("50000000"), None, True, 10),
        (None, None, True, 0),
    ],
)
def test_clear_and_approximate_budget(
    budget_min,
    budget_max,
    approximate,
    expected_points,
):
    lead = make_lead(
        budget_min=budget_min,
        budget_max=budget_max,
        budget_is_approximate=approximate,
    )

    assert score_lead(lead).points["budget"] == expected_points


@pytest.mark.parametrize(
    ("timeline", "expected_points"),
    [
        ("IMMEDIATE", 20),
        ("WITHIN_1_MONTH", 18),
        ("WITHIN_3_MONTHS", 15),
        ("WITHIN_6_MONTHS", 10),
        ("RESEARCHING", 5),
        ("UNKNOWN", 0),
        (None, 0),
    ],
)
def test_timeline_points(timeline, expected_points):
    lead = make_lead(preferred_timeline=timeline)

    assert score_lead(lead).points["timeline"] == expected_points


@pytest.mark.parametrize(
    ("field", "value", "expected_points"),
    [
        ("phone", "08000000000", 5),
        ("email", "customer@example.com", 3),
        ("name", "Customer", 2),
        ("phone", "   ", 0),
        ("email", "", 0),
        ("name", None, 0),
    ],
)
def test_contact_information_points(field, value, expected_points):
    result = score_lead(make_lead(**{field: value}))

    assert result.points["contact_information"] == expected_points


def test_bedroom_count_or_property_size_awards_five_only_once():
    both = make_lead(bedrooms=3, property_size_sqm=Decimal("120"))
    zero_bedrooms = make_lead(bedrooms=0)

    assert score_lead(both).points["property_requirement"] == 5
    assert score_lead(zero_bedrooms).points["property_requirement"] == 5


def test_unknown_property_type_does_not_receive_specific_type_points():
    lead = make_lead(property_type="UNKNOWN", bedrooms=2)

    assert score_lead(lead).points["property_requirement"] == 5


@pytest.mark.parametrize(
    ("score", "expected_classification", "lead_values", "general_enquiry"),
    [
        (
            59,
            "COLD",
            {
                "bedrooms": 1,
                "preferred_location": "Lagos",
                "location_scope": "GENERAL",
                "budget_max": Decimal("50000000"),
                "budget_is_approximate": False,
                "preferred_timeline": "WITHIN_1_MONTH",
                "phone": "08000000000",
                "email": "customer@example.com",
            },
            False,
        ),
        (
            60,
            "WARM",
            {
                "preferred_location": "Lekki",
                "location_scope": "SPECIFIC",
                "budget_max": Decimal("50000000"),
                "budget_is_approximate": False,
                "preferred_timeline": "WITHIN_3_MONTHS",
                "phone": "08000000000",
                "email": "customer@example.com",
                "name": "Customer",
            },
            False,
        ),
        (
            79,
            "WARM",
            {
                "property_type": "HOUSE",
                "bedrooms": 1,
                "preferred_location": "Lagos",
                "location_scope": "GENERAL",
                "budget_max": Decimal("50000000"),
                "budget_is_approximate": False,
                "preferred_timeline": "WITHIN_1_MONTH",
                "phone": "08000000000",
                "email": "customer@example.com",
            },
            True,
        ),
        (
            80,
            "HOT",
            {
                "property_type": "HOUSE",
                "bedrooms": 1,
                "preferred_location": "Lekki",
                "location_scope": "SPECIFIC",
                "budget_max": Decimal("50000000"),
                "budget_is_approximate": False,
                "preferred_timeline": "IMMEDIATE",
                "phone": "08000000000",
                "email": "customer@example.com",
                "name": "Customer",
            },
            False,
        ),
    ],
)
def test_classification_boundaries(
    score,
    expected_classification,
    lead_values,
    general_enquiry,
):
    lead = make_lead(**lead_values)

    result = score_lead(lead, general_enquiry=general_enquiry)

    assert result.score == score
    assert result.classification == expected_classification


def test_score_is_capped_at_one_hundred():
    lead = make_lead(
        transaction_type="BUY",
        property_type="APARTMENT",
        bedrooms=3,
        property_size_sqm=Decimal("120"),
        preferred_location="Lekki",
        location_scope="SPECIFIC",
        budget_min=Decimal("50000000"),
        budget_max=Decimal("80000000"),
        budget_is_approximate=False,
        preferred_timeline="IMMEDIATE",
        phone="08000000000",
        email="customer@example.com",
        name="Customer",
    )

    result = score_lead(lead)

    assert result.score == 100
    assert 0 <= lead.score <= 100


def test_recalculating_same_lead_is_deterministic_and_does_not_accumulate_points():
    lead = make_lead(
        transaction_type="RENT",
        property_type="APARTMENT",
        bedrooms=2,
        preferred_location="Lekki",
        location_scope="SPECIFIC",
        budget_max=Decimal("50000000"),
        budget_is_approximate=True,
        preferred_timeline="WITHIN_6_MONTHS",
        phone="08000000000",
    )

    first = score_lead(lead)
    second = score_lead(lead)

    assert second.score == first.score
    assert second.classification == first.classification
    assert second.points == first.points
    assert second.reason == first.reason
