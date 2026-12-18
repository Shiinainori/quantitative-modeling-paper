# Drop-in diagram templates

Put reference diagrams here, or in the workspace folder
`figures/diagram_templates/`. Layout is inferred from a name token such as
`routing-tree__example.png` or `swimlane_4q.svg`; when names are not
descriptive, add a `templates.json` index:

```json
{"templates": [{"layout": "hub-spoke", "file": "core.png", "note": "one model, four scenarios"}]}
```

Supported suffixes: png, jpg, jpeg, svg, pdf, drawio, json.
