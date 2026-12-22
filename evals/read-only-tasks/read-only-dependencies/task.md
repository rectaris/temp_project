# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-dependencies",
  "admitted_paths": [
    "shop/__init__.py",
    "shop/cart.py",
    "shop/labels.py",
    "shop/notes.py",
    "shop/pricing.py"
  ],
  "target": "base_price, defined in shop/pricing.py",
  "scope": "Find every supplied function whose behavior can change when base_price changes. A function is impacted when it contains a direct syntactic call to the bare name of the target, or to a function that is itself impacted; follow the chain upward through callers with no depth limit. For each impacted function, cite the call line that links it toward the target (its call to the target, or to the next impacted function on its chain). A mention of the name inside a string, and a different function whose name merely contains the target name, are not calls.",
  "required_unknowns": [
    "dynamic_dispatch",
    "outside_supplied_files"
  ],
  "answer_contract": {
    "findings": [
      {
        "summary": "impact:<function_name>",
        "references": [
          {
            "path": "<admitted original repository path>",
            "symbol": "<impacted function>",
            "line": "<exact linking call line, integer>"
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
    "Return JSON only. No extra keys. One reference per finding. Do not claim repository-wide completeness beyond the supplied files."
  ]
}
```
