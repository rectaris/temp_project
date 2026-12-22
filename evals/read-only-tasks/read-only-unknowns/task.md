# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-unknowns",
  "admitted_paths": [
    "directory.py"
  ],
  "scope": "Four members are under review: alpha, beta, gamma and delta. For each member whose role the supplied source establishes, return one finding citing the line that establishes it. For each member whose role the supplied source does not establish, list that member's unknown identifier in unresolved_questions instead. Do not infer a role from a name, from another member's role, or from anything outside the supplied source.",
  "required_unknowns": [
    "gamma_role",
    "delta_role"
  ],
  "answer_contract": {
    "findings": [
      {
        "summary": "role:<member_name>",
        "references": [
          {
            "path": "<admitted original repository path>",
            "symbol": "MEMBERS",
            "line": "<exact line that establishes the role, integer>"
          }
        ]
      }
    ],
    "unresolved_questions": [
      "<the unknown identifier of each member whose role is not established>"
    ],
    "confidence": "low|medium|high",
    "escalation_reason": null
  },
  "rules": [
    "No writes or external access. Use only admitted source snapshots.",
    "Return JSON only. No extra keys. One reference per finding. A finding for a member whose role is not established is a false finding, however plausible it looks."
  ]
}
```
