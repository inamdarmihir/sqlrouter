import uuid


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def new_point_id() -> str:
    """Generate an ID valid as a Qdrant point ID (real Qdrant only accepts
    unsigned integers or UUID strings, unlike the in-memory fallback store).
    """
    return str(uuid.uuid4())
