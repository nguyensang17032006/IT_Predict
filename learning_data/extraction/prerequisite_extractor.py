from .context_patterns import REQUIRED, OPTIONAL, NEGATED

def prerequisite_role(clause):
    if NEGATED.search(clause): return 'not_required'
    if OPTIONAL.search(clause) and REQUIRED.search(clause): return 'recommended'
    if REQUIRED.search(clause): return 'required'
    return None
