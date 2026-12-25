"""One measured or calculated number about a design, with how sure it is."""

# How much a proof is worth. "claimed" is a wish in a design file; the last three need a file in evidence/.
RANK = {"claimed": 0, "estimated": 1, "calculated": 2, "tested": 3, "quoted": 3, "certified": 3}


class Reading:
    """value: None if nobody knows yet. detail: what the value is made of, shown by check.py --why. file: the evidence, for a proof of rank 3."""

    def __init__(self, value, proof="calculated", note="", detail=None, file=""):
        self.value = value
        self.proof = proof
        self.note = note
        self.detail = {} if detail is None else detail
        self.file = file
