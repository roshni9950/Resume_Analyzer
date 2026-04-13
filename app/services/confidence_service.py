"""Convert rule-engine findings into a simple confidence label."""

from app.domain.entities import ConfidenceLevel, Finding


class WeightedConfidenceScorer:
    """Default confidence scorer based on finding severity weights."""

    def calculate(self, findings: list[Finding]) -> ConfidenceLevel:
        """Convert typed findings into a final confidence label."""

        return calculate_confidence([finding.to_dict() for finding in findings])


def calculate_confidence(findings: list):
    """Score the resume findings and convert the score into HIGH/MEDIUM/LOW."""

    # If there are no findings at all, the resume analysis is considered strong.
    if not findings:
        return "HIGH"

    # Start the score at zero and increase it based on issue severity.
    severity_score = 0

    # Walk through every finding returned by the rule engine.
    for item in findings:
        # High-severity issues hurt confidence the most.
        if item["severity"] == "HIGH":
            severity_score += 3
        # Medium-severity issues still matter, but less than high ones.
        elif item["severity"] == "MEDIUM":
            severity_score += 2
        # Low-severity issues have the smallest impact.
        elif item["severity"] == "LOW":
            severity_score += 1

    # A large accumulated score means the resume has several serious issues.
    if severity_score >= 5:
        return "LOW"
    # A mid-range score means the resume quality is mixed.
    if severity_score >= 3:
        return "MEDIUM"
    # A small score means only minor issues were found.
    return "HIGH"
