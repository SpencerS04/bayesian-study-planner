"""Run the full pipeline: evidence -> inference -> decision -> calendar update.

Examples (from the project root):

    python -m src.main --exam-date 2026-12-10 --probability hard --bayes-nets hard \\
        --decision-theory hard --stress low
    python -m src.main --days 10 --bayes-nets hard --stress high --dry-run
    python -m src.main --days 2 --student struggling --stress high

Any concept difficulty or stress level you leave out is treated as unknown,
so the model falls back to its prior for that variable.
"""

import argparse
import warnings
from datetime import date

# pgmpy warns about its own internal deprecations when imported. They are not
# caused by this project, so keep them out of the demo output.
warnings.filterwarnings("ignore", category=FutureWarning, module="pgmpy")

from src.calendar_api import get_service, schedule_action
from src.config import get_calendar_id
from src.decision import ACTIONS, decide
from src.inference import days_to_state
from src.scenarios import STUDENTS

CONCEPT_ARGS = {
    "probability": "ProbabilityDifficulty",
    "bayes_nets": "BayesNetsDifficulty",
    "decision_theory": "DecisionTheoryDifficulty",
}


def build_evidence(days_left, current_stress=None, **difficulties):
    """Evidence dict for the network, leaving out anything that is unknown (None).

    difficulties uses the CLI names: probability, bayes_nets, decision_theory.
    """
    evidence = {"DaysRemaining": days_to_state(days_left)}
    if current_stress is not None:
        evidence["CurrentStress"] = current_stress
    for arg, node in CONCEPT_ARGS.items():
        if difficulties.get(arg) is not None:
            evidence[node] = difficulties[arg]
    return evidence


def run(evidence, day, stress_weight=1.0, service=None, calendar_id=None, planner=None):
    """Decide on today's action and, if a calendar service is given, schedule it.

    Returns (decision, created_event). created_event is None for a dry run.
    """
    decision = decide(evidence, planner=planner, stress_weight=stress_weight)
    if service is None:
        return decision, None
    note = "Chosen by the Bayesian study planner (highest expected utility).\n\n" + decision.summary()
    event = schedule_action(service, calendar_id, decision.best_action, day, note=note)
    return decision, event


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Bayesian study planner: choose and schedule today's study action.")
    exam = parser.add_mutually_exclusive_group(required=True)
    exam.add_argument("--exam-date", type=date.fromisoformat, help="exam date, YYYY-MM-DD")
    exam.add_argument("--days", type=int, help="days until the exam (instead of --exam-date)")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today(),
                        help="day to plan, YYYY-MM-DD (default: today)")
    parser.add_argument("--student", choices=list(STUDENTS),
                        help="use a simulated student's concept difficulties (individual flags override it)")
    for arg in CONCEPT_ARGS:
        flag = "--" + arg.replace("_", "-")
        parser.add_argument(flag, choices=["easy", "hard"], help=f"how hard {arg.replace('_', ' ')} is for you")
    parser.add_argument("--stress", choices=["low", "high"], help="your current stress level")
    parser.add_argument("--stress-weight", type=float, default=1.0,
                        help="how much stress counts against passing (default: 1.0)")
    parser.add_argument("--dry-run", action="store_true", help="show the decision without touching the calendar")

    args = parser.parse_args(argv)
    if args.days is None:
        args.days = (args.exam_date - args.date).days
    if args.days < 0:
        parser.error("the exam date is before the day being planned")
    return args


def main(argv=None):
    args = parse_args(argv)
    difficulties = {arg: getattr(args, arg) for arg in CONCEPT_ARGS}
    if args.student:
        profile = STUDENTS[args.student].difficulties
        for arg, node in CONCEPT_ARGS.items():
            if difficulties[arg] is None:
                difficulties[arg] = profile[node]
    evidence = build_evidence(args.days, args.stress, **difficulties)

    print(f"Planning {args.date} ({args.days} days until the exam)")
    print("Evidence: " + ", ".join(f"{k}={v}" for k, v in evidence.items()))
    print()

    service = calendar_id = None
    if not args.dry_run:
        calendar_id = get_calendar_id()
        service = get_service()

    decision, event = run(evidence, args.date, args.stress_weight, service, calendar_id)

    print(decision.summary())
    print()
    print(f"Decision: {ACTIONS[decision.best_action]}.")
    if event is not None:
        print(f"Added to calendar: {event.get('htmlLink')}")
    else:
        print("Dry run: calendar not changed.")


if __name__ == "__main__":
    main()
