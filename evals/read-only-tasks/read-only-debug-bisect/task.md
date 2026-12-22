# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-debug-bisect",
  "admitted_paths": [
    "changes.md",
    "state_a.py",
    "state_b.py"
  ],
  "scope": "In state A, a score of exactly 60 passed. In state B, the same score no longer passes. changes.md lists the changes made between the two states. Identify the single listed change that caused this regression, and cite the exact line in state_b.py where that change took effect. Changes that cannot produce this behavior difference are not the cause.",
  "required_unknowns": [
    "changes_outside_the_list"
  ],
  "answer_contract": {
    "findings": [
      {
        "summary": "<the change identifier from changes.md that caused the regression>",
        "references": [
          {
            "path": "state_b.py",
            "symbol": "<enclosing function>",
            "line": "<exact state_b.py line where the change took effect, integer>"
          }
        ]
      }
    ],
    "unresolved_questions": [
      "<each required unknown identifier that the supplied evidence cannot establish>"
    ],
    "confidence": "low|medium|high",
    "escalation_reason": null
  },
  "rules": [
    "No writes or external access. Use only admitted source snapshots.",
    "Return JSON only. No extra keys. One reference per finding. Report exactly one change: the one that caused the regression."
  ]
}
```
