# SPDX-License-Identifier: AGPL-3.0-or-later
"""Choice sets for the SMART model."""

from utilities.choices import ChoiceSet


class SmartOverallChoices(ChoiceSet):
    """The smartctl overall-health self-assessment."""

    PASSED = "PASSED"
    FAILING = "FAILING"
    UNKNOWN = "UNKNOWN"
    CHOICES = (
        (PASSED, "Passed", "green"),
        (FAILING, "Failing", "red"),
        (UNKNOWN, "Unknown", "gray"),
    )
