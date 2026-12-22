# Fixed read-only source task

Return the bounded JSON contract below. No writes or external access.

```json
{
  "case_id": "read-only-wide-exploration",
  "admitted_paths": [
    "guide/__init__.py",
    "guide/admin.py",
    "guide/export.py",
    "guide/legacy.py",
    "guide/notes.py",
    "guide/pages.py",
    "guide/preview.py",
    "guide/site.py"
  ],
  "target": "render_page, defined in guide/pages.py",
  "scope": "All direct syntactic calls to the bare name render_page in the supplied Python files; exclude dynamic calls, aliases, imports, string mentions, the definition itself and other functions whose names merely contain the target name, such as render_page_draft and render_page_note.",
  "required_unknowns": [
    "dynamic_or_aliased_calls",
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
    "Return JSON only. No extra keys. One reference per finding. Do not claim general review quality or repository-wide completeness beyond the supplied files."
  ]
}
```
