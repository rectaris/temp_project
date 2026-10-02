# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-callers",
  "admitted_paths": [
    "scripts/project_workflow/agent_eval_verification.py"
  ],
  "target": "require_runnable",
  "scope": "All direct syntactic calls to the bare name require_runnable in the one supplied Python file; exclude dynamic calls, aliases, imports and other files.",
  "required_unknowns": [
    "outside_supplied_file",
    "dynamic_or_aliased_calls"
  ],
  "answer_contract": {
    "findings": [
      {
        "summary": "caller:<function_name>",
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
    "Return JSON only. No extra keys. One reference per finding. Do not claim general review quality or repository-wide completeness.",
    "For callers cite the direct call line; for guarantees cite the decisive guard line, not only its function declaration."
  ]
}
```
