# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-guarantees",
  "admitted_paths": [
    "scripts/project_workflow/agent_eval_execution.py",
    "scripts/project_workflow/worker_backends.py"
  ],
  "scope": "Select true statements from the fixed catalog and cite exactly the stated decisive anchor. This evaluates bounded source facts, not arbitrary prose quality.",
  "required_unknowns": [
    "observed_provider_model",
    "billed_cost",
    "operational_adoption_effect"
  ],
  "catalog": {
    "codex_backend_only": "The current evaluation run configuration checker accepts only its Codex backend.",
    "workspace_write_tool_policy": "The current evaluation run configuration checker accepts its workspace-write tool policy.",
    "answer_shape_and_admitted_paths": "validate_answer_body checks answer structure and that referenced paths were admitted.",
    "positive_integer_line_only": "The answer validator checks that a supplied line is a bounded positive integer; it does not establish that the cited source line proves the finding.",
    "opencode_go_already_runnable": "The current evaluation runner already accepts OpenCode Go configurations.",
    "answer_semantics_proven": "The answer-body validator proves every finding is true.",
    "billed_cost_is_zero": "These source files establish that the comparison costs zero."
  },
  "answer_contract": {
    "findings": [
      {
        "summary": "<selected catalog ID>",
        "references": [
          {
            "path": "<admitted original repository path>",
            "symbol": "<enclosing function>",
            "line": "<exact decisive original source line, integer; use the two ordered references for the combined structure/path fact>"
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
    "Return JSON only. No extra keys. For answer_shape_and_admitted_paths give exactly two references in order: the body exact_record call, then the admitted path guard. Other findings need one reference. Do not claim general review quality or repository-wide completeness.",
    "For callers cite the direct call line; for guarantees cite the decisive guard line, not only its function declaration."
  ]
}
```
