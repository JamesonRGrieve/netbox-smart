# SPDX-License-Identifier: AGPL-3.0-or-later
"""Choice sets for the SMART model."""

from collections.abc import Sequence
from typing import Any, ClassVar

from utilities.choices import ChoiceSet


class SmartOverallChoices(ChoiceSet):
    """The smartctl overall-health self-assessment."""

    PASSED = "PASSED"
    FAILING = "FAILING"
    UNKNOWN = "UNKNOWN"
    CHOICES: ClassVar[Sequence[tuple[Any, ...]]] = (
        (PASSED, "Passed", "green"),
        (FAILING, "Failing", "red"),
        (UNKNOWN, "Unknown", "gray"),
    )
