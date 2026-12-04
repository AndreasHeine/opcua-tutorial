# Chapter 22 - Reading a companion specification

*Part 6 · status: built and tested · example: `examples/ch22_reading_companion_spec.py` · tests:
`tests/unit/test_companion_profile.py`, `tests/integration/test_companion_profile.py`*

## 1. Normative language is the contract

**Learning goal:** Turn text from a companion specification into traceable requirements without
promoting figures, examples or unresolved conditions into server obligations.

A companion specification is not one picture to recreate. A useful implementation record separates:

- **shall / mandatory**: absence blocks conformance for the stated profile;
- **may / optional**: absence is permitted, but a present node must still obey its definition;
- **conditional**: applies only when its recorded condition is true;
- **informative**: examples and guidance do not become server requirements.

`CompanionRequirement` records the type, BrowseName, required NodeKind/DataType, strength,
condition and exact source location. The `source` field is deliberate: a reviewer must be able to
return to the clause rather than trust a parser or implementation note.

## 2. Profile checks do not guess context

`check_companion_profile` compares these requirements to `TypeReport`s read from a live server.
For an Optional requirement it returns compliant when the declaration is absent. For Mandatory
and Conditional requirements, absence blocks unless the caller has reduced the profile to the
conditions that actually apply. Informative rows never block.

The checker intentionally does not infer NodeIds from text, choose an optional node automatically,
or reinterpret a figure as a requirement. That logic belongs in the profile built by a human or a
verified generator from the companion specification's official NodeSet.

```python
report = check_companion_profile("Pump profile", requirements, live_type_reports)
for blocker in report.blockers:
    print(blocker.requirement.source, blocker.reason)
```

## 3. Present means type-correct too

An Optional node being present is not automatically success. The checker still verifies NodeKind
and DataType. This prevents “vendorDiagnostics happened to exist” from satisfying a companion
`Variable` requirement or a `Float` node from satisfying a `Double` contract.

## 4. Run and verify

```console
uv run python examples/ch22_reading_companion_spec.py
```

The example uses a clearly labelled illustrative profile against the demo `PumpType`. It does not
claim to implement an external companion standard. In UaExpert or Prosys, browse the required
BrowsePaths and compare NodeClass, DataType and ModellingRule with the cited source clause.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Turning a figure into a mandatory requirement | servers fail a profile the text never required | require a normative source and strength |
| Treating Optional as "anything goes" | present nodes carry wrong kind or DataType | check present optional declarations too |
| Applying a Conditional row without evaluating its condition | an irrelevant feature blocks conformance | record and resolve the condition first |

**Exercise:** Take one `shall`, one `may` and one `for example` sentence from a companion document.
Create three `CompanionRequirement` rows and justify the requirement level plus exact source of
each. Success means the informative sentence never becomes a blocker.

## 6. What's next

Chapter 23 applies a verified profile through the authoring API; Chapter 24 handles multiple model
profiles and vendor fallback. The profile/report split remains the audit trail through both.
