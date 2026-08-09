from segmenter import segment

SAMPLE = """PROFESSIONAL SERVICES AGREEMENT

1. Services. Consultant shall provide the software development services
described in each Statement of Work executed by the parties.

2. Term and Termination. Either party may terminate this Agreement upon
thirty (30) days' prior written notice to the other party. Sections 4 and 5
shall survive termination.

3. Confidentiality. Each party agrees to hold in strict confidence all
Confidential Information of the other party and not to disclose such
information to any third party without prior written consent.
"""


def test_returns_clauses_in_document_order():
    clauses = segment(SAMPLE)
    assert len(clauses) == 3
    assert "Services" in clauses[0]
    assert "terminate" in clauses[1]
    assert "Confidential Information" in clauses[2]


def test_unwraps_hard_wrapped_lines():
    clauses = segment(SAMPLE)
    assert "thirty (30) days' prior written notice" in clauses[1]
    assert "\n" not in clauses[1]


def test_short_fragments_are_merged_not_dropped():
    text = "ARTICLE IV\n\n" + "Indemnification obligations survive termination of this Agreement for three years. " * 2
    clauses = segment(text)
    assert len(clauses) == 1
    assert clauses[0].startswith("ARTICLE IV")


def test_splits_on_inline_section_headings():
    text = (
        "1. Governing Law. This Agreement is governed by the laws of the State of Delaware without regard to conflicts rules.\n"
        "2. Assignment. Neither party may assign this Agreement without the prior written consent of the other party hereto.\n"
    )
    clauses = segment(text)
    assert len(clauses) == 2


def test_empty_input_returns_no_clauses():
    assert segment("") == []
    assert segment("\n\n   \n") == []
