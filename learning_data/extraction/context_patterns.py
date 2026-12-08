import re
TEACH=re.compile(r"\b(?:learn(?:ing)? (?:how to )?|you(?:'ll| will) (?:explore|master|build|develop|use|gain|implement|apply)|(?:course|curriculum|lab) (?:covers|introduces|focuses on|teaches)|(?:topics|skills) include|hands-on experience (?:with|in|using)|by the end[^:]{0,50}:|learners (?:will|explore)|you will be able to|you(?:'ll| will) learn)\b",re.I)
REQUIRED=re.compile(r"\b(?:requires?|required|prerequisites?|prior knowledge|prior experience|background in|basic (?:knowledge|skills|understanding) (?:of|in)|assumes|must (?:have|know|be installed)|should have|familiarity with|knowledge of)\b",re.I)
OPTIONAL=re.compile(r'\b(?:recommended|helpful|beneficial|preferable|will help|a plus|advantage|not mandatory)\b',re.I)
NEGATED=re.compile(r'\b(?:no (?:prior |previous |advanced )?(?:experience|knowledge|skills|technical knowledge)|not required|not necessary|do not need|need not|without prior)\b',re.I)
# Preserve dotted technology names and decimals; split contrast clauses.
SPLIT=re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9])|[;\n]+|,?\s+\b(?:but|however|whereas|although|while)\b\s+',re.I)
def clauses(text):
    return [s.strip() for s in SPLIT.split(text) if s.strip()]
