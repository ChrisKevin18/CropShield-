from sqlalchemy import select

from database.models import AdditionalCaseImage, DiseasePrediction, UnknownDiseaseCase, utc_now


def record_case(session, image, crop=None, details=None):
    details = details or {}
    record = UnknownDiseaseCase(farmer_id=image.farmer_id, image_id=image.id, crop_type=crop)
    apply_details(record, details)
    session.add(record)
    session.flush()
    return record


def apply_details(record, updates):
    for name, value in updates.items():
        if name == "consent_for_training":
            if not isinstance(value, bool):
                raise ValueError("Consent must be explicitly true or false.")
            if value != bool(record.consent_for_training):
                record.consent_at = utc_now() if value else None
        setattr(record, name, value)


def case_details(session, case, expert=False):
    prediction = session.get(DiseasePrediction, case.image_id)
    additional = list(session.scalars(select(AdditionalCaseImage.image_id)
                                      .where(AdditionalCaseImage.case_id == case.id)))
    data = {"case_id": case.id, "image_id": case.image_id, "additional_image_ids": additional,
            "crop_type": case.crop_type, "symptoms": case.symptoms, "duration_days": case.duration_days,
            "spreading": case.spreading, "other_leaves_affected": case.other_leaves_affected,
            "previous_treatment": case.previous_treatment, "observations": case.observations,
            "consent_for_training": case.consent_for_training, "uploaded_at": case.uploaded_at,
            "status": case.status, "revision": case.revision, "verified_label": case.verified_label_id,
            "expert_comments": case.expert_comments, "training_suitable": case.training_suitable,
            "prediction": prediction.outcome if prediction else None}
    if expert:
        data["internal_candidates"] = prediction.internal_candidates if prediction else {}
    return data
