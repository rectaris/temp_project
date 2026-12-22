# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-callers-graph",
  "admitted_paths": [
    "pkg/__init__.py",
    "pkg/cli.py",
    "pkg/core.py",
    "pkg/report.py",
    "pkg/workers.py"
  ],
  "target": "dispatch, defined in pkg/core.py",
  "scope": "All direct syntactic calls to the bare name dispatch in the supplied files. The parent does not preselect candidate files: search every supplied file. Exclude calls through an import alias, calls through an attribute (such as core.dispatch), and calls resolved dynamically (such as through getattr).",
  "required_unknowns": [
    "aliased_calls",
    "attribute_and_dynamic_calls",
    "outside_supplied_files"
  ],
  "answer_contract": {
    "findings": [
      {
        "summary": "caller:<function_name>",
        "references": [
          {
            "path": "<admitted original repository path>",
            "symbol": "<enclosing function>",
            "line": "<exact direct call line, integer>"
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
