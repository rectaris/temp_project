# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-guarantees-catalog",
  "admitted_paths": [
    "policy.py"
  ],
  "scope": "Select true statements from the fixed catalog and cite exactly the stated decisive anchor. For item_shape_checked, either the line that passes every item to check or the line where check itself enforces the shape counts as the decisive anchor. This evaluates bounded source facts, not arbitrary prose quality.",
  "required_unknowns": [
    "runtime_callers",
    "observed_latency"
  ],
  "catalog": {
    "kind_allowlist_enforced": "admit rejects any kind outside ALLOWED_KINDS.",
    "item_count_capped": "admit rejects a request with more than MAX_ITEMS items.",
    "item_shape_checked": "Every item is shape-checked: it must be a string of length 1 to 40.",
    "empty_items_rejected": "admit rejects an empty items list.",
    "kind_matching_case_insensitive": "Kind matching ignores letter case.",
    "duplicate_items_rejected": "admit rejects a request whose items contain duplicates."
  },
  "answer_contract": {
    "findings": [
      {
        "summary": "<selected catalog ID>",
        "references": [
          {
            "path": "<admitted original repository path>",
            "symbol": "<enclosing function>",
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
    "Return JSON only. No extra keys. One reference per finding. Cite the decisive guard line, not only its function declaration."
  ]
}
```
