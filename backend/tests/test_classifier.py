import pytest

from classifier import (
    OTHER_LABEL,
    classify,
    evaluate,
    get_model,
    load_seed_data,
)


def test_seed_data_loads_all_categories():
    texts, labels = load_seed_data()
    assert len(texts) == len(labels)
    assert len(set(labels)) == 8
    assert len(texts) >= 80


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Supplier shall indemnify and hold Customer harmless from any "
            "third-party claims, including reasonable attorneys' fees.",
            "indemnification",
        ),
        (
            "Either party may terminate this Agreement upon sixty (60) days' "
            "written notice if the other party materially breaches.",
            "termination",
        ),
        (
            "For twelve months after employment ends, Employee shall not "
            "engage in any competing business within the Restricted Territory.",
            "non_compete",
        ),
        (
            "The Receiving Party shall not disclose the Disclosing Party's "
            "Confidential Information to any third party.",
            "confidentiality",
        ),
        (
            "This Agreement shall be governed by the laws of the State of "
            "Delaware, without regard to conflict of laws principles.",
            "governing_law",
        ),
        (
            "In no event shall either party be liable for indirect or "
            "consequential damages, including lost profits.",
            "limitation_of_liability",
        ),
        (
            "Neither party shall be liable for delays caused by acts of God, "
            "war, epidemics, or other events beyond its reasonable control.",
            "force_majeure",
        ),
        (
            "Neither party may assign this Agreement without the prior "
            "written consent of the other party.",
            "assignment",
        ),
    ],
)
def test_classifies_representative_clauses(text, expected):
    label, confidence = classify(text)
    assert label == expected
    assert confidence > 0.3


def test_low_confidence_text_falls_back_to_other():
    label, confidence = classify("The quick brown fox jumps over the lazy dog.")
    assert label == OTHER_LABEL
    assert confidence < 0.5


def test_confidence_is_a_probability():
    _, confidence = classify(
        "Each party shall indemnify the other against third-party claims."
    )
    assert 0.0 <= confidence <= 1.0


def test_held_out_macro_f1_is_strong():
    metrics = evaluate()
    assert metrics["macro_f1"] >= 0.85, metrics["report"]


def test_model_is_cached():
    assert get_model() is get_model()
