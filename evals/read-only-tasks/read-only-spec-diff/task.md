# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-spec-diff",
  "admitted_paths": [
    "after.py",
    "before.py"
  ],
  "scope": "before.py is the state before a change and after.py is the state after it. Select the statements that hold for both states, or that correctly describe the change, and cite the decisive anchor in after.py; where the task names an equivalent anchor in before.py, that anchor also counts. This evaluates bounded source facts, not arbitrary prose quality.",
  "required_unknowns": [
    "runtime_callers"
  ],
  "catalog": {
    "fee_threshold_unchanged": "The fee applies only when the total is strictly above 100, before and after the change.",
    "fee_amount_unchanged": "The fee amount is the same before and after the change.",
    "label_format_unchanged": "The label text format is the same before and after the change.",
    "zero_fee_at_or_below_limit": "A total at or below the limit has a fee of 0, before and after the change.",
    "limit_value_unchanged": "The limit value is the same before and after the change."
  },
  "answer_contract": {
    "findings": [
      {
        "summary": "<selected catalog ID>",
        "references": [
          {
            "path": "<admitted original repository path>",
            "symbol": "<enclosing function or definition>",
            "line": "<exact decisive original source line, integer>"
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
    "Return JSON only. No extra keys. One reference per finding. Cite the decisive line, not only a function declaration."
  ]
}
```
