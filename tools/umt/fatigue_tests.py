"""Fatigue tests of DP600 steel, to stand beside the S-N curves the solver draws.

Lee & Basaran (2022) compare their UMT lives with the fully reversed
tension-compression tests of Torabian et al. (2017) at 30 Hz in their Fig. 17, and
print no number for any test. The points below were read off that figure on
2026-11-16, at Aryan's request, from its image in the paper's PDF
(reference_sources/Lee-Basaran-2022-Paper161.pdf, p. 10): the centre of each
triangle, with the axes set by the centres of their labels (125.6 pixels to a
decade of cycles, 60.4 pixels to 10 MPa), and overlapping triangles told apart by
eye. They are approximate, about 0.5 MPa and 5 % of the cycles from the reading
alone, and wherever they are shown they are said to be read off the figure.

The three lives the paper does print, for its own UMT model, are kept beside them.
"""

SOURCE = "tests of Torabian et al. (2017), read off Lee & Basaran (2022), Fig. 17 (approximate)"
CONDITIONS = "DP600 steel, fully reversed tension-compression at 30 Hz, no pre-strain"
PRINTED_SOURCE = "Lee & Basaran (2022), Section 4, p. 9"

# (stress amplitude in Pa, cycles, what happened): a test that failed with one crack or with several, or a run-out
DP600_TESTS = (
    (329.0e6, 3.6e4, "multiple cracks"),
    (329.5e6, 4.4e4, "multiple cracks"),
    (314.5e6, 5.6e4, "multiple cracks"),
    (314.5e6, 6.3e4, "multiple cracks"),
    (304.5e6, 1.0e5, "single crack"),
    (299.5e6, 2.0e5, "multiple cracks"),
    (299.5e6, 2.3e5, "multiple cracks"),
    (289.0e6, 3.5e5, "single crack"),
    (282.0e6, 4.1e5, "single crack"),
    (282.0e6, 4.9e5, "single crack"),
    (282.5e6, 5.5e5, "multiple cracks"),
    (274.5e6, 3.2e5, "multiple cracks"),
    (273.0e6, 4.3e5, "single crack"),
    (274.5e6, 7.4e5, "single crack"),
    (272.0e6, 8.8e5, "single crack"),
    (269.5e6, 3.9e5, "single crack"),
    (269.5e6, 1.0e6, "single crack"),
    (269.5e6, 2.7e6, "single crack"),
    (264.5e6, 3.4e5, "single crack"),
    (264.0e6, 1.4e6, "single crack"),
    (264.5e6, 3.1e6, "single crack"),
    (269.5e6, 7.3e6, "run-out"),
    (269.5e6, 9.8e6, "run-out"),
    (264.5e6, 9.8e6, "run-out"),
    (261.5e6, 1.0e7, "run-out"),
    (261.5e6, 1.2e7, "run-out"),
)

# the UMT lives Lee & Basaran (2022) print in words: (stress amplitude in Pa, cycles until TSI reaches 1)
DP600_PRINTED_LIVES = ((325e6, 8.5e4), (300e6, 1.4e5), (275e6, 3.6e5))


def for_test(material_name, frequency):
    """The tests and printed lives that belong beside a curve of this material at this frequency, or None."""
    if material_name == "DP600" and abs(frequency - 30.0) < 1e-6:
        return {"tests": DP600_TESTS, "tests_source": SOURCE, "conditions": CONDITIONS,
                "printed": DP600_PRINTED_LIVES, "printed_source": PRINTED_SOURCE}
    return None
