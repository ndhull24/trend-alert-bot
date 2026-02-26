from typing import List
import re

def find_companies(text: str, companies: List[str]) -> List[str]:
    t = (text or "").lower()
    found = []
    for c in companies:
        c_low = c.lower()
        # word-boundary-ish match (handles “Dell Technologies” etc.)
        pattern = r"\b" + re.escape(c_low) + r"\b"
        if re.search(pattern, t):
            found.append(c)
    return found
