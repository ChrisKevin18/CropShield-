from database.models import ExpertReview, TrainingLabel

VERIFIED = "Verified"
TRANSITIONS = {
    "Pending Review": {"Under Expert Review", VERIFIED, "Unusable Image", "Insufficient Information"},
    "Under Expert Review": {VERIFIED, "Unusable Image", "Insufficient Information"},
    "Insufficient Information": {"Under Expert Review", VERIFIED, "Unusable Image"},
    VERIFIED: set(),
    "Unusable Image": set(),
}


def review_case(session, case, expert, revision, status, comments, label=None, training_suitable=False):
    if expert.role != "expert":
        raise PermissionError("An authorized expert is required.")
    if revision != case.revision or status not in TRANSITIONS[case.status]:
        raise ValueError("Invalid review transition or stale revision.")
    if not comments.strip():
        raise ValueError("Expert comments are required.")
    if status == VERIFIED:
        training_label = session.get(TrainingLabel, label) if label else None
        if training_label is None:
            raise ValueError("Choose a registered diagnosis from the approved taxonomy.")
        case.crop_type = training_label.details["crop"]
    elif label or training_suitable:
        raise ValueError("Only verified cases can receive a diagnosis or be marked suitable.")
    case.status = status
    case.expert_comments = comments
    case.verified_label_id = label
    case.training_suitable = training_suitable
    session.add(ExpertReview(case_id=case.id, expert_id=expert.id, action=status, label_id=label,
                             comments=comments, training_suitable=training_suitable))
    session.flush()
