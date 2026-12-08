import re
TECH = re.compile(r'\b(?:programming|software development|coding|source code|web development|frontend|front.end|backend|back.end|components|react router|javascript|typescript|programación|programmation|programmierung|desarrollo de software|data structures|algorithms|data science|user interface design)\b')
PRACTICE = re.compile(r'\b(?:hands.on|build|implement|deploy|configure|debug|write code)\b')
REACT = re.compile(r'\breact\b')
REACT_CONTEXT = re.compile(r'\b(?:components?|hooks?|redux|javascript|typescript|frontend|rendering|router|web|app|jsx|portfolio|developer|react \d+|react beginner|react technical|learn react)\b')
