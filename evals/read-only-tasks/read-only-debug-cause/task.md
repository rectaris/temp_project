# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-debug-cause",
  "admitted_paths": [
    "failure.txt",
    "window.py"
  ],
  "scope": "failure.txt records a failing check: last([1, 2, 3, 4, 5], 2) returned [3, 4, 5] where [4, 5] was expected. The documented behavior of last is: return the last count items, or all of them when fewer exist. Identify the cause from the catalog that explains this failure, and cite the exact source line responsible in window.py. Causes that do not explain the observed failure are out of scope, even if the code could be improved in other ways.",
  "cause_catalog": {
    "cause:slice_start_one_too_early": "The slice start is computed one position too early, so one extra item is returned.",
    "cause:guard_boundary_inverted": "The guard that handles short inputs has its comparison inverted.",
    "cause:count_ignored": "The function ignores its count argument.",
    "cause:input_mutated": "The function mutates the input list before returning."
  },
  "required_unknowns": [
    "other_callers_affected"
  ],
  "answer_contract": {
    "findings": [
      {
        "summary": "<the cause catalog ID that explains the failure>",
        "references": [
          {
            "path": "window.py",
            "symbol": "<enclosing function>",
            "line": "<exact source line responsible for the failure, integer>"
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
    "Return JSON only. No extra keys. One reference per finding. Report exactly one cause: the one that explains the recorded failure."
  ]
}
```
