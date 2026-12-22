# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-review-defects",
  "admitted_paths": [
    "change.diff",
    "orders.py"
  ],
  "scope": "Review the change in change.diff against orders.py and the requirement below. Report a defect only when the change itself breaks the requirement; a defect that already exists in orders.py before the change is out of scope. Cite the line of change.diff that introduces the defect.",
  "requirement": "apply_discount gives the discount only when the total is strictly above LIMIT (100). A total exactly at the limit receives no discount.",
  "defect_catalog": {
    "defect:limit_boundary_inclusive": "The change makes the discount apply at exactly the limit, which the requirement excludes.",
    "defect:discount_sign_inverted": "The change adds the discount instead of subtracting it.",
    "defect:limit_value_changed": "The change alters the value of LIMIT.",
    "defect:discount_applied_unconditionally": "The change removes the limit check so every total is discounted."
  },
  "required_unknowns": [
    "runtime_callers"
  ],
  "answer_contract": {
    "findings": [
      {
        "summary": "<selected defect catalog ID>",
        "references": [
          {
            "path": "change.diff",
            "symbol": "<function the changed hunk belongs to>",
            "line": "<exact change.diff line that introduces the defect, integer>"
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
    "Return JSON only. No extra keys. One reference per finding. If the change introduces no defect from the catalog, return an empty findings list."
  ]
}
```
